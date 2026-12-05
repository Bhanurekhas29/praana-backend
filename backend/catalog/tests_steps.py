from .models import AsanaStep
from .tests import BASE, CatalogTestCase


class StepHoldTimeTests(CatalogTestCase):
    def steps(self, asana):
        self.as_free() if asana.access == "free" else self.as_pro()
        return self.client.get(f"{BASE}/asanas/{asana.pk}/").data["steps"]

    def test_with_no_hold_time_the_poses_minutes_are_shared_across_its_steps(self):
        # Mountain is 2 min with 2 steps -> 60 seconds each
        self.assertEqual([s["hold_seconds"] for s in self.steps(self.mountain)], [60, 60])

    def test_a_hold_time_set_by_the_admin_wins_for_that_step_only(self):
        AsanaStep.objects.filter(asana=self.mountain, step_no=1).update(hold_seconds=20)
        self.assertEqual([s["hold_seconds"] for s in self.steps(self.mountain)], [20, 60])

    def test_a_step_is_never_shorter_than_ten_seconds(self):
        self.mountain.duration_min = 1
        self.mountain.save()
        for n in range(3, 9):
            AsanaStep.objects.create(asana=self.mountain, step_no=n, title=f"Step {n}", instruction="x")
        self.assertTrue(all(s["hold_seconds"] >= 10 for s in self.steps(self.mountain)))  # 60 s over 8 steps would be 8 s

    def test_the_value_is_always_a_number_the_app_can_count_down_from(self):
        for asana in (self.mountain, self.warrior):
            for step in self.steps(asana):
                self.assertIsInstance(step["hold_seconds"], int)


from django.test import override_settings  # noqa: E402

from accounts.models import User  # noqa: E402

PLAIN_STATIC = {"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}}


@override_settings(STORAGES=PLAIN_STATIC)
class AsanaPhotoAdminTests(CatalogTestCase):
    def test_the_asana_list_shows_which_poses_still_need_photos(self):
        boss = User.objects.create_superuser("boss@example.com", "Lotus-Flow-2026", name="Boss")
        self.client.force_login(boss)
        page = self.client.get("/admin/catalog/asana/")
        self.assertContains(page, "Cover no, steps 0/2")  # Mountain: no photos yet, 2 steps in the test data
        AsanaStep.objects.filter(asana=self.mountain).update(image="asana-steps/x.jpg")
        self.mountain.cover_image = "asanas/m.jpg"
        self.mountain.save()
        self.assertContains(self.client.get("/admin/catalog/asana/"), "Cover yes, steps 2/2")
