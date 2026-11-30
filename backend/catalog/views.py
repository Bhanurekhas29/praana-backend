from django.db.models import Count, F, OuterRef, Q, Subquery
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from activity.models import FavoriteAsana, FavoriteVideo, VideoProgress
from core.access import is_locked, require_unlocked
from core.models import Access
from core.pagination import ApiPagination

from .models import Asana, AsanaCategory, Video, VideoCategory
from .serializers import (
    AsanaDetailSerializer, AsanaListSerializer, CategorySerializer, ContinueWatchingSerializer,
    ProgressSerializer, VideoDetailSerializer, VideoListSerializer,
)


# ------------------------------------------------------------------ shared helpers
def filter_by_category(qs, value):
    """?category=3 (id) or ?category=Standing (name)."""
    if not value:
        return qs
    return qs.filter(category_id=int(value)) if value.isdigit() else qs.filter(category__name__iexact=value)


# Matches the link's host (so "notyoutube.com" or a "?ref=youtube.com" in the query do not count).
PROVIDER_PATTERNS = {
    "youtube": r"^https?://([^/?#@:]*\.)?(youtube\.com|youtu\.be|youtube-nocookie\.com)([:/?#]|$)",
    "vimeo": r"^https?://([^/?#@:]*\.)?vimeo\.com([:/?#]|$)",
    "bunny": r"^https?://([^/?#@:]*\.)?(mediadelivery\.net|bunnycdn\.com|b-cdn\.net|bunny\.net)([:/?#]|$)",
}


def filter_by_provider(qs, value):
    """?provider=youtube (or vimeo, bunny). Anything else is ignored."""
    pattern = PROVIDER_PATTERNS.get(value)
    return qs.filter(video_url__iregex=pattern) if pattern else qs


def filter_by_access(qs, value):
    return qs.filter(access=value) if value in (Access.FREE, Access.PRO) else qs


class LibraryListView(generics.ListAPIView):
    """
    Library lists answer { "data": [...], "meta": { "total", "free", "limit", "offset" } }.
    "free" counts every free item that matches the filters, not just this page.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = ApiPagination

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        free = qs.filter(access=Access.FREE).count()
        page = self.paginate_queryset(qs)
        data = self.get_serializer(page, many=True).data
        return self.paginator.get_paginated_response(data, extra={"free": free})


def category_list_response(model, relation, request):
    rows = model.objects.annotate(count=Count(relation, filter=Q(**{f"{relation}__is_published": True})))
    return Response({"data": CategorySerializer(rows.values("id", "name", "count"), many=True).data})


# ------------------------------------------------------------------ asanas
class AsanaCategoryListView(APIView):
    """GET /asana-categories/  ->  the filter chips, with how many published poses each holds."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return category_list_response(AsanaCategory, "asanas", request)


class AsanaListView(LibraryListView):
    """GET /asanas/?category=&q=&access=&limit=&offset="""
    serializer_class = AsanaListSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = Asana.objects.filter(is_published=True).select_related("category")
        qs = filter_by_category(qs, p.get("category", "").strip())
        qs = filter_by_access(qs, p.get("access", "").strip().lower())
        q = p.get("q", "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(sanskrit_name__icontains=q))
        return qs


class AsanaDetailView(generics.RetrieveAPIView):
    """GET /asanas/{id}/  ->  steps, benefits and safety tip. 403 pro_required if the pose is locked."""
    permission_classes = [IsAuthenticated]
    serializer_class = AsanaDetailSerializer

    def get_queryset(self):
        return Asana.objects.filter(is_published=True).select_related("category").prefetch_related("benefits", "steps")

    def retrieve(self, request, *args, **kwargs):
        asana = self.get_object()
        require_unlocked(asana, request)
        serializer = self.get_serializer(asana)
        serializer.context["is_favorite"] = FavoriteAsana.objects.filter(user=request.user, asana=asana).exists()
        return Response(serializer.data)


# ------------------------------------------------------------------ videos
def published_videos():
    return Video.objects.filter(is_published=True).select_related("category", "instructor")


class VideoCategoryListView(APIView):
    """GET /video-categories/"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return category_list_response(VideoCategory, "videos", request)


class VideoListView(LibraryListView):
    """GET /videos/?category=&q=&access=&provider=&limit=&offset=   (the list never contains video links)"""
    serializer_class = VideoListSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = published_videos()
        qs = filter_by_category(qs, p.get("category", "").strip())
        qs = filter_by_access(qs, p.get("access", "").strip().lower())
        qs = filter_by_provider(qs, p.get("provider", "").strip().lower())
        q = p.get("q", "").strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(instructor__name__icontains=q) | Q(category__name__icontains=q))
        return qs


class FeaturedVideoView(APIView):
    """GET /videos/featured/  ->  the banner video on the Videos screen (or data: null)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        video = published_videos().filter(is_featured=True).first()
        data = VideoListSerializer(video, context={"request": request}).data if video else None
        return Response({"data": data})


class ContinueWatchingView(APIView):
    """GET /videos/continue-watching/  ->  videos this member started but did not finish."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mine = VideoProgress.objects.filter(user=request.user, video=OuterRef("pk"))
        videos = (
            published_videos()
            .filter(progress__user=request.user, progress__completed=False, progress__seconds_watched__gt=0)
            .annotate(my_seconds=Subquery(mine.values("seconds_watched")[:1]), my_updated=Subquery(mine.values("updated_at")[:1]))
            .order_by("-my_updated")[:10]
        )
        return Response({"data": ContinueWatchingSerializer(videos, many=True, context={"request": request}).data})


class VideoDetailView(APIView):
    """GET /videos/{id}/  ->  includes video_url and up_next. 403 pro_required if the video is locked."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        video = generics.get_object_or_404(published_videos(), pk=pk)
        require_unlocked(video, request)
        up_next = list(published_videos().filter(category=video.category).exclude(pk=video.pk)[:3])
        if len(up_next) < 3:
            more = published_videos().exclude(pk=video.pk).exclude(pk__in=[v.pk for v in up_next])[: 3 - len(up_next)]
            up_next += list(more)
        context = {
            "request": request,
            "progress": VideoProgress.objects.filter(user=request.user, video=video).first(),
            "up_next": up_next,
            "is_favorite": FavoriteVideo.objects.filter(user=request.user, video=video).exists(),
        }
        return Response(VideoDetailSerializer(video, context=context).data)


class VideoProgressView(APIView):
    """POST /videos/{id}/progress/  {seconds_watched, completed}  ->  remembers where the member stopped."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        video = generics.get_object_or_404(published_videos(), pk=pk)
        require_unlocked(video, request)
        serializer = ProgressSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        seconds = serializer.validated_data["seconds_watched"]
        if video.duration_seconds:
            seconds = min(seconds, video.duration_seconds)  # the player can report a moment past the end
        finished = serializer.validated_data["completed"] or (
            video.duration_seconds > 0 and seconds >= video.duration_seconds * 0.95
        )
        row, created = VideoProgress.objects.get_or_create(
            user=request.user, video=video, defaults={"seconds_watched": seconds, "completed": finished}
        )
        if created:
            Video.objects.filter(pk=video.pk).update(view_count=F("view_count") + 1)  # counts a member's first play only
        else:
            row.seconds_watched = seconds
            row.completed = row.completed or finished  # once finished, it stays finished
            row.save(update_fields=["seconds_watched", "completed", "updated_at"])
        return Response(
            {"seconds_watched": row.seconds_watched, "completed": row.completed},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
