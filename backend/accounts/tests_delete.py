from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase

from plans.models import Plan, Subscription

from .models import User, UserSettings

STRONG = "Lotus-Flow-2026"
BASE = "/api/v1"


class DeleteAccountTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email="gone@example.com", password=STRONG, name="Gone", phone="9876543210", email_verified=True)
        UserSettings.objects.create(user=self.user)
        res = self.client.post(f"{BASE}/auth/login/", {"email": "gone@example.com", "password": STRONG}, format="json")
        self.refresh = res.data["refresh"]
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + res.data["access"])

    def delete(self, password=STRONG):
        return self.client.post(f"{BASE}/me/delete/", {"password": password}, format="json")

    def give_plan(self):
        plan = Plan.objects.create(code="monthly", name="Monthly", price=299, duration_days=30, trial_days=7, is_active=True, sort_order=1)
        now = timezone.now()
        return Subscription.objects.create(user=self.user, plan=plan, source=Subscription.Source.PAYMENT, started_at=now,
                                           current_period_end=now + timedelta(days=30))

    def test_needs_login(self):
        self.client.credentials()
        self.assertEqual(self.delete().status_code, 401)

    def test_wrong_password_deletes_nothing(self):
        res = self.delete("not-my-password")
        self.assertEqual(res.status_code, 400)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_member_with_no_plan_is_removed_completely(self):
        self.assertEqual(self.delete().status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())

    def test_member_with_a_plan_is_wiped_but_the_payment_record_stays(self):
        sub = self.give_plan()
        self.assertEqual(self.delete().status_code, 204)
        user = User.objects.get(pk=self.user.pk)
        self.assertNotIn("gone", user.email)
        self.assertEqual(user.name, "Deleted member")
        self.assertEqual(user.phone, "")
        self.assertFalse(user.is_active)
        self.assertFalse(user.has_usable_password())
        self.assertFalse(UserSettings.objects.filter(user=user).exists())
        self.assertTrue(Subscription.objects.filter(pk=sub.pk).exists())

    def test_cannot_sign_in_or_refresh_after_deleting(self):
        self.delete()
        self.client.credentials()
        self.assertEqual(self.client.post(f"{BASE}/auth/login/", {"email": "gone@example.com", "password": STRONG}, format="json").status_code, 401)
        self.assertEqual(self.client.post(f"{BASE}/auth/refresh/", {"refresh": self.refresh}, format="json").status_code, 401)

    def test_the_same_email_can_sign_up_again(self):
        self.give_plan()
        self.delete()
        self.client.credentials()
        res = self.client.post(f"{BASE}/auth/register/", {"name": "Back Again", "email": "gone@example.com", "password": STRONG}, format="json")
        self.assertEqual(res.status_code, 201)

    def test_admin_accounts_cannot_be_deleted_here(self):
        self.user.is_staff = True
        self.user.save()
        self.assertEqual(self.delete().status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
