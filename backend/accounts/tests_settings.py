from django.core.cache import cache
from rest_framework.test import APITestCase

from .models import User, UserSettings

BASE = "/api/v1"


class SettingsTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("a@example.com", "Lotus-Flow-2026", name="A")
        res = self.client.post(f"{BASE}/auth/login/", {"email": "a@example.com", "password": "Lotus-Flow-2026"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_needs_login(self):
        self.client.credentials()
        self.assertEqual(self.client.get(f"{BASE}/me/settings/").status_code, 401)

    def test_defaults_are_created_on_first_read(self):
        res = self.client.get(f"{BASE}/me/settings/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data, {"class_reminders": True, "daily_reminder": False, "daily_reminder_time": "07:00"})
        self.assertTrue(UserSettings.objects.filter(user=self.user).exists())

    def test_switch_reminders_and_pick_a_time(self):
        res = self.client.put(f"{BASE}/me/settings/", {"daily_reminder": True, "daily_reminder_time": "06:45"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data, {"class_reminders": True, "daily_reminder": True, "daily_reminder_time": "06:45"})
        self.assertEqual(self.client.get(f"{BASE}/me/settings/").data["daily_reminder_time"], "06:45")

    def test_patch_changes_only_what_is_sent(self):
        self.client.patch(f"{BASE}/me/settings/", {"class_reminders": False}, format="json")
        data = self.client.get(f"{BASE}/me/settings/").data
        self.assertFalse(data["class_reminders"])
        self.assertEqual(data["daily_reminder_time"], "07:00")

    def test_bad_time_is_refused(self):
        for bad in ("25:00", "7am", "", "12:75"):
            self.assertEqual(self.client.put(f"{BASE}/me/settings/", {"daily_reminder_time": bad}, format="json").status_code, 400, bad)

    def test_members_have_their_own_settings(self):
        self.client.put(f"{BASE}/me/settings/", {"class_reminders": False}, format="json")
        other = User.objects.create_user("b@example.com", "Lotus-Flow-2026", name="B")
        res = self.client.post(f"{BASE}/auth/login/", {"email": "b@example.com", "password": "Lotus-Flow-2026"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        self.assertTrue(self.client.get(f"{BASE}/me/settings/").data["class_reminders"])
