from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase

from plans.models import Plan, Subscription

from .models import User, UserSettings

STRONG = "Lotus-Flow-2026"
BASE = "/api/v1"


def make_user(email="asha@example.com", password=STRONG, **extra):
    extra.setdefault("email_verified", True)
    return User.objects.create_user(email=email, password=password, name=extra.pop("name", "Asha"), **extra)


class AuthTestCase(APITestCase):
    def setUp(self):
        cache.clear()  # reset the login rate limit between tests

    def login(self, email="asha@example.com", password=STRONG):
        return self.client.post(f"{BASE}/auth/login/", {"email": email, "password": password}, format="json")

    def sign_in(self, user=None):
        user = user or make_user()
        res = self.login(user.email)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return user, res.data


class RegisterTests(AuthTestCase):
    def test_register_creates_member_and_signs_in(self):
        res = self.client.post(f"{BASE}/auth/register/", {"name": "Priya", "email": "Priya@Example.com", "password": STRONG}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)
        self.assertEqual(res.data["user"]["email"], "priya@example.com")  # stored in lower case
        self.assertEqual(res.data["user"]["plan"], "free")
        self.assertTrue(UserSettings.objects.filter(user__email="priya@example.com").exists())

    def test_duplicate_email_is_refused_even_with_different_capitals(self):
        make_user("priya@example.com")
        res = self.client.post(f"{BASE}/auth/register/", {"name": "P", "email": "PRIYA@example.com", "password": STRONG}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.data)

    def test_weak_password_is_refused(self):
        for bad in ["short1", "12345678", "password"]:
            res = self.client.post(f"{BASE}/auth/register/", {"name": "P", "email": "p@example.com", "password": bad}, format="json")
            self.assertEqual(res.status_code, 400, bad)
            self.assertIn("password", res.data)

    def test_missing_fields_are_refused(self):
        res = self.client.post(f"{BASE}/auth/register/", {"email": "p@example.com"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("name", res.data)
        self.assertIn("password", res.data)


class LoginTests(AuthTestCase):
    def test_login_returns_tokens_and_profile(self):
        make_user()
        res = self.login()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["user"]["name"], "Asha")
        self.assertEqual(res.data["user"]["plan"], "free")

    def test_login_is_not_case_sensitive_for_email(self):
        make_user()
        self.assertEqual(self.login("ASHA@Example.com").status_code, 200)

    def test_wrong_password_is_refused(self):
        make_user()
        self.assertEqual(self.login(password="wrong-password").status_code, 401)

    def test_blocked_member_cannot_sign_in(self):
        make_user(is_active=False)
        self.assertEqual(self.login().status_code, 401)

    def test_unknown_email_is_refused(self):
        self.assertEqual(self.login("nobody@example.com").status_code, 401)


class MeTests(AuthTestCase):
    def test_profile_needs_login(self):
        self.assertEqual(self.client.get(f"{BASE}/me/").status_code, 401)

    def test_free_member_profile(self):
        self.sign_in()
        res = self.client.get(f"{BASE}/me/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["plan"], "free")
        self.assertIsNone(res.data["pro_until"])

    def test_pro_member_profile_shows_plan_and_dates(self):
        user = make_user()
        plan = Plan.objects.create(code="yearly", name="Yearly", price=1999, duration_days=365)
        now = timezone.now()
        Subscription.objects.create(user=user, plan=plan, source="trial", started_at=now,
                                    trial_ends_at=now + timedelta(days=7), current_period_end=now + timedelta(days=372))
        self.sign_in(user)
        res = self.client.get(f"{BASE}/me/")
        self.assertEqual(res.data["plan"], "pro")
        self.assertEqual(res.data["subscription_status"], "trialing")
        self.assertIsNotNone(res.data["pro_until"])
        self.assertIsNotNone(res.data["trial_ends_at"])

    def test_expired_subscription_means_free(self):
        user = make_user()
        plan = Plan.objects.create(code="monthly", name="Monthly", price=299, duration_days=30)
        past = timezone.now() - timedelta(days=2)
        Subscription.objects.create(user=user, plan=plan, started_at=past - timedelta(days=30), current_period_end=past)
        self.sign_in(user)
        self.assertEqual(self.client.get(f"{BASE}/me/").data["plan"], "free")

    def test_edit_name_email_phone(self):
        self.sign_in()
        res = self.client.put(f"{BASE}/me/", {"name": "Asha Rao", "email": "asha.rao@example.com", "phone": "9876543210"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["name"], "Asha Rao")
        self.assertEqual(res.data["email"], "asha.rao@example.com")
        user = User.objects.get(pk=res.data["id"])
        self.assertEqual(user.phone, "9876543210")

    def test_patch_changes_only_what_is_sent(self):
        self.sign_in()
        res = self.client.patch(f"{BASE}/me/", {"name": "New Name"}, format="json")
        self.assertEqual(res.data["name"], "New Name")
        self.assertEqual(res.data["email"], "asha@example.com")

    def test_cannot_take_another_members_email(self):
        make_user("taken@example.com", name="Other")
        self.sign_in()
        res = self.client.put(f"{BASE}/me/", {"email": "TAKEN@example.com"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.data)

    def test_cannot_make_yourself_staff_or_pro_through_the_profile(self):
        user, _ = self.sign_in()
        self.client.put(f"{BASE}/me/", {"name": "X", "is_staff": True, "is_superuser": True, "plan": "pro"}, format="json")
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_pro)

    def test_cannot_use_a_blocked_members_old_token(self):
        user, _ = self.sign_in()
        user.is_active = False
        user.save()
        self.assertEqual(self.client.get(f"{BASE}/me/").status_code, 401)


class TokenTests(AuthTestCase):
    def test_refresh_gives_new_tokens(self):
        _, tokens = self.sign_in()
        res = self.client.post(f"{BASE}/auth/refresh/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)

    def test_old_refresh_token_stops_working_after_it_is_used(self):
        _, tokens = self.sign_in()
        self.client.post(f"{BASE}/auth/refresh/", {"refresh": tokens["refresh"]}, format="json")
        res = self.client.post(f"{BASE}/auth/refresh/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(res.status_code, 401)

    def test_logout_cancels_the_refresh_token(self):
        _, tokens = self.sign_in()
        res = self.client.post(f"{BASE}/auth/logout/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(res.status_code, 200)
        again = self.client.post(f"{BASE}/auth/refresh/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(again.status_code, 401)

    def test_logout_needs_the_refresh_token(self):
        self.sign_in()
        self.assertEqual(self.client.post(f"{BASE}/auth/logout/", {}, format="json").status_code, 400)

    def test_logout_with_a_bad_token(self):
        self.sign_in()
        self.assertEqual(self.client.post(f"{BASE}/auth/logout/", {"refresh": "not-a-token"}, format="json").status_code, 400)

    def test_logout_needs_login(self):
        self.assertEqual(self.client.post(f"{BASE}/auth/logout/", {"refresh": "x"}, format="json").status_code, 401)


class PasswordResetTests(AuthTestCase):
    def request_reset(self, email):
        return self.client.post(f"{BASE}/auth/forgot-password/", {"email": email}, format="json")

    def uid_and_token(self):
        body = mail.outbox[-1].body
        link = [part for part in body.split() if "/reset-password/?" in part][0]
        query = link.split("?", 1)[1]
        pairs = dict(p.split("=", 1) for p in query.split("&"))
        return pairs["uid"], pairs["token"]

    def test_email_is_sent_for_a_real_member(self):
        make_user()
        res = self.request_reset("asha@example.com")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["asha@example.com"])
        self.assertIn("/reset-password/?uid=", mail.outbox[0].body)
        self.assertTrue(mail.outbox[0].alternatives)  # has the HTML version too

    def test_unknown_email_gets_the_same_answer_and_no_email(self):
        known = None
        make_user()
        known = self.request_reset("asha@example.com").data
        mail.outbox.clear()
        unknown = self.request_reset("nobody@example.com")
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(unknown.data, known)  # nobody can tell which emails have accounts
        self.assertEqual(len(mail.outbox), 0)

    def test_blocked_member_gets_no_email(self):
        make_user(is_active=False)
        self.assertEqual(self.request_reset("asha@example.com").status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_reset_changes_the_password(self):
        make_user()
        self.request_reset("asha@example.com")
        uid, token = self.uid_and_token()
        res = self.client.post(f"{BASE}/auth/reset-password/", {"uid": uid, "token": token, "password": "Brand-New-Pass-77"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.login(password=STRONG).status_code, 401)
        self.assertEqual(self.login(password="Brand-New-Pass-77").status_code, 200)

    def test_a_reset_link_works_only_once(self):
        make_user()
        self.request_reset("asha@example.com")
        uid, token = self.uid_and_token()
        self.client.post(f"{BASE}/auth/reset-password/", {"uid": uid, "token": token, "password": "Brand-New-Pass-77"}, format="json")
        again = self.client.post(f"{BASE}/auth/reset-password/", {"uid": uid, "token": token, "password": "Another-Pass-88"}, format="json")
        self.assertEqual(again.status_code, 400)

    def test_bad_token_is_refused(self):
        user = make_user()
        self.request_reset("asha@example.com")
        uid, _ = self.uid_and_token()
        res = self.client.post(f"{BASE}/auth/reset-password/", {"uid": uid, "token": "bad-token", "password": "Brand-New-Pass-77"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("token", res.data)

    def test_garbage_uid_is_refused(self):
        res = self.client.post(f"{BASE}/auth/reset-password/", {"uid": "zzzz", "token": "x", "password": "Brand-New-Pass-77"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_weak_new_password_is_refused_and_link_still_works(self):
        make_user()
        self.request_reset("asha@example.com")
        uid, token = self.uid_and_token()
        weak = self.client.post(f"{BASE}/auth/reset-password/", {"uid": uid, "token": token, "password": "123"}, format="json")
        self.assertEqual(weak.status_code, 400)
        self.assertIn("password", weak.data)
        good = self.client.post(f"{BASE}/auth/reset-password/", {"uid": uid, "token": token, "password": "Brand-New-Pass-77"}, format="json")
        self.assertEqual(good.status_code, 200)

    def test_reset_page_opens(self):
        res = self.client.get("/reset-password/?uid=abc&token=xyz")
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "praana://reset-password?uid=abc&amp;token=xyz")  # & is written as &amp; in HTML
        self.assertContains(res, "Change password")

    def test_reset_page_with_missing_parts(self):
        res = self.client.get("/reset-password/")
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "incomplete")
