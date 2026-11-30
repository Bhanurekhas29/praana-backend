import re
from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase

from plans.models import Plan

from . import verification
from .models import EmailCode, User

STRONG = "Lotus-Flow-2026"
BASE = "/api/v1"


class VerifyTests(APITestCase):
    def setUp(self):
        cache.clear()

    def register(self, email="new@example.com"):
        res = self.client.post(f"{BASE}/auth/register/", {"name": "New", "email": email, "password": STRONG}, format="json")
        self.assertEqual(res.status_code, 201)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + res.data["access"])
        return res

    def code_in_last_email(self):
        return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)

    def make_old(self, minutes=0, seconds=0):
        EmailCode.objects.update(created_at=timezone.now() - timedelta(minutes=minutes, seconds=seconds))

    def test_sign_up_sends_a_code_and_starts_unverified(self):
        res = self.register()
        self.assertFalse(res.data["user"]["email_verified"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["new@example.com"])
        self.assertRegex(mail.outbox[0].body, r"\b\d{6}\b")

    def test_code_is_stored_only_as_a_hash(self):
        self.register()
        self.assertNotIn(self.code_in_last_email(), EmailCode.objects.get().code_hash)

    def test_right_code_verifies(self):
        self.register()
        res = self.client.post(f"{BASE}/auth/verify-email/", {"code": self.code_in_last_email()}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["user"]["email_verified"])
        self.assertTrue(User.objects.get(email="new@example.com").email_verified)

    def test_wrong_code_is_refused(self):
        self.register()
        res = self.client.post(f"{BASE}/auth/verify-email/", {"code": "000000" if self.code_in_last_email() != "000000" else "111111"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertFalse(User.objects.get(email="new@example.com").email_verified)

    def test_five_wrong_tries_lock_the_code(self):
        self.register()
        right = self.code_in_last_email()
        wrong = "000000" if right != "000000" else "111111"
        for _ in range(5):
            self.client.post(f"{BASE}/auth/verify-email/", {"code": wrong}, format="json")
        res = self.client.post(f"{BASE}/auth/verify-email/", {"code": right}, format="json")
        self.assertEqual(res.status_code, 400)  # even the right code no longer works; ask for a new one

    def test_expired_code_is_refused(self):
        self.register()
        self.make_old(minutes=verification.CODE_MINUTES + 1)
        res = self.client.post(f"{BASE}/auth/verify-email/", {"code": self.code_in_last_email()}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_resend_needs_a_minute_gap(self):
        self.register()
        res = self.client.post(f"{BASE}/auth/email-code/")
        self.assertEqual(res.status_code, 429)
        self.assertEqual(len(mail.outbox), 1)

    def test_resend_works_and_old_code_stops_working(self):
        self.register()
        first = self.code_in_last_email()
        self.make_old(seconds=verification.RESEND_SECONDS + 1)
        self.assertEqual(self.client.post(f"{BASE}/auth/email-code/").status_code, 200)
        second = self.code_in_last_email()
        if first != second:
            self.assertEqual(self.client.post(f"{BASE}/auth/verify-email/", {"code": first}, format="json").status_code, 400)
        self.assertEqual(self.client.post(f"{BASE}/auth/verify-email/", {"code": second}, format="json").status_code, 200)

    def test_a_code_for_one_member_does_not_work_for_another(self):
        self.register("one@example.com")
        code = self.code_in_last_email()
        self.register("two@example.com")
        res = self.client.post(f"{BASE}/auth/verify-email/", {"code": code}, format="json")
        if code != self.code_in_last_email():
            self.assertEqual(res.status_code, 400)

    def test_verify_needs_login(self):
        self.client.credentials()
        self.assertEqual(self.client.post(f"{BASE}/auth/verify-email/", {"code": "123456"}, format="json").status_code, 401)
        self.assertEqual(self.client.post(f"{BASE}/auth/email-code/").status_code, 401)

    def test_email_failure_does_not_break_sign_up(self):
        from unittest import mock
        with mock.patch("accounts.verification._mail", side_effect=RuntimeError("brevo down")):
            res = self.client.post(f"{BASE}/auth/register/", {"name": "New", "email": "x@example.com", "password": STRONG}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(EmailCode.objects.count(), 0)  # a code nobody received is not kept

    def test_changing_email_needs_verifying_again(self):
        self.register()
        self.client.post(f"{BASE}/auth/verify-email/", {"code": self.code_in_last_email()}, format="json")
        res = self.client.patch(f"{BASE}/me/", {"email": "other@example.com"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.data["email_verified"])
        self.assertEqual(mail.outbox[-1].to, ["other@example.com"])

    def test_changing_only_the_name_keeps_the_email_verified(self):
        self.register()
        self.client.post(f"{BASE}/auth/verify-email/", {"code": self.code_in_last_email()}, format="json")
        res = self.client.patch(f"{BASE}/me/", {"name": "New Name"}, format="json")
        self.assertTrue(res.data["email_verified"])

    def test_unverified_member_cannot_start_a_trial(self):
        Plan.objects.create(code="monthly", name="Monthly", price=299, duration_days=30, trial_days=7, is_active=True, sort_order=1)
        self.register()
        res = self.client.post(f"{BASE}/subscriptions/", {"plan": "monthly"}, format="json")
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.data["error"] if "error" in res.data else res.data.get("detail"), "email_not_verified")
