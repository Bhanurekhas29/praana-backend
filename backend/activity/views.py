from datetime import timedelta

from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Asana, Video
from catalog.serializers import AsanaListSerializer, VideoListSerializer
from core.access import member_is_pro, require_unlocked
from gallery.models import Photo
from gallery.serializers import PhotoSerializer
from live.models import LiveClass
from live.serializers import LiveClassSerializer

from .models import Badge, FavoriteAsana, FavoriteVideo, PracticeLog, UserBadge
from .serializers import BadgeBriefSerializer, FavoriteInputSerializer, PracticeCreateSerializer, PracticeLogSerializer
from .services import award_badges, compute_stats, mark_present

MAX_MINUTES_PER_DAY = 24 * 60


# ------------------------------------------------------------------ profile numbers
class StatsView(APIView):
    """GET /me/stats/  ->  minutes, streak, classes joined, and the Mon-Sun bars for this week."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mark_present(request.user)  # opening the app counts as being present today
        return Response(compute_stats(request.user))


class BadgeListView(APIView):
    """GET /me/badges/  ->  every badge, with earned true or false."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        earned = {ub.badge_id: ub.earned_at for ub in UserBadge.objects.filter(user=request.user)}
        data = [
            {**BadgeBriefSerializer(b).data, "earned": b.pk in earned, "earned_at": earned.get(b.pk)}
            for b in Badge.objects.order_by("id")
        ]
        return Response({"data": data, "meta": {"earned": len(earned), "total": len(data)}})


# ------------------------------------------------------------------ practice
class PracticeCreateView(APIView):
    """
    POST /me/practice/   {kind, minutes, practiced_on?, video_id | asana_id | live_class_id}

    Records a practice. Minutes, streak, the weekly bars and badges all come from these records.
    """
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = PracticeCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        item = data.get("video") or data.get("asana") or data.get("live_class")
        if item is not None and hasattr(item, "access"):
            require_unlocked(item, request)  # you cannot log a practice on something you are not allowed to open

        already = PracticeLog.objects.filter(user=request.user, practiced_on=data["practiced_on"]).aggregate(m=Sum("minutes"))["m"] or 0
        if already + data["minutes"] > MAX_MINUTES_PER_DAY:
            raise ValidationError({"minutes": "That is more than 24 hours of practice in one day."})

        log = PracticeLog.objects.create(
            user=request.user, kind=data["kind"], minutes=data["minutes"], practiced_on=data["practiced_on"],
            video=data.get("video"), asana=data.get("asana"), live_class=data.get("live_class"),
        )
        new_badges = award_badges(request.user, now=timezone.now(), practiced_on=data["practiced_on"])
        return Response(
            {
                "practice": PracticeLogSerializer(log).data,
                "stats": compute_stats(request.user),
                "new_badges": BadgeBriefSerializer(new_badges, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ------------------------------------------------------------------ favourites
class FavoritesView(APIView):
    """
    GET  /me/favorites/                       ->  saved videos and asanas, newest first
    POST /me/favorites/  {item_type, item_id}  ->  save one (saving twice is fine)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        ctx = {"request": request}
        videos = FavoriteVideo.objects.filter(user=request.user, video__is_published=True) \
            .select_related("video__category", "video__instructor").order_by("-created_at")
        asanas = FavoriteAsana.objects.filter(user=request.user, asana__is_published=True) \
            .select_related("asana__category").order_by("-created_at")
        return Response({
            "videos": VideoListSerializer([f.video for f in videos], many=True, context=ctx).data,
            "asanas": AsanaListSerializer([f.asana for f in asanas], many=True, context=ctx).data,
        })

    def post(self, request):
        serializer = FavoriteInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        kind, pk = serializer.validated_data["item_type"], serializer.validated_data["item_id"]
        if kind == "video":
            video = get_object_or_404(Video, pk=pk, is_published=True)
            _, created = FavoriteVideo.objects.get_or_create(user=request.user, video=video)
        else:
            asana = get_object_or_404(Asana, pk=pk, is_published=True)
            _, created = FavoriteAsana.objects.get_or_create(user=request.user, asana=asana)
        return Response({"item_type": kind, "item_id": pk, "favorited": True},
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class FavoriteDeleteView(APIView):
    """DELETE /me/favorites/{video|asana}/{id}/  ->  remove. Removing something not saved is fine too."""
    permission_classes = [IsAuthenticated]

    def delete(self, request, item_type, item_id):
        if item_type == "video":
            FavoriteVideo.objects.filter(user=request.user, video_id=item_id).delete()
        elif item_type == "asana":
            FavoriteAsana.objects.filter(user=request.user, asana_id=item_id).delete()
        else:
            raise ValidationError({"item_type": "Use video or asana."})
        return Response(status=status.HTTP_204_NO_CONTENT)


# ------------------------------------------------------------------ home
class HomeView(APIView):
    """
    GET /home/  ->  everything the Home screen shows, in one call:
    streak card, the next live classes, popular asanas, videos for you, and gallery photos.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        ctx = {"request": request}
        user, now = request.user, timezone.now()
        stats = compute_stats(user)

        # classes that are on now or still to come. The 6 hour window is only to skip old rows in the database.
        recent = LiveClass.objects.filter(is_cancelled=False, starts_at__gte=now - timedelta(hours=6)) \
            .select_related("instructor")[:50]
        classes = [c for c in recent if c.ends_at >= now][:3]

        asanas = Asana.objects.filter(is_published=True).select_related("category")[:4]
        videos = Video.objects.filter(is_published=True).select_related("category", "instructor") \
            .order_by("-is_featured", "-created_at")[:3]
        photos = Photo.objects.select_related("album")[:3]

        return Response({
            "user": {"name": user.name, "first_name": user.name.split(" ")[0] if user.name else ""},
            "plan": "pro" if member_is_pro(request) else "free",
            "streak": {**stats["streak"], "today_minutes": stats["today_minutes"], "week": stats["week"]},
            "live_classes": LiveClassSerializer(classes, many=True, context=ctx).data,
            "asanas": AsanaListSerializer(asanas, many=True, context=ctx).data,
            "videos": VideoListSerializer(videos, many=True, context=ctx).data,
            "photos": PhotoSerializer(photos, many=True, context=ctx).data,
        })
