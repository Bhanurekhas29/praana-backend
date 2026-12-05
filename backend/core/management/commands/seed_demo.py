"""
Load the demo data from backend/database/data.json.

    python manage.py seed_demo                  everything, including demo members (for a laptop)
    python manage.py seed_demo --content-only   only the app's own content (plans, poses, videos, FAQs, badges),
                                                no demo members, teachers, classes or photos (for a live server)

Safe to run again: it updates rows that exist and creates the ones that do not.
Passwords in data.json are demo-only; Django hashes them here.
"""
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User, UserSettings
from activity.models import Badge, PracticeLog, UserBadge
from catalog.models import Asana, AsanaCategory, AsanaStep, Benefit, Instructor, Video, VideoCategory
from core.models import Access, Level
from gallery.models import Album, Photo
from live.models import LiveClass
from plans.models import Plan, Subscription
from support.models import Faq

IST = ZoneInfo("Asia/Kolkata")
LEVELS = {label: value for value, label in Level.choices}


class Command(BaseCommand):
    help = "Load the demo data from backend/database/data.json"

    def add_arguments(self, parser):
        parser.add_argument("--content-only", action="store_true",
                            help="Load only plans, FAQs, categories, poses, videos, albums and badges. Does nothing if plans already exist, "
                                 "so a redeploy never overwrites what the admin has edited.")

    @transaction.atomic
    def handle(self, *args, **options):
        content_only = options["content_only"]
        if content_only and Plan.objects.exists():
            self.stdout.write("Content is already loaded; nothing to do.")
            call_command("attach_media")  # still fills in pictures that were added to backend/media since
            return
        path = settings.BASE_DIR / "database" / "data.json"
        d = json.loads(path.read_text(encoding="utf8"))
        now = timezone.now()
        today = timezone.localdate()

        for p in d["plans"]:
            Plan.objects.update_or_create(code=p["code"], defaults=dict(
                name=p["name"], price=p["price"], currency=p["currency"], duration_days=p["duration_days"],
                trial_days=p["trial_days"], is_best_value=p["is_best_value"], sort_order=p["sort_order"]))

        for n, f in enumerate(d.get("faqs", [])):
            Faq.objects.update_or_create(question=f["question"], defaults=dict(answer=f["answer"], sort_order=n))

        if not content_only:
            for i in d["instructors"]:
                Instructor.objects.update_or_create(name=i["name"], defaults=dict(title=i["title"], bio=i["bio"]))

        for n, name in enumerate(d["categories"]["asana"]):
            AsanaCategory.objects.update_or_create(name=name, defaults=dict(sort_order=n))
        for n, name in enumerate(d["categories"]["video"]):
            VideoCategory.objects.update_or_create(name=name, defaults=dict(sort_order=n))

        if not content_only:
            for u in d["users"]:
                user, created = User.objects.get_or_create(email=u["email"], defaults=dict(name=u["name"], email_verified=True))
                if created:
                    user.set_password(u["password"])
                    user.date_joined = now - timedelta(days=u.get("joined_days_ago", 0))
                user.name = u["name"]
                if u["role"] == "admin":
                    user.is_staff = user.is_superuser = True
                user.save()
                UserSettings.objects.get_or_create(user=user)

            for s in d["subscriptions"]:
                user = User.objects.get(email=s["user"])
                plan = Plan.objects.get(code=s["plan"])
                if user.subscriptions.exists():
                    continue
                trial = s["status"] == "trialing"
                Subscription.objects.create(
                    user=user, plan=plan, source=s["source"], started_at=now - timedelta(days=3),
                    trial_ends_at=(now + timedelta(days=4)) if trial else None,
                    current_period_end=now + timedelta(days=plan.duration_days if not trial else 4 + plan.duration_days))

        for n, a in enumerate(d["asanas"]):
            asana, _ = Asana.objects.update_or_create(name=a["name"], defaults=dict(
                sanskrit_name=a["sanskrit_name"], category=AsanaCategory.objects.get(name=a["category"]),
                level=LEVELS[a["level"]], duration_min=a["duration_min"], safety_tip=a["safety_tip"],
                access=Access(a["access"]), sort_order=n))
            asana.benefits.set([Benefit.objects.get_or_create(name=b)[0] for b in a["benefits"]])
            for s in a["steps"]:
                AsanaStep.objects.update_or_create(asana=asana, step_no=s["step_no"], defaults=dict(
                    title=s["title"], instruction=s["instruction"], breathing_cue=s["breathing_cue"],
                    hold_seconds=s.get("hold_seconds")))

        for v in d["videos"]:
            Video.objects.update_or_create(title=v["title"], defaults=dict(
                description=v["description"], category=VideoCategory.objects.get(name=v["category"]),
                instructor=Instructor.objects.get(name=v["instructor"]) if v.get("instructor") else None, level=LEVELS[v["level"]],
                duration_seconds=v["duration_seconds"], video_url=v["video_url"], credit=v.get("credit", ""),
                access=Access(v["access"]), is_featured=v["is_featured"]))

        if not content_only:
            for c in d["live_classes"]:
                h, m = map(int, c["time_ist"].split(":"))
                starts = datetime.combine(today + timedelta(days=c["day_offset"]), datetime.min.time().replace(hour=h, minute=m), tzinfo=IST)
                LiveClass.objects.update_or_create(title=c["title"], starts_at=starts, defaults=dict(
                    instructor=Instructor.objects.get(name=c["instructor"]), level=LEVELS[c["level"]],
                    duration_min=c["duration_min"], zoom_url=c["zoom_url"], access=Access(c["access"])))

        for n, name in enumerate(d["albums"]):
            Album.objects.update_or_create(name=name, defaults=dict(sort_order=n))
        for p in ([] if content_only else d["photos"]):
            # no image file in the demo data; the admin uploads real photos later
            Photo.objects.get_or_create(album=Album.objects.get(name=p["album"]), caption=p["caption"], defaults=dict(image=""))

        for b in d["badges"]:
            Badge.objects.update_or_create(code=b["code"], defaults=dict(name=b["name"], description=b["description"], icon=b["icon"]))

        if not content_only:
            act = d["demo_member_activity"]
            member = User.objects.get(email=act["user"])
            for code in act["badges"]:
                UserBadge.objects.get_or_create(user=member, badge=Badge.objects.get(code=code))
            if not member.practice_logs.exists():
                for log in act["practice_logs"]:
                    PracticeLog.objects.create(user=member, kind=log["source_type"], minutes=log["minutes"],
                                               practiced_on=today - timedelta(days=log["days_ago"]))

        self.stdout.write(self.style.SUCCESS("Content loaded." if content_only else "Demo data loaded."))
        if content_only:
            call_command("attach_media")
