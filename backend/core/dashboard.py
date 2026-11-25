"""Numbers for the colourful admin home page (see templates/admin/index.html)."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.utils import timezone

from activity.models import PracticeLog
from catalog.models import Asana, Video
from gallery.models import Photo
from live.models import LiveClass
from plans.models import Subscription


def dashboard_callback(request, context):
    now = timezone.now()
    today = timezone.localdate()
    week_ago = now - timedelta(days=7)
    User = get_user_model()

    members = User.objects.filter(is_staff=False).count()
    pro = Subscription.objects.filter(current_period_end__gt=now, user__is_staff=False).values("user").distinct().count()
    live_today = LiveClass.objects.filter(starts_at__date=today, is_cancelled=False).count()
    minutes = PracticeLog.objects.filter(practiced_on__gte=today - timedelta(days=6)).aggregate(t=Sum("minutes"))["t"] or 0
    joined = User.objects.filter(is_staff=False, date_joined__gte=week_ago).count()

    context["pz_cards"] = [
        {"label": "Members", "value": members, "note": f"{joined} joined this week", "icon": "group", "tone": "sage", "url": "admin:accounts_user_changelist"},
        {"label": "Pro members", "value": pro, "note": f"{max(members - pro, 0)} on the free plan", "icon": "workspace_premium", "tone": "gold", "url": "admin:plans_subscription_changelist"},
        {"label": "Live classes today", "value": live_today, "note": "Zoom link is set on each class", "icon": "videocam", "tone": "sky", "url": "admin:live_liveclass_changelist"},
        {"label": "Minutes practised", "value": minutes, "note": "in the last 7 days", "icon": "self_improvement", "tone": "coral", "url": "admin:activity_practicelog_changelist"},
    ]
    context["pz_content"] = [
        {"label": "Asanas", "value": Asana.objects.filter(is_published=True).count(), "icon": "self_improvement", "tone": "lilac", "url": "admin:catalog_asana_changelist", "add": "admin:catalog_asana_add"},
        {"label": "Videos", "value": Video.objects.filter(is_published=True).count(), "icon": "play_circle", "tone": "sky", "url": "admin:catalog_video_changelist", "add": "admin:catalog_video_add"},
        {"label": "Live classes coming", "value": LiveClass.objects.filter(starts_at__gte=now, is_cancelled=False).count(), "icon": "videocam", "tone": "sage", "url": "admin:live_liveclass_changelist", "add": "admin:live_liveclass_add"},
        {"label": "Photos", "value": Photo.objects.count(), "icon": "photo_library", "tone": "gold", "url": "admin:gallery_photo_changelist", "add": "admin:gallery_photo_add"},
    ]
    context["pz_recent_members"] = list(User.objects.filter(is_staff=False).order_by("-date_joined")[:5])
    context["pz_upcoming"] = list(
        LiveClass.objects.select_related("instructor").filter(starts_at__gte=now, is_cancelled=False).order_by("starts_at")[:5]
    )
    return context
