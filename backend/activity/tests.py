from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import Asana, AsanaCategory, Instructor, Video, VideoCategory
from gallery.models import Album, Photo
from live.models import LiveClass
from plans.models import Plan, Subscription

from .models import Badge, FavoriteAsana, FavoriteVideo, PracticeLog, UserBadge
from .services import award_badges, compute_stats, streaks

BASE = "/api/v1"
IST = ZoneInfo("Asia/Kolkata")
SECRET_ZOOM = "https://zoom.us/j/SECRET_PRO_CLASS"
SECRET_VIDEO = "https://youtu.be/SECRET_PRO_VIDEO"
BADGES = [("first_breath", "First breath"), ("streak_3", "3-day streak"), ("early_bird", "Early bird"),
          ("streak_7", "7-day streak"), ("classes_10", "10 classes"), ("zen_master", "Zen master")]


def member(email="free@example.com", pro=False, name="Priya Sharma"):
    user = User.objects.create_user(email=email, password="Lotus-Flow-2026", name=name)
    if pro:
        plan, _ = Plan.objects.get_or_create(code="yearly", defaults=dict(name="Yearly", price=1999, duration_days=365))
        now = timezone.now()
        Subscription.objects.create(user=user, plan=plan, started_at=now, current_period_end=now + timedelta(days=100))
    return user


def log(user, days_ago=0, minutes=10, kind="breathing", **kw):
    return PracticeLog.objects.create(user=user, kind=kind, minutes=minutes,
                                      practiced_on=timezone.localdate() - timedelta(days=days_ago), **kw)


class ActivityTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        for code, name in BADGES:
            Badge.objects.create(code=code, name=name, description=f"About {name}", icon="x")
        cat = AsanaCategory.objects.create(name="Standing")
        vcat = VideoCategory.objects.create(name="Yoga")
        cls.teacher = Instructor.objects.create(name="Anjali Rao", title="Senior instructor")
        cls.asana = Asana.objects.create(name="Mountain", category=cat, access="free", sort_order=1)
        cls.pro_asana = Asana.objects.create(name="Warrior II", category=cat, access="pro", sort_order=2)
        cls.hidden_asana = Asana.objects.create(name="Draft", category=cat, is_published=False)
        cls.video = Video.objects.create(title="Morning Stretch", category=vcat, instructor=cls.teacher, access="free",
                                         duration_seconds=600, video_url="https://youtu.be/free", is_featured=False)
        cls.pro_video = Video.objects.create(title="Power Flow", category=vcat, instructor=cls.teacher, access="pro",
                                             duration_seconds=900, video_url=SECRET_VIDEO)
        cls.hidden_video = Video.objects.create(title="Hidden", category=vcat, video_url="https://youtu.be/h", is_published=False)

    def setUp(self):
        cache.clear()

    def sign_in(self, user):
        res = self.client.post(f"{BASE}/auth/login/", {"email": user.email, "password": "Lotus-Flow-2026"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return user

    def as_free(self):
        return self.sign_in(member())

    def as_pro(self):
        return self.sign_in(member("pro@example.com", pro=True))

    def make_class(self, title="Class", starts=None, minutes=45, access="free", link="https://zoom.us/j/ok", **kw):
        return LiveClass.objects.create(title=title, instructor=self.teacher, starts_at=starts or timezone.now() + timedelta(days=1),
                                        duration_min=minutes, zoom_url=link, access=access, **kw)

    def practice(self, **body):
        return self.client.post(f"{BASE}/me/practice/", body, format="json")


# =====================================================================================
class StreakMathTests(APITestCase):
    """The streak rules on their own, with no database."""

    def days(self, *ago):
        today = timezone.localdate()
        return {today - timedelta(days=n) for n in ago}, today

    def test_no_days(self):
        days, today = self.days()
        self.assertEqual(streaks(days, today), (0, 0))

    def test_today_counts(self):
        days, today = self.days(0, 1, 2)
        self.assertEqual(streaks(days, today), (3, 3))

    def test_streak_is_kept_until_a_whole_day_is_missed(self):
        days, today = self.days(1, 2, 3)            # nothing yet today
        self.assertEqual(streaks(days, today), (3, 3))

    def test_missing_yesterday_breaks_it(self):
        days, today = self.days(2, 3, 4)
        self.assertEqual(streaks(days, today), (0, 3))

    def test_a_gap_starts_a_new_run(self):
        days, today = self.days(0, 2, 3, 4, 5, 6)   # today alone, then a 5-day run ending 2 days ago
        self.assertEqual(streaks(days, today), (1, 5))

    def test_long_run_across_a_month_boundary(self):
        days, today = self.days(*range(0, 40))
        self.assertEqual(streaks(days, today), (40, 40))


class StatsTests(ActivityTestCase):
    def test_needs_login(self):
        self.assertEqual(self.client.get(f"{BASE}/me/stats/").status_code, 401)

    def test_new_member_has_zeros_and_a_monday_first_week(self):
        self.as_free()
        res = self.client.get(f"{BASE}/me/stats/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual((res.data["total_minutes"], res.data["today_minutes"], res.data["week_minutes"], res.data["classes_joined"]), (0, 0, 0, 0))
        self.assertEqual(res.data["streak"], {"current": 0, "longest": 0, "practiced_today": False})
        week = res.data["week"]
        self.assertEqual([d["weekday"] for d in week], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
        self.assertEqual(sum(d["is_today"] for d in week), 1)
        today = timezone.localdate()
        for d in week:
            self.assertEqual(d["is_future"], d["date"] > today.isoformat())

    def test_minutes_streak_and_week(self):
        user = self.as_free()
        log(user, 0, 8)
        log(user, 0, 20)           # two practices on one day add up
        log(user, 1, 50)
        log(user, 2, 34)
        log(user, 20, 30)          # old: counts in the total, not in this week or the streak
        res = self.client.get(f"{BASE}/me/stats/")
        self.assertEqual(res.data["total_minutes"], 142)
        self.assertEqual(res.data["today_minutes"], 28)
        self.assertEqual(res.data["streak"], {"current": 3, "longest": 3, "practiced_today": True})
        today_row = next(d for d in res.data["week"] if d["is_today"])
        self.assertEqual(today_row["minutes"], 28)
        monday = timezone.localdate() - timedelta(days=timezone.localdate().weekday())
        expected_week = sum(m for n, m in [(0, 28), (1, 50), (2, 34)] if timezone.localdate() - timedelta(days=n) >= monday)
        self.assertEqual(res.data["week_minutes"], expected_week)

    def test_streak_survives_a_day_with_nothing_yet(self):
        user = self.as_free()
        for n in (1, 2, 3):
            log(user, n)
        data = self.client.get(f"{BASE}/me/stats/").data
        self.assertEqual(data["streak"]["current"], 3)
        self.assertFalse(data["streak"]["practiced_today"])

    def test_classes_joined_counts_live_classes_only(self):
        user = self.as_free()
        lc = self.make_class(starts=timezone.now() - timedelta(hours=1))
        log(user, 0, 30, kind="live_class", live_class=lc)
        log(user, 0, 10)
        self.assertEqual(self.client.get(f"{BASE}/me/stats/").data["classes_joined"], 1)

    def test_members_do_not_see_each_others_numbers(self):
        other = member("other@example.com")
        log(other, 0, 99)
        self.as_free()
        self.assertEqual(self.client.get(f"{BASE}/me/stats/").data["total_minutes"], 0)


# =====================================================================================
class PracticeTests(ActivityTestCase):
    def test_needs_login(self):
        self.assertEqual(self.practice(kind="breathing", minutes=5).status_code, 401)

    def test_log_a_video_practice(self):
        user = self.as_free()
        res = self.practice(kind="video", video_id=self.video.pk, minutes=12)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["practice"]["video_id"], self.video.pk)
        self.assertEqual(res.data["practice"]["practiced_on"], str(timezone.localdate()))
        self.assertEqual(res.data["stats"]["total_minutes"], 12)
        self.assertEqual(res.data["stats"]["streak"]["current"], 1)
        self.assertIn("first_breath", [b["code"] for b in res.data["new_badges"]])
        self.assertEqual(PracticeLog.objects.filter(user=user).count(), 1)

    def test_log_an_asana_and_a_breathing_practice(self):
        self.as_free()
        self.assertEqual(self.practice(kind="asana", asana_id=self.asana.pk, minutes=3).status_code, 201)
        self.assertEqual(self.practice(kind="breathing", minutes=1).status_code, 201)

    def test_each_kind_needs_the_matching_item(self):
        self.as_free()
        self.assertEqual(self.practice(kind="video", minutes=5).status_code, 400)                                  # video with no video
        self.assertEqual(self.practice(kind="asana", minutes=5, video_id=self.video.pk).status_code, 400)          # asana with a video
        self.assertEqual(self.practice(kind="breathing", minutes=5, video_id=self.video.pk).status_code, 400)       # breathing with an item
        self.assertEqual(self.practice(kind="live_class", minutes=5).status_code, 400)
        self.assertEqual(self.practice(kind="dancing", minutes=5).status_code, 400)                                 # unknown kind

    def test_unknown_or_hidden_items_are_refused(self):
        self.as_pro()
        self.assertEqual(self.practice(kind="video", video_id=99999, minutes=5).status_code, 400)
        self.assertEqual(self.practice(kind="video", video_id=self.hidden_video.pk, minutes=5).status_code, 400)
        self.assertEqual(self.practice(kind="asana", asana_id=self.hidden_asana.pk, minutes=5).status_code, 400)

    def test_cannot_log_practice_on_something_locked(self):
        user = self.as_free()
        res = self.practice(kind="video", video_id=self.pro_video.pk, minutes=5)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.data["error"], "pro_required")
        self.assertEqual(self.practice(kind="asana", asana_id=self.pro_asana.pk, minutes=5).status_code, 403)
        self.assertFalse(PracticeLog.objects.filter(user=user).exists())

    def test_pro_member_can_log_a_pro_video(self):
        self.as_pro()
        self.assertEqual(self.practice(kind="video", video_id=self.pro_video.pk, minutes=5).status_code, 201)

    def test_minutes_must_be_reasonable(self):
        self.as_free()
        for bad in (0, -5, 241, "abc"):
            self.assertEqual(self.practice(kind="breathing", minutes=bad).status_code, 400, bad)
        self.assertEqual(self.practice(kind="breathing", minutes=240).status_code, 201)

    def test_dates_cannot_be_in_the_future_or_too_old(self):
        self.as_free()
        today = timezone.localdate()
        self.assertEqual(self.practice(kind="breathing", minutes=5, practiced_on=str(today + timedelta(days=1))).status_code, 400)
        self.assertEqual(self.practice(kind="breathing", minutes=5, practiced_on=str(today - timedelta(days=8))).status_code, 400)
        self.assertEqual(self.practice(kind="breathing", minutes=5, practiced_on=str(today - timedelta(days=7))).status_code, 201)
        self.assertEqual(self.practice(kind="breathing", minutes=5, practiced_on=str(today - timedelta(days=1))).status_code, 201)
        self.assertEqual(self.practice(kind="breathing", minutes=5, practiced_on="not-a-date").status_code, 400)

    def test_one_day_cannot_exceed_24_hours(self):
        user = self.as_free()
        log(user, 0, 1400)
        self.assertEqual(self.practice(kind="breathing", minutes=41).status_code, 400)
        self.assertEqual(self.practice(kind="breathing", minutes=40).status_code, 201)

    def test_live_class_must_have_started_and_can_be_logged_once(self):
        user = self.as_free()
        future = self.make_class("Tomorrow", timezone.now() + timedelta(days=1))
        self.assertEqual(self.practice(kind="live_class", live_class_id=future.pk, minutes=30).status_code, 400)  # not started
        running = self.make_class("Running", timezone.now() - timedelta(minutes=20))
        first = self.practice(kind="live_class", live_class_id=running.pk, minutes=30)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.data["stats"]["classes_joined"], 1)
        again = self.practice(kind="live_class", live_class_id=running.pk, minutes=30)
        self.assertEqual(again.status_code, 400)                                                                   # not counted twice
        self.assertEqual(PracticeLog.objects.filter(user=user, kind="live_class").count(), 1)

    def test_cancelled_or_locked_class_cannot_be_logged(self):
        self.as_free()
        started = timezone.now() - timedelta(minutes=20)
        cancelled = self.make_class("Cancelled", started, is_cancelled=True)
        locked = self.make_class("Pro class", started, access="pro", link=SECRET_ZOOM)
        self.assertEqual(self.practice(kind="live_class", live_class_id=cancelled.pk, minutes=20).status_code, 400)
        self.assertEqual(self.practice(kind="live_class", live_class_id=locked.pk, minutes=20).status_code, 403)

    def test_a_practice_is_for_the_signed_in_member_only(self):
        a = self.as_free()
        self.practice(kind="breathing", minutes=10)
        b = self.sign_in(member("b@example.com"))
        self.assertEqual(PracticeLog.objects.filter(user=b).count(), 0)
        self.assertEqual(PracticeLog.objects.filter(user=a).count(), 1)


# =====================================================================================
class BadgeTests(ActivityTestCase):
    def test_list_shows_every_badge_with_earned_flags(self):
        self.as_free()
        res = self.client.get(f"{BASE}/me/badges/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["meta"], {"earned": 0, "total": 6})
        self.assertEqual([b["code"] for b in res.data["data"]], [c for c, _ in BADGES])
        self.assertTrue(all(b["earned"] is False and b["earned_at"] is None for b in res.data["data"]))

    def test_badge_is_awarded_once_and_listed_as_earned(self):
        self.as_free()
        first = self.practice(kind="breathing", minutes=5)
        self.assertIn("first_breath", [b["code"] for b in first.data["new_badges"]])
        second = self.practice(kind="breathing", minutes=5)
        self.assertNotIn("first_breath", [b["code"] for b in second.data["new_badges"]])  # only announced the first time
        rows = {b["code"]: b for b in self.client.get(f"{BASE}/me/badges/").data["data"]}
        self.assertTrue(rows["first_breath"]["earned"])
        self.assertIsNotNone(rows["first_breath"]["earned_at"])
        self.assertFalse(rows["streak_3"]["earned"])

    def test_streak_badges(self):
        user = self.as_free()
        log(user, 2)
        log(user, 1)
        res = self.practice(kind="breathing", minutes=5)   # third day in a row
        codes = [b["code"] for b in res.data["new_badges"]]
        self.assertIn("streak_3", codes)
        self.assertNotIn("streak_7", codes)
        for n in (3, 4, 5, 6):
            log(user, n)
        self.assertIn("streak_7", [b.code for b in award_badges(user)])

    def test_zen_master_at_1000_minutes(self):
        user = self.as_free()
        log(user, 3, 200)
        log(user, 4, 200)
        log(user, 5, 200)
        log(user, 6, 200)
        log(user, 7, 190)                                   # 990 so far
        self.assertNotIn("zen_master", [b.code for b in award_badges(user)])
        res = self.practice(kind="breathing", minutes=10)   # 1000
        self.assertIn("zen_master", [b["code"] for b in res.data["new_badges"]])

    def test_ten_classes_badge(self):
        user = self.as_free()
        for i in range(9):
            lc = self.make_class(f"C{i}", timezone.now() - timedelta(hours=2 + i))
            log(user, 0, 5, kind="live_class", live_class=lc)
        self.assertNotIn("classes_10", [b.code for b in award_badges(user)])
        tenth = self.make_class("C9", timezone.now() - timedelta(minutes=30))
        res = self.practice(kind="live_class", live_class_id=tenth.pk, minutes=20)
        self.assertIn("classes_10", [b["code"] for b in res.data["new_badges"]])

    def test_early_bird_only_before_seven_in_the_morning_ist(self):
        user = member("early@example.com")
        log(user, 0)
        today = timezone.localdate()
        at = lambda h, m: datetime(today.year, today.month, today.day, h, m, tzinfo=IST)
        self.assertNotIn("early_bird", [b.code for b in award_badges(user, now=at(7, 30), practiced_on=today)])
        self.assertNotIn("early_bird", [b.code for b in award_badges(user, now=at(6, 30), practiced_on=today - timedelta(days=1))])  # back-dated
        self.assertIn("early_bird", [b.code for b in award_badges(user, now=at(6, 30), practiced_on=today)])

    def test_a_badge_missing_from_the_table_is_simply_skipped(self):
        Badge.objects.filter(code="first_breath").delete()
        user = self.as_free()
        res = self.practice(kind="breathing", minutes=5)
        self.assertEqual(res.status_code, 201)
        self.assertNotIn("first_breath", [b["code"] for b in res.data["new_badges"]])


# =====================================================================================
class FavoriteTests(ActivityTestCase):
    def add(self, kind, pk):
        return self.client.post(f"{BASE}/me/favorites/", {"item_type": kind, "item_id": pk}, format="json")

    def test_needs_login(self):
        self.assertEqual(self.client.get(f"{BASE}/me/favorites/").status_code, 401)
        self.assertEqual(self.client.delete(f"{BASE}/me/favorites/video/1/").status_code, 401)

    def test_save_list_and_remove(self):
        self.as_free()
        self.assertEqual(self.add("video", self.video.pk).status_code, 201)
        self.assertEqual(self.add("asana", self.asana.pk).status_code, 201)
        res = self.client.get(f"{BASE}/me/favorites/")
        self.assertEqual([v["title"] for v in res.data["videos"]], ["Morning Stretch"])
        self.assertEqual([a["name"] for a in res.data["asanas"]], ["Mountain"])
        self.assertEqual(self.client.delete(f"{BASE}/me/favorites/video/{self.video.pk}/").status_code, 204)
        self.assertEqual(self.client.get(f"{BASE}/me/favorites/").data["videos"], [])

    def test_saving_twice_makes_one_row(self):
        user = self.as_free()
        self.assertEqual(self.add("video", self.video.pk).status_code, 201)
        self.assertEqual(self.add("video", self.video.pk).status_code, 200)
        self.assertEqual(FavoriteVideo.objects.filter(user=user).count(), 1)

    def test_removing_something_not_saved_is_fine(self):
        self.as_free()
        self.assertEqual(self.client.delete(f"{BASE}/me/favorites/video/99999/").status_code, 204)

    def test_bad_requests(self):
        self.as_free()
        self.assertEqual(self.add("song", 1).status_code, 400)
        self.assertEqual(self.add("video", 99999).status_code, 404)
        self.assertEqual(self.add("video", self.hidden_video.pk).status_code, 404)
        self.assertEqual(self.add("asana", self.hidden_asana.pk).status_code, 404)
        self.assertEqual(self.client.delete(f"{BASE}/me/favorites/song/1/").status_code, 400)

    def test_newest_saved_comes_first(self):
        user = self.as_free()
        a = FavoriteVideo.objects.create(user=user, video=self.video)
        b = FavoriteVideo.objects.create(user=user, video=self.pro_video)
        FavoriteVideo.objects.filter(pk=a.pk).update(created_at=timezone.now() - timedelta(days=1))
        titles = [v["title"] for v in self.client.get(f"{BASE}/me/favorites/").data["videos"]]
        self.assertEqual(titles, ["Power Flow", "Morning Stretch"])

    def test_a_locked_item_can_be_saved_but_still_shows_locked_and_has_no_link(self):
        self.as_free()
        self.assertEqual(self.add("video", self.pro_video.pk).status_code, 201)
        res = self.client.get(f"{BASE}/me/favorites/")
        self.assertTrue(res.data["videos"][0]["locked"])
        self.assertNotIn(b"SECRET_PRO_VIDEO", res.content)

    def test_items_hidden_later_disappear_from_the_list(self):
        user = self.as_free()
        FavoriteVideo.objects.create(user=user, video=self.video)
        Video.objects.filter(pk=self.video.pk).update(is_published=False)
        self.assertEqual(self.client.get(f"{BASE}/me/favorites/").data["videos"], [])

    def test_members_have_their_own_lists(self):
        a = self.as_free()
        self.add("video", self.video.pk)
        self.sign_in(member("b@example.com"))
        self.assertEqual(self.client.get(f"{BASE}/me/favorites/").data["videos"], [])

    def test_detail_pages_say_whether_the_item_is_saved(self):
        self.as_free()
        self.assertFalse(self.client.get(f"{BASE}/videos/{self.video.pk}/").data["is_favorite"])
        self.assertFalse(self.client.get(f"{BASE}/asanas/{self.asana.pk}/").data["is_favorite"])
        self.add("video", self.video.pk)
        self.add("asana", self.asana.pk)
        self.assertTrue(self.client.get(f"{BASE}/videos/{self.video.pk}/").data["is_favorite"])
        self.assertTrue(self.client.get(f"{BASE}/asanas/{self.asana.pk}/").data["is_favorite"])


# =====================================================================================
class HomeTests(ActivityTestCase):
    def test_needs_login(self):
        self.assertEqual(self.client.get(f"{BASE}/home/").status_code, 401)

    def test_everything_for_the_home_screen_in_one_call(self):
        user = self.as_free()
        log(user, 1, 30)
        log(user, 2, 30)
        album = Album.objects.create(name="Events")
        Photo.objects.create(album=album, caption="Sunrise", image="gallery/a.jpg")
        self.make_class("Morning Vinyasa", timezone.now() + timedelta(hours=2))
        res = self.client.get(f"{BASE}/home/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["user"], {"name": "Priya Sharma", "first_name": "Priya"})
        self.assertEqual(res.data["plan"], "free")
        self.assertEqual(res.data["streak"]["current"], 2)
        self.assertEqual(len(res.data["streak"]["week"]), 7)
        self.assertEqual([c["title"] for c in res.data["live_classes"]], ["Morning Vinyasa"])
        self.assertEqual([a["name"] for a in res.data["asanas"]], ["Mountain", "Warrior II"])  # hidden one excluded
        self.assertEqual(len(res.data["videos"]), 2)
        self.assertEqual([p["caption"] for p in res.data["photos"]], ["Sunrise"])

    def test_plan_for_a_pro_member(self):
        self.as_pro()
        self.assertEqual(self.client.get(f"{BASE}/home/").data["plan"], "pro")

    def test_only_the_next_three_classes_that_are_on_or_coming(self):
        now = timezone.now()
        self.make_class("Finished", now - timedelta(hours=3))
        self.make_class("Cancelled", now + timedelta(hours=1), is_cancelled=True)
        self.make_class("On now", now - timedelta(minutes=10))
        self.make_class("Later A", now + timedelta(hours=5))
        self.make_class("Later B", now + timedelta(days=1))
        self.make_class("Later C", now + timedelta(days=2))
        self.as_free()
        titles = [c["title"] for c in self.client.get(f"{BASE}/home/").data["live_classes"]]
        self.assertEqual(titles, ["On now", "Later A", "Later B"])

    def test_featured_video_comes_first(self):
        Video.objects.filter(pk=self.pro_video.pk).update(is_featured=True)
        self.as_free()
        self.assertEqual(self.client.get(f"{BASE}/home/").data["videos"][0]["title"], "Power Flow")

    def test_locked_items_leak_no_links(self):
        self.make_class("Pro class", timezone.now() + timedelta(hours=1), access="pro", link=SECRET_ZOOM)
        self.as_free()
        res = self.client.get(f"{BASE}/home/")
        self.assertTrue(res.data["live_classes"][0]["locked"])
        self.assertIsNone(res.data["live_classes"][0]["zoom_url"])
        self.assertNotIn(b"SECRET_PRO_CLASS", res.content)
        self.assertNotIn(b"SECRET_PRO_VIDEO", res.content)
        self.assertTrue(next(a for a in res.data["asanas"] if a["name"] == "Warrior II")["locked"])

    def test_pro_member_sees_pro_links_on_home(self):
        self.make_class("Pro class", timezone.now() + timedelta(hours=1), access="pro", link=SECRET_ZOOM)
        self.as_pro()
        self.assertEqual(self.client.get(f"{BASE}/home/").data["live_classes"][0]["zoom_url"], SECRET_ZOOM)

    def test_an_empty_app_still_answers(self):
        LiveClass.objects.all().delete()
        Video.objects.all().delete()
        Asana.objects.all().delete()
        self.as_free()
        res = self.client.get(f"{BASE}/home/")
        self.assertEqual(res.status_code, 200)
        for key in ("live_classes", "asanas", "videos", "photos"):
            self.assertEqual(res.data[key], [])

    def test_home_stays_fast_with_lots_of_content(self):
        cat = AsanaCategory.objects.first()
        vcat = VideoCategory.objects.first()
        album = Album.objects.create(name="Big")
        for i in range(30):
            Asana.objects.create(name=f"P{i}", category=cat)
            Video.objects.create(title=f"V{i}", category=vcat, instructor=self.teacher, video_url="https://youtu.be/x")
            Photo.objects.create(album=album, caption=f"Ph{i}", image="gallery/x.jpg")
            self.make_class(f"C{i}", timezone.now() + timedelta(hours=i + 1))
        self.as_free()
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(f"{BASE}/home/")
        self.assertEqual(res.status_code, 200)
        self.assertLess(len(ctx), 15, "home is running extra queries per item")
