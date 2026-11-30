from datetime import timedelta

from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from activity.models import VideoProgress
from plans.models import Plan, Subscription

from .models import Asana, AsanaCategory, AsanaStep, Benefit, Instructor, Video, VideoCategory

BASE = "/api/v1"
SECRET_LINK = "https://youtu.be/SECRET_LINK_ONLY_FOR_UNLOCKED"


def member(email="free@example.com", pro=False):
    user = User.objects.create_user(email=email, password="Lotus-Flow-2026", name="Member")
    if pro:
        plan, _ = Plan.objects.get_or_create(code="yearly", defaults=dict(name="Yearly", price=1999, duration_days=365))
        now = timezone.now()
        Subscription.objects.create(user=user, plan=plan, started_at=now, current_period_end=now + timedelta(days=100))
    return user


class CatalogTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.standing = AsanaCategory.objects.create(name="Standing", sort_order=1)
        cls.seated = AsanaCategory.objects.create(name="Seated", sort_order=2)
        cls.focus = Benefit.objects.create(name="Focus")
        cls.calm = Benefit.objects.create(name="Calm mind")

        cls.mountain = Asana.objects.create(name="Mountain", sanskrit_name="Tadasana", category=cls.standing, access="free", sort_order=1,
                                            safety_tip="Skip the overhead reach if dizzy.")
        cls.mountain.benefits.set([cls.focus, cls.calm])
        AsanaStep.objects.create(asana=cls.mountain, step_no=2, title="Lengthen", instruction="Stand tall.")
        AsanaStep.objects.create(asana=cls.mountain, step_no=1, title="Feet together", instruction="Spread your toes.", breathing_cue="Breathe naturally")
        cls.easy = Asana.objects.create(name="Easy Pose", sanskrit_name="Sukhasana", category=cls.seated, access="free", sort_order=2)
        cls.warrior = Asana.objects.create(name="Warrior II", sanskrit_name="Virabhadrasana II", category=cls.standing, access="pro", sort_order=3)
        AsanaStep.objects.create(asana=cls.warrior, step_no=1, title="SECRET STEP", instruction="Only for Pro members.")
        cls.hidden_asana = Asana.objects.create(name="Draft Pose", category=cls.standing, access="free", is_published=False)

        cls.yoga = VideoCategory.objects.create(name="Yoga")
        cls.sleep = VideoCategory.objects.create(name="Sleep")
        cls.anjali = Instructor.objects.create(name="Anjali Rao", title="Senior instructor")
        cls.v_free = Video.objects.create(title="Gentle Morning Stretch", category=cls.yoga, instructor=cls.anjali, access="free",
                                          duration_seconds=750, video_url="https://youtu.be/free_video", is_featured=True, description="A soft wake-up.")
        cls.v_free2 = Video.objects.create(title="Yoga for Back Relief", category=cls.yoga, instructor=cls.anjali, access="free",
                                           duration_seconds=1080, video_url="https://youtu.be/free_video_2")
        cls.v_pro = Video.objects.create(title="Power Yoga Flow", category=cls.yoga, instructor=cls.anjali, access="pro",
                                         duration_seconds=1800, video_url=SECRET_LINK)
        cls.v_sleep = Video.objects.create(title="Deep Sleep Nidra", category=cls.sleep, access="pro", duration_seconds=1500,
                                           video_url="https://vimeo.com/123")
        cls.v_hidden = Video.objects.create(title="Hidden Video", category=cls.yoga, access="free", duration_seconds=60,
                                            video_url="https://youtu.be/hidden", is_published=False, is_featured=True)

    def setUp(self):
        cache.clear()

    def sign_in(self, user):
        res = self.client.post(f"{BASE}/auth/login/", {"email": user.email, "password": "Lotus-Flow-2026"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return user

    def as_free(self):
        return self.sign_in(member("free@example.com"))

    def as_pro(self):
        return self.sign_in(member("pro@example.com", pro=True))


class LoginRequiredTests(CatalogTestCase):
    def test_every_endpoint_needs_login(self):
        paths = ["/asanas/", f"/asanas/{self.mountain.pk}/", "/asana-categories/", "/videos/", f"/videos/{self.v_free.pk}/",
                 "/videos/featured/", "/videos/continue-watching/", "/video-categories/"]
        for p in paths:
            self.assertEqual(self.client.get(BASE + p).status_code, 401, p)
        self.assertEqual(self.client.post(f"{BASE}/videos/{self.v_free.pk}/progress/", {"seconds_watched": 5}, format="json").status_code, 401)


class AsanaListTests(CatalogTestCase):
    def test_free_member_sees_all_published_poses_with_locks(self):
        self.as_free()
        res = self.client.get(f"{BASE}/asanas/")
        self.assertEqual(res.status_code, 200)
        names = {a["name"]: a for a in res.data["data"]}
        self.assertEqual(set(names), {"Mountain", "Easy Pose", "Warrior II"})  # the unpublished one is hidden
        self.assertFalse(names["Mountain"]["locked"])
        self.assertTrue(names["Warrior II"]["locked"])
        self.assertEqual(res.data["meta"]["total"], 3)
        self.assertEqual(res.data["meta"]["free"], 2)

    def test_pro_member_has_nothing_locked(self):
        self.as_pro()
        res = self.client.get(f"{BASE}/asanas/")
        self.assertTrue(all(not a["locked"] for a in res.data["data"]))

    def test_list_item_shape(self):
        self.as_free()
        item = self.client.get(f"{BASE}/asanas/").data["data"][0]
        self.assertEqual(item["name"], "Mountain")
        self.assertEqual(item["duration_text"], "2 min")
        self.assertEqual(item["level"], "beginner")
        self.assertEqual(item["level_label"], "Beginner")
        self.assertEqual(item["category"], "Standing")
        self.assertIsNone(item["cover_image"])
        self.assertNotIn("steps", item)

    def test_filter_by_category_name_and_id(self):
        self.as_free()
        by_name = self.client.get(f"{BASE}/asanas/?category=standing").data
        self.assertEqual({a["name"] for a in by_name["data"]}, {"Mountain", "Warrior II"})
        by_id = self.client.get(f"{BASE}/asanas/?category={self.seated.pk}").data
        self.assertEqual([a["name"] for a in by_id["data"]], ["Easy Pose"])

    def test_search_matches_english_and_sanskrit_names(self):
        self.as_free()
        self.assertEqual([a["name"] for a in self.client.get(f"{BASE}/asanas/?q=mount").data["data"]], ["Mountain"])
        self.assertEqual([a["name"] for a in self.client.get(f"{BASE}/asanas/?q=sukha").data["data"]], ["Easy Pose"])
        self.assertEqual(self.client.get(f"{BASE}/asanas/?q=zzz").data["data"], [])

    def test_filter_by_access(self):
        self.as_free()
        pro_only = self.client.get(f"{BASE}/asanas/?access=pro").data
        self.assertEqual([a["name"] for a in pro_only["data"]], ["Warrior II"])
        self.assertEqual(self.client.get(f"{BASE}/asanas/?access=nonsense").data["meta"]["total"], 3)  # unknown value is ignored

    def test_free_count_follows_the_filter(self):
        self.as_free()
        meta = self.client.get(f"{BASE}/asanas/?category=Standing").data["meta"]
        self.assertEqual((meta["total"], meta["free"]), (2, 1))

    def test_paging(self):
        self.as_free()
        page = self.client.get(f"{BASE}/asanas/?limit=2&offset=2").data
        self.assertEqual(len(page["data"]), 1)
        self.assertEqual(page["meta"]["total"], 3)

    def test_each_video_says_which_player_it_uses_but_not_the_link(self):
        self.as_free()
        titles = {v["title"]: v for v in self.client.get(f"{BASE}/videos/").data["data"]}
        self.assertEqual(titles["Gentle Morning Stretch"]["provider"], "youtube")
        self.assertEqual(titles["Deep Sleep Nidra"]["provider"], "vimeo")
        self.assertNotIn("video_url", titles["Gentle Morning Stretch"])

    def test_filter_by_provider(self):
        self.as_free()
        youtube = self.client.get(f"{BASE}/videos/?provider=youtube")
        self.assertEqual({v["title"] for v in youtube.data["data"]}, {"Gentle Morning Stretch", "Yoga for Back Relief", "Power Yoga Flow"})
        self.assertEqual((youtube.data["meta"]["total"], youtube.data["meta"]["free"]), (3, 2))
        self.assertEqual({v["title"] for v in self.client.get(f"{BASE}/videos/?provider=vimeo").data["data"]}, {"Deep Sleep Nidra"})
        # free YouTube videos only (what the shelf on the Videos screen asks for)
        shelf = self.client.get(f"{BASE}/videos/?provider=youtube&access=free")
        self.assertEqual({v["title"] for v in shelf.data["data"]}, {"Gentle Morning Stretch", "Yoga for Back Relief"})
        # an unknown provider is ignored, like an unknown access value
        self.assertEqual(self.client.get(f"{BASE}/videos/?provider=tiktok").data["meta"]["total"], 4)

    def test_lookalike_links_are_not_youtube(self):
        for url in ("https://notyoutube.com/abc", "https://vimeo.com/1?ref=youtube.com", "https://youtube.com.evil.example/abc", "http://example.com/youtu.be/x"):
            Video.objects.create(title=f"Fake {url}", category=self.yoga, video_url=url)
        self.as_free()
        res = self.client.get(f"{BASE}/videos/?provider=youtube")
        self.assertEqual(res.data["meta"]["total"], 3)  # still only the three real YouTube videos
        fakes = [v for v in self.client.get(f"{BASE}/videos/?limit=100").data["data"] if v["title"].startswith("Fake")]
        self.assertTrue(fakes and all(v["provider"] != "youtube" for v in fakes))

    def test_youtube_filter_matches_the_provider_label_for_common_links(self):
        for i, url in enumerate(("https://www.youtube.com/watch?v=abc", "https://youtube.com/embed/abc", "https://m.youtube.com/watch?v=a",
                                 "https://www.youtube-nocookie.com/embed/abc", "https://youtu.be/abc?t=5")):
            Video.objects.create(title=f"Real {i}", category=self.yoga, video_url=url)
        self.as_free()
        data = self.client.get(f"{BASE}/videos/?provider=youtube&limit=100").data["data"]
        real = [v for v in data if v["title"].startswith("Real")]
        self.assertEqual(len(real), 5)
        self.assertTrue(all(v["provider"] == "youtube" for v in real))

    def test_a_long_list_does_not_run_a_query_per_item(self):
        for i in range(30):
            Asana.objects.create(name=f"Pose {i}", category=self.standing, access="pro" if i % 2 else "free")
        self.as_free()
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(f"{BASE}/asanas/?limit=100")
        self.assertEqual(res.data["meta"]["total"], 33)
        self.assertLess(len(ctx), 10, "list is running extra queries per item")


class AsanaDetailTests(CatalogTestCase):
    def test_free_pose_detail(self):
        self.as_free()
        res = self.client.get(f"{BASE}/asanas/{self.mountain.pk}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([s["step_no"] for s in res.data["steps"]], [1, 2])  # in order, even though step 2 was created first
        self.assertEqual(res.data["steps"][0]["breathing_cue"], "Breathe naturally")
        self.assertEqual(sorted(res.data["benefits"]), ["Calm mind", "Focus"])
        self.assertEqual(res.data["safety_tip"], "Skip the overhead reach if dizzy.")

    def test_pro_pose_is_refused_for_a_free_member_and_leaks_nothing(self):
        self.as_free()
        res = self.client.get(f"{BASE}/asanas/{self.warrior.pk}/")
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.data["error"], "pro_required")
        self.assertNotIn(b"SECRET STEP", res.content)

    def test_pro_member_can_open_a_pro_pose(self):
        self.as_pro()
        res = self.client.get(f"{BASE}/asanas/{self.warrior.pk}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["steps"][0]["title"], "SECRET STEP")

    def test_unpublished_and_missing_poses_are_404(self):
        self.as_pro()
        self.assertEqual(self.client.get(f"{BASE}/asanas/{self.hidden_asana.pk}/").status_code, 404)
        self.assertEqual(self.client.get(f"{BASE}/asanas/99999/").status_code, 404)

    def test_member_who_lost_pro_is_locked_again(self):
        user = self.as_pro()
        Subscription.objects.filter(user=user).update(current_period_end=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.client.get(f"{BASE}/asanas/{self.warrior.pk}/").status_code, 403)


class CategoryTests(CatalogTestCase):
    def test_asana_categories_count_only_published_poses(self):
        self.as_free()
        rows = {c["name"]: c["count"] for c in self.client.get(f"{BASE}/asana-categories/").data["data"]}
        self.assertEqual(rows, {"Standing": 2, "Seated": 1})  # "Draft Pose" is not counted

    def test_video_categories(self):
        self.as_free()
        rows = {c["name"]: c["count"] for c in self.client.get(f"{BASE}/video-categories/").data["data"]}
        self.assertEqual(rows, {"Yoga": 3, "Sleep": 1})  # hidden video is not counted


class VideoListTests(CatalogTestCase):
    def test_list_has_locks_but_never_the_video_link(self):
        self.as_free()
        res = self.client.get(f"{BASE}/videos/")
        self.assertEqual(res.status_code, 200)
        titles = {v["title"]: v for v in res.data["data"]}
        self.assertNotIn("Hidden Video", titles)
        self.assertTrue(titles["Power Yoga Flow"]["locked"])
        self.assertFalse(titles["Gentle Morning Stretch"]["locked"])
        for v in res.data["data"]:
            self.assertNotIn("video_url", v)
        self.assertNotIn(b"SECRET_LINK_ONLY_FOR_UNLOCKED", res.content)
        self.assertEqual(titles["Gentle Morning Stretch"]["duration_text"], "12:30")
        self.assertEqual(titles["Gentle Morning Stretch"]["instructor"]["name"], "Anjali Rao")
        self.assertIsNone(titles["Deep Sleep Nidra"]["instructor"])

    def test_filters_and_search(self):
        self.as_free()
        self.assertEqual({v["title"] for v in self.client.get(f"{BASE}/videos/?category=Sleep").data["data"]}, {"Deep Sleep Nidra"})
        self.assertEqual({v["title"] for v in self.client.get(f"{BASE}/videos/?q=anjali").data["data"]},
                         {"Gentle Morning Stretch", "Yoga for Back Relief", "Power Yoga Flow"})  # finds by instructor name
        self.assertEqual({v["title"] for v in self.client.get(f"{BASE}/videos/?access=free").data["data"]},
                         {"Gentle Morning Stretch", "Yoga for Back Relief"})

    def test_free_count(self):
        self.as_free()
        meta = self.client.get(f"{BASE}/videos/").data["meta"]
        self.assertEqual((meta["total"], meta["free"]), (4, 2))

    def test_a_long_list_does_not_run_a_query_per_item(self):
        for i in range(30):
            Video.objects.create(title=f"V{i}", category=self.yoga, instructor=self.anjali, video_url="https://youtu.be/x")
        self.as_free()
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(f"{BASE}/videos/?limit=100")
        self.assertEqual(res.data["meta"]["total"], 34)
        self.assertLess(len(ctx), 10)


class VideoDetailTests(CatalogTestCase):
    def test_free_video_detail_has_link_and_up_next(self):
        self.as_free()
        res = self.client.get(f"{BASE}/videos/{self.v_free.pk}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["video_url"], "https://youtu.be/free_video")
        self.assertEqual(res.data["provider"], "youtube")
        self.assertEqual(res.data["description"], "A soft wake-up.")
        self.assertEqual(res.data["progress"], {"seconds_watched": 0, "completed": False})
        up = [v["title"] for v in res.data["up_next"]]
        self.assertNotIn("Gentle Morning Stretch", up)  # never suggests itself
        self.assertNotIn("Hidden Video", up)             # never suggests an unpublished one
        self.assertEqual(len(up), 3)
        self.assertEqual(up[0] in ("Yoga for Back Relief", "Power Yoga Flow"), True)  # same category first

    def test_pro_video_is_refused_for_a_free_member_and_leaks_no_link(self):
        self.as_free()
        res = self.client.get(f"{BASE}/videos/{self.v_pro.pk}/")
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.data["error"], "pro_required")
        self.assertNotIn(b"SECRET_LINK_ONLY_FOR_UNLOCKED", res.content)

    def test_pro_member_gets_the_pro_video_link(self):
        self.as_pro()
        res = self.client.get(f"{BASE}/videos/{self.v_pro.pk}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["video_url"], SECRET_LINK)

    def test_unpublished_video_is_404(self):
        self.as_pro()
        self.assertEqual(self.client.get(f"{BASE}/videos/{self.v_hidden.pk}/").status_code, 404)

    def test_detail_shows_my_saved_position(self):
        user = self.as_free()
        VideoProgress.objects.create(user=user, video=self.v_free, seconds_watched=300)
        self.assertEqual(self.client.get(f"{BASE}/videos/{self.v_free.pk}/").data["progress"]["seconds_watched"], 300)


class FeaturedTests(CatalogTestCase):
    def test_featured_video(self):
        self.as_free()
        data = self.client.get(f"{BASE}/videos/featured/").data["data"]
        self.assertEqual(data["title"], "Gentle Morning Stretch")  # the unpublished featured one is ignored
        self.assertNotIn("video_url", data)

    def test_no_featured_video(self):
        Video.objects.update(is_featured=False)
        self.as_free()
        self.assertIsNone(self.client.get(f"{BASE}/videos/featured/").data["data"])


class ProgressTests(CatalogTestCase):
    def post(self, video, **body):
        return self.client.post(f"{BASE}/videos/{video.pk}/progress/", body, format="json")

    def test_first_play_creates_progress_and_counts_a_view(self):
        user = self.as_free()
        res = self.post(self.v_free, seconds_watched=120)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data, {"seconds_watched": 120, "completed": False})
        self.v_free.refresh_from_db()
        self.assertEqual(self.v_free.view_count, 1)

    def test_later_saves_update_the_same_row_and_do_not_count_again(self):
        user = self.as_free()
        self.post(self.v_free, seconds_watched=120)
        res = self.post(self.v_free, seconds_watched=400)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(VideoProgress.objects.filter(user=user, video=self.v_free).count(), 1)
        self.assertEqual(VideoProgress.objects.get(user=user, video=self.v_free).seconds_watched, 400)
        self.v_free.refresh_from_db()
        self.assertEqual(self.v_free.view_count, 1)

    def test_watching_almost_to_the_end_marks_it_complete(self):
        self.as_free()
        self.assertTrue(self.post(self.v_free, seconds_watched=720).data["completed"])  # 720 of 750 seconds = 96%

    def test_position_past_the_end_is_trimmed(self):
        self.as_free()
        res = self.post(self.v_free, seconds_watched=99999)
        self.assertEqual(res.data["seconds_watched"], 750)
        self.assertTrue(res.data["completed"])

    def test_completed_stays_completed_when_rewatching(self):
        self.as_free()
        self.post(self.v_free, seconds_watched=750, completed=True)
        self.assertTrue(self.post(self.v_free, seconds_watched=10).data["completed"])

    def test_bad_values_are_refused(self):
        self.as_free()
        self.assertEqual(self.post(self.v_free, seconds_watched=-5).status_code, 400)
        self.assertEqual(self.post(self.v_free).status_code, 400)
        self.assertEqual(self.post(self.v_free, seconds_watched="abc").status_code, 400)

    def test_cannot_save_progress_on_a_locked_video(self):
        user = self.as_free()
        self.assertEqual(self.post(self.v_pro, seconds_watched=30).status_code, 403)
        self.assertFalse(VideoProgress.objects.filter(user=user).exists())

    def test_members_have_separate_progress(self):
        a = self.as_free()
        self.post(self.v_free, seconds_watched=100)
        self.sign_in(member("other@example.com"))
        self.post(self.v_free, seconds_watched=500)
        self.assertEqual(VideoProgress.objects.get(user=a, video=self.v_free).seconds_watched, 100)
        self.v_free.refresh_from_db()
        self.assertEqual(self.v_free.view_count, 2)  # two different members

    def test_unpublished_video_is_404(self):
        self.as_free()
        self.assertEqual(self.post(self.v_hidden, seconds_watched=5).status_code, 404)


class ContinueWatchingTests(CatalogTestCase):
    def test_lists_only_my_unfinished_videos_newest_first(self):
        me = self.as_free()
        other = member("other@example.com")
        VideoProgress.objects.create(user=me, video=self.v_free, seconds_watched=300)
        VideoProgress.objects.create(user=me, video=self.v_free2, seconds_watched=100, completed=True)   # finished: not shown
        VideoProgress.objects.create(user=me, video=self.v_pro, seconds_watched=0)                       # never started: not shown
        VideoProgress.objects.create(user=other, video=self.v_sleep, seconds_watched=50)                # someone else's: not shown
        res = self.client.get(f"{BASE}/videos/continue-watching/")
        rows = res.data["data"]
        self.assertEqual([r["title"] for r in rows], ["Gentle Morning Stretch"])
        self.assertEqual(rows[0]["seconds_watched"], 300)
        self.assertEqual(rows[0]["percent"], 40)  # 300 of 750 seconds

    def test_empty_when_nothing_started(self):
        self.as_free()
        self.assertEqual(self.client.get(f"{BASE}/videos/continue-watching/").data["data"], [])

    def test_a_started_pro_video_is_marked_locked_if_pro_has_ended(self):
        me = self.as_free()
        VideoProgress.objects.create(user=me, video=self.v_pro, seconds_watched=60)
        row = self.client.get(f"{BASE}/videos/continue-watching/").data["data"][0]
        self.assertTrue(row["locked"])
