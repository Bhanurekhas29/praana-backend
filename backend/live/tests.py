from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import Instructor
from plans.models import Plan, Subscription

from .models import LiveClass

BASE = "/api/v1"
IST = ZoneInfo("Asia/Kolkata")
FREE_LINK = "https://zoom.us/j/FREE_CLASS_LINK"
PRO_LINK = "https://zoom.us/j/SECRET_PRO_CLASS_LINK"


def member(email="free@example.com", pro=False):
    user = User.objects.create_user(email=email, password="Lotus-Flow-2026", name="Member")
    if pro:
        plan, _ = Plan.objects.get_or_create(code="yearly", defaults=dict(name="Yearly", price=1999, duration_days=365))
        now = timezone.now()
        Subscription.objects.create(user=user, plan=plan, started_at=now, current_period_end=now + timedelta(days=100))
    return user


class LiveTestCase(APITestCase):
    def setUp(self):
        cache.clear()
        self.anjali = Instructor.objects.create(name="Anjali Rao", title="Senior instructor")

    def make(self, title="Class", starts=None, minutes=45, access="free", link=FREE_LINK, **kw):
        return LiveClass.objects.create(title=title, instructor=kw.pop("instructor", self.anjali),
                                        starts_at=starts or timezone.now() + timedelta(days=1),
                                        duration_min=minutes, zoom_url=link, access=access, **kw)

    def sign_in(self, user):
        res = self.client.post(f"{BASE}/auth/login/", {"email": user.email, "password": "Lotus-Flow-2026"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return user

    def as_free(self):
        return self.sign_in(member())

    def as_pro(self):
        return self.sign_in(member("pro@example.com", pro=True))

    def wide(self):
        today = timezone.localdate()
        return f"from={today - timedelta(days=2)}&to={today + timedelta(days=8)}"


class DateRangeTests(LiveTestCase):
    def test_needs_login(self):
        self.assertEqual(self.client.get(f"{BASE}/live-classes/").status_code, 401)
        self.assertEqual(self.client.get(f"{BASE}/live-classes/1/").status_code, 401)

    def test_default_is_today_and_the_next_six_days(self):
        now = timezone.now()
        self.make("yesterday", now - timedelta(days=1))
        self.make("today", now - timedelta(seconds=1))
        self.make("in 3 days", now + timedelta(days=3))
        self.make("in 6 days", now + timedelta(days=6))
        self.make("in 7 days", now + timedelta(days=7))
        self.as_free()
        res = self.client.get(f"{BASE}/live-classes/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([c["title"] for c in res.data["data"]], ["today", "in 3 days", "in 6 days"])  # earliest first
        self.assertEqual(res.data["meta"]["from"], str(timezone.localdate()))
        self.assertEqual(res.data["meta"]["to"], str(timezone.localdate() + timedelta(days=6)))

    def test_explicit_range_includes_both_end_days(self):
        day = date(2026, 12, 10)
        self.make("morning of the 10th", datetime(2026, 12, 10, 6, 0, tzinfo=IST))
        self.make("night of the 12th", datetime(2026, 12, 12, 23, 30, tzinfo=IST))
        self.make("the 13th", datetime(2026, 12, 13, 6, 0, tzinfo=IST))
        self.as_free()
        res = self.client.get(f"{BASE}/live-classes/?from=2026-12-10&to=2026-12-12")
        self.assertEqual([c["title"] for c in res.data["data"]], ["morning of the 10th", "night of the 12th"])

    def test_days_are_indian_days_not_utc_days(self):
        # 23:30 IST on the 10th is 18:00 UTC on the 10th. 00:30 IST on the 11th is 19:00 UTC on the 10th.
        self.make("late on the 10th", datetime(2026, 12, 10, 23, 30, tzinfo=IST))
        self.make("early on the 11th", datetime(2026, 12, 11, 0, 30, tzinfo=IST))
        self.as_free()
        on_10th = self.client.get(f"{BASE}/live-classes/?from=2026-12-10&to=2026-12-10").data["data"]
        on_11th = self.client.get(f"{BASE}/live-classes/?from=2026-12-11&to=2026-12-11").data["data"]
        self.assertEqual([c["title"] for c in on_10th], ["late on the 10th"])
        self.assertEqual([c["title"] for c in on_11th], ["early on the 11th"])

    def test_single_day_when_only_from_is_given_still_shows_a_week(self):
        self.make("on the 10th", datetime(2026, 12, 10, 6, 0, tzinfo=IST))
        self.make("on the 16th", datetime(2026, 12, 16, 6, 0, tzinfo=IST))
        self.make("on the 17th", datetime(2026, 12, 17, 6, 0, tzinfo=IST))
        self.as_free()
        res = self.client.get(f"{BASE}/live-classes/?from=2026-12-10")
        self.assertEqual([c["title"] for c in res.data["data"]], ["on the 10th", "on the 16th"])

    def test_bad_dates_are_refused(self):
        self.as_free()
        self.assertEqual(self.client.get(f"{BASE}/live-classes/?from=10-12-2026").status_code, 400)
        self.assertEqual(self.client.get(f"{BASE}/live-classes/?from=2026-02-31").status_code, 400)
        self.assertEqual(self.client.get(f"{BASE}/live-classes/?from=2026-12-10&to=2026-12-09").status_code, 400)
        self.assertEqual(self.client.get(f"{BASE}/live-classes/?from=2026-01-01&to=2026-03-01").status_code, 400)  # more than 31 days
        self.assertEqual(self.client.get(f"{BASE}/live-classes/?from=2026-01-01&to=2026-01-31").status_code, 200)  # exactly 31 days is fine


class LockTests(LiveTestCase):
    def setUp(self):
        super().setUp()
        self.free_class = self.make("Free class", access="free", link=FREE_LINK)
        self.pro_class = self.make("Pro class", access="pro", link=PRO_LINK)

    def by_title(self, res):
        return {c["title"]: c for c in res.data["data"]}

    def test_free_member_gets_the_free_link_but_not_the_pro_link(self):
        self.as_free()
        res = self.client.get(f"{BASE}/live-classes/?{self.wide()}")
        rows = self.by_title(res)
        self.assertEqual(rows["Free class"]["zoom_url"], FREE_LINK)
        self.assertFalse(rows["Free class"]["locked"])
        self.assertTrue(rows["Pro class"]["locked"])
        self.assertIsNone(rows["Pro class"]["zoom_url"])
        self.assertNotIn(b"SECRET_PRO_CLASS_LINK", res.content)  # the link is not hidden somewhere else in the answer

    def test_pro_member_gets_every_link(self):
        self.as_pro()
        rows = self.by_title(self.client.get(f"{BASE}/live-classes/?{self.wide()}"))
        self.assertEqual(rows["Pro class"]["zoom_url"], PRO_LINK)
        self.assertFalse(rows["Pro class"]["locked"])

    def test_meta_counts(self):
        self.as_free()
        meta = self.client.get(f"{BASE}/live-classes/?{self.wide()}").data["meta"]
        self.assertEqual((meta["total"], meta["free"]), (2, 1))

    def test_detail_of_a_free_class(self):
        self.as_free()
        res = self.client.get(f"{BASE}/live-classes/{self.free_class.pk}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["zoom_url"], FREE_LINK)
        self.assertEqual(res.data["instructor"]["name"], "Anjali Rao")
        self.assertEqual(res.data["level_label"], "Beginner")

    def test_detail_of_a_pro_class_is_refused_for_a_free_member(self):
        self.as_free()
        res = self.client.get(f"{BASE}/live-classes/{self.pro_class.pk}/")
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.data["error"], "pro_required")
        self.assertNotIn(b"SECRET_PRO_CLASS_LINK", res.content)

    def test_detail_of_a_pro_class_for_a_pro_member(self):
        self.as_pro()
        self.assertEqual(self.client.get(f"{BASE}/live-classes/{self.pro_class.pk}/").data["zoom_url"], PRO_LINK)

    def test_missing_class_is_404(self):
        self.as_pro()
        self.assertEqual(self.client.get(f"{BASE}/live-classes/99999/").status_code, 404)

    def test_member_who_lost_pro_loses_the_pro_link(self):
        user = self.as_pro()
        Subscription.objects.filter(user=user).update(current_period_end=timezone.now() - timedelta(seconds=5))
        self.assertEqual(self.client.get(f"{BASE}/live-classes/{self.pro_class.pk}/").status_code, 403)


class StatusAndJoinTests(LiveTestCase):
    def detail(self, live_class):
        return self.client.get(f"{BASE}/live-classes/{live_class.pk}/").data

    def test_status_follows_the_clock(self):
        now = timezone.now()
        self.as_free()
        self.assertEqual(self.detail(self.make("a", now + timedelta(hours=3)))["status"], "upcoming")
        self.assertEqual(self.detail(self.make("b", now - timedelta(minutes=10)))["status"], "live")
        self.assertEqual(self.detail(self.make("c", now - timedelta(hours=3)))["status"], "completed")
        self.assertEqual(self.detail(self.make("d", now + timedelta(hours=3), is_cancelled=True))["status"], "cancelled")

    def test_join_opens_ten_minutes_before_the_start(self):
        now = timezone.now()
        self.as_free()
        self.assertFalse(self.detail(self.make("far", now + timedelta(minutes=30)))["can_join"])
        self.assertTrue(self.detail(self.make("soon", now + timedelta(minutes=5)))["can_join"])
        self.assertTrue(self.detail(self.make("running", now - timedelta(minutes=10)))["can_join"])

    def test_join_is_off_for_finished_cancelled_and_locked_classes(self):
        now = timezone.now()
        self.as_free()
        self.assertFalse(self.detail(self.make("over", now - timedelta(hours=3)))["can_join"])
        self.assertFalse(self.detail(self.make("cancelled", now + timedelta(minutes=2), is_cancelled=True))["can_join"])
        locked = self.client.get(f"{BASE}/live-classes/?{self.wide()}")
        self.make("pro now", now + timedelta(minutes=2), access="pro")
        rows = {c["title"]: c for c in self.client.get(f"{BASE}/live-classes/?{self.wide()}").data["data"]}
        self.assertFalse(rows["pro now"]["can_join"])

    def test_cancelled_class_shows_but_has_no_link(self):
        now = timezone.now()
        cancelled = self.make("cancelled", now + timedelta(hours=2), is_cancelled=True)
        self.as_free()
        row = self.detail(cancelled)
        self.assertEqual(row["status"], "cancelled")
        self.assertIsNone(row["zoom_url"])

    def test_class_without_an_instructor(self):
        lone = self.make("No teacher", instructor=None)
        self.as_free()
        self.assertIsNone(self.detail(lone)["instructor"])

    def test_times_are_sent_with_the_indian_offset(self):
        lc = self.make("IST", datetime(2026, 12, 10, 7, 0, tzinfo=IST), minutes=45)
        self.as_free()
        row = self.detail(lc)
        self.assertTrue(row["starts_at"].startswith("2026-12-10T07:00:00"), row["starts_at"])
        self.assertTrue(row["starts_at"].endswith("+05:30"), row["starts_at"])
        self.assertTrue(row["ends_at"].startswith("2026-12-10T07:45:00"), row["ends_at"])
        self.assertTrue(row["join_opens_at"].startswith("2026-12-10T06:50:00"), row["join_opens_at"])


class QueryCountTests(LiveTestCase):
    def test_a_busy_week_does_not_run_a_query_per_class(self):
        for i in range(25):
            self.make(f"C{i}", timezone.now() + timedelta(hours=i + 1), access="pro" if i % 2 else "free")
        self.as_free()
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(f"{BASE}/live-classes/?{self.wide()}")
        self.assertEqual(res.data["meta"]["total"], 25)
        self.assertLess(len(ctx), 10, "list is running extra queries per class")
