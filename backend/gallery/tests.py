from datetime import timedelta

from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from plans.models import Plan, Subscription

from .models import Album, Photo

BASE = "/api/v1"


def member(email="free@example.com", pro=False):
    user = User.objects.create_user(email=email, password="Lotus-Flow-2026", name="Member")
    if pro:
        plan, _ = Plan.objects.get_or_create(code="yearly", defaults=dict(name="Yearly", price=1999, duration_days=365))
        now = timezone.now()
        Subscription.objects.create(user=user, plan=plan, started_at=now, current_period_end=now + timedelta(days=100))
    return user


class GalleryTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.events = Album.objects.create(name="Events", sort_order=1)
        cls.studio = Album.objects.create(name="Studio", sort_order=2)
        cls.empty = Album.objects.create(name="Retreats", sort_order=3)
        cls.p1 = Photo.objects.create(album=cls.events, caption="Sunrise yoga", image="gallery/sunrise.jpg")
        cls.p2 = Photo.objects.create(album=cls.events, caption="Meditation circle", image="gallery/circle.jpg")
        cls.p3 = Photo.objects.create(album=cls.studio, caption="The studio", image="")  # seed data has no file yet

    def setUp(self):
        cache.clear()

    def sign_in(self, user):
        res = self.client.post(f"{BASE}/auth/login/", {"email": user.email, "password": "Lotus-Flow-2026"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_needs_login(self):
        self.assertEqual(self.client.get(f"{BASE}/albums/").status_code, 401)
        self.assertEqual(self.client.get(f"{BASE}/photos/").status_code, 401)

    def test_albums_with_counts_in_order(self):
        self.sign_in(member())
        rows = self.client.get(f"{BASE}/albums/").data["data"]
        self.assertEqual([(r["name"], r["count"]) for r in rows], [("Events", 2), ("Studio", 1), ("Retreats", 0)])

    def test_all_photos(self):
        self.sign_in(member())
        res = self.client.get(f"{BASE}/photos/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["meta"]["total"], 3)
        item = next(p for p in res.data["data"] if p["caption"] == "Sunrise yoga")
        self.assertEqual(item["album"], "Events")
        self.assertEqual(item["album_id"], self.events.pk)
        self.assertTrue(item["image"].endswith("/media/gallery/sunrise.jpg"), item["image"])
        self.assertIn("created_at", item)

    def test_photo_without_a_file_has_no_image_instead_of_an_error(self):
        self.sign_in(member())
        item = next(p for p in self.client.get(f"{BASE}/photos/").data["data"] if p["caption"] == "The studio")
        self.assertIsNone(item["image"])

    def test_filter_by_album_name_or_id(self):
        self.sign_in(member())
        by_name = self.client.get(f"{BASE}/photos/?album=events").data
        self.assertEqual({p["caption"] for p in by_name["data"]}, {"Sunrise yoga", "Meditation circle"})
        by_id = self.client.get(f"{BASE}/photos/?album={self.studio.pk}").data
        self.assertEqual([p["caption"] for p in by_id["data"]], ["The studio"])

    def test_unknown_or_empty_album_gives_an_empty_list(self):
        self.sign_in(member())
        self.assertEqual(self.client.get(f"{BASE}/photos/?album=Nope").data["data"], [])
        self.assertEqual(self.client.get(f"{BASE}/photos/?album={self.empty.pk}").data["meta"]["total"], 0)

    def test_paging(self):
        self.sign_in(member())
        res = self.client.get(f"{BASE}/photos/?limit=2&offset=2")
        self.assertEqual(len(res.data["data"]), 1)
        self.assertEqual(res.data["meta"]["total"], 3)

    def test_free_and_pro_members_see_the_same_gallery(self):
        self.sign_in(member("a@example.com"))
        free_view = self.client.get(f"{BASE}/photos/").data["data"]
        self.sign_in(member("b@example.com", pro=True))
        pro_view = self.client.get(f"{BASE}/photos/").data["data"]
        self.assertEqual([p["id"] for p in free_view], [p["id"] for p in pro_view])

    def test_a_big_gallery_does_not_run_a_query_per_photo(self):
        for i in range(40):
            Photo.objects.create(album=self.events, caption=f"P{i}", image="gallery/x.jpg")
        self.sign_in(member())
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(f"{BASE}/photos/?limit=100")
        self.assertEqual(res.data["meta"]["total"], 43)
        self.assertLess(len(ctx), 8)
