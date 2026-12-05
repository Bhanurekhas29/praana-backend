from datetime import timedelta

from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import Asana, AsanaCategory

from .models import Payment, Plan, Subscription

BASE = "/api/v1"
SOON = timedelta(seconds=30)  # allowed wobble when comparing "now + N days"


def member(email="free@example.com"):
    return User.objects.create_user(email=email, password="Lotus-Flow-2026", name="Member", email_verified=True)


# These tests are about the demo flow: never pick up the real Cashfree keys from backend/.env.
@override_settings(CASHFREE_APP_ID="", CASHFREE_SECRET_KEY="")
class PlanTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.monthly = Plan.objects.create(code="monthly", name="Monthly", price=299, duration_days=30, trial_days=7, sort_order=1)
        cls.quarterly = Plan.objects.create(code="quarterly", name="Quarterly", price=699, duration_days=90, trial_days=7, sort_order=2)
        cls.yearly = Plan.objects.create(code="yearly", name="Yearly", price=1999, duration_days=365, trial_days=7, sort_order=3, is_best_value=True)
        cls.retired = Plan.objects.create(code="old", name="Retired", price=99, duration_days=30, trial_days=0, sort_order=4, is_active=False)

    def setUp(self):
        cache.clear()

    def sign_in(self, user=None):
        user = user or member()
        res = self.client.post(f"{BASE}/auth/login/", {"email": user.email, "password": "Lotus-Flow-2026"}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return user

    def subscribe(self, plan="yearly"):
        return self.client.post(f"{BASE}/subscriptions/", {"plan": plan}, format="json")


class PlanListTests(PlanTestCase):
    def test_needs_login(self):
        for path in ("/plans/", "/subscriptions/", "/subscriptions/current/"):
            self.assertEqual(self.client.get(BASE + path).status_code, 401, path)
        self.assertEqual(self.client.post(f"{BASE}/subscriptions/", {"plan": "yearly"}, format="json").status_code, 401)
        self.assertEqual(self.client.post(f"{BASE}/subscriptions/cancel/").status_code, 401)

    def test_plan_cards_match_the_design(self):
        self.sign_in()
        res = self.client.get(f"{BASE}/plans/")
        self.assertEqual(res.status_code, 200)
        rows = {p["code"]: p for p in res.data["data"]}
        self.assertEqual(list(rows), ["monthly", "quarterly", "yearly"])      # in order, retired plan hidden
        self.assertEqual((rows["monthly"]["price"], rows["monthly"]["months"], rows["monthly"]["savings_percent"]), (299, 1, 0))
        self.assertEqual((rows["quarterly"]["price"], rows["quarterly"]["months"], rows["quarterly"]["savings_percent"]), (699, 3, 22))
        self.assertEqual((rows["yearly"]["price"], rows["yearly"]["months"], rows["yearly"]["savings_percent"]), (1999, 12, 44))
        self.assertEqual(round(rows["quarterly"]["price_per_month"]), 233)    # "₹233 per month"
        self.assertEqual(round(rows["yearly"]["price_per_month"]), 167)       # "₹167 per month"
        self.assertTrue(rows["yearly"]["is_best_value"])
        self.assertFalse(rows["monthly"]["is_best_value"])
        self.assertEqual(rows["yearly"]["trial_days"], 7)
        self.assertEqual(rows["yearly"]["currency"], "INR")

    def test_prices_are_numbers_not_text(self):
        self.sign_in()
        price = self.client.get(f"{BASE}/plans/").json()["data"][0]["price"]   # what the app really receives
        self.assertIsInstance(price, (int, float))

    def test_savings_are_measured_against_the_shortest_plan_even_without_a_monthly_one(self):
        Plan.objects.filter(code="monthly").delete()
        self.sign_in()
        rows = {p["code"]: p for p in self.client.get(f"{BASE}/plans/").data["data"]}
        self.assertEqual(rows["quarterly"]["savings_percent"], 0)             # now the most expensive per month
        self.assertGreater(rows["yearly"]["savings_percent"], 0)

    def test_trial_is_offered_only_to_members_who_never_had_a_plan(self):
        user = self.sign_in()
        self.assertTrue(self.client.get(f"{BASE}/plans/").data["meta"]["trial_available"])
        past = timezone.now() - timedelta(days=60)
        Subscription.objects.create(user=user, plan=self.monthly, started_at=past - timedelta(days=30), current_period_end=past)
        self.assertFalse(self.client.get(f"{BASE}/plans/").data["meta"]["trial_available"])


@override_settings(DEMO_PAYMENTS=True)
class SubscribeTests(PlanTestCase):
    def test_first_subscription_starts_a_free_trial(self):
        user = self.sign_in()
        res = self.subscribe("yearly")
        self.assertEqual(res.status_code, 201)
        sub = res.data["subscription"]
        self.assertEqual(sub["status"], "trialing")
        self.assertEqual(sub["source"], "trial")
        self.assertEqual(sub["plan"]["code"], "yearly")
        self.assertTrue(sub["auto_renews"])
        self.assertEqual(res.data["user"]["plan"], "pro")
        row = Subscription.objects.get(user=user)
        now = timezone.now()
        self.assertAlmostEqual(row.trial_ends_at, now + timedelta(days=7), delta=SOON)
        self.assertAlmostEqual(row.current_period_end, now + timedelta(days=7 + 365), delta=SOON)
        self.assertFalse(Payment.objects.exists())                              # nothing is charged today

    def test_member_becomes_pro_everywhere(self):
        self.sign_in()
        self.assertEqual(self.client.get(f"{BASE}/me/").data["plan"], "free")
        self.subscribe("monthly")
        me = self.client.get(f"{BASE}/me/").data
        self.assertEqual(me["plan"], "pro")
        self.assertEqual(me["subscription_status"], "trialing")
        self.assertIsNotNone(me["trial_ends_at"])

    def test_subscribing_unlocks_pro_content(self):
        cat = AsanaCategory.objects.create(name="Standing")
        pro_pose = Asana.objects.create(name="Warrior II", category=cat, access="pro")
        self.sign_in()
        self.assertEqual(self.client.get(f"{BASE}/asanas/{pro_pose.pk}/").status_code, 403)
        self.subscribe("quarterly")
        self.assertEqual(self.client.get(f"{BASE}/asanas/{pro_pose.pk}/").status_code, 200)

    def test_plan_can_be_chosen_by_code_or_by_id(self):
        self.sign_in()
        self.assertEqual(self.subscribe(str(self.quarterly.pk)).data["subscription"]["plan"]["code"], "quarterly")

    def test_unknown_missing_or_retired_plan_is_refused(self):
        user = self.sign_in()
        for bad in ("gold", "999999", "12345678901234567890", "old", ""):
            self.assertEqual(self.subscribe(bad).status_code, 400, bad)
        self.assertEqual(self.client.post(f"{BASE}/subscriptions/", {}, format="json").status_code, 400)
        self.assertFalse(Subscription.objects.filter(user=user).exists())

    def test_second_time_there_is_no_trial_and_a_payment_is_recorded(self):
        user = self.sign_in()
        past = timezone.now() - timedelta(days=60)
        Subscription.objects.create(user=user, plan=self.monthly, started_at=past - timedelta(days=30), current_period_end=past)
        res = self.subscribe("yearly")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["subscription"]["status"], "active")
        self.assertEqual(res.data["subscription"]["source"], "payment")
        self.assertIsNone(res.data["subscription"]["trial_ends_at"])
        sub = Subscription.objects.filter(user=user).first()
        self.assertAlmostEqual(sub.current_period_end, timezone.now() + timedelta(days=365), delta=SOON)
        pay = Payment.objects.get(subscription=sub)
        self.assertEqual((float(pay.amount), pay.currency, pay.status, pay.provider), (1999.0, "INR", "paid", "demo"))

    def test_plan_without_a_trial_is_charged_straight_away(self):
        Plan.objects.filter(code="monthly").update(trial_days=0)
        self.sign_in()
        res = self.subscribe("monthly")
        self.assertEqual(res.data["subscription"]["status"], "active")
        self.assertEqual(Payment.objects.count(), 1)

    def test_cannot_start_a_second_plan_while_one_is_running(self):
        user = self.sign_in()
        self.subscribe("monthly")
        res = self.subscribe("yearly")
        self.assertEqual(res.status_code, 409)
        self.assertEqual(res.data["error"], "already_subscribed")
        self.assertIn("current_period_end", res.data)
        self.assertEqual(Subscription.objects.filter(user=user).count(), 1)     # a double tap cannot create two plans

    def test_a_member_whose_plan_was_given_by_the_admin_is_also_already_subscribed(self):
        user = self.sign_in()
        Subscription.objects.create(user=user, plan=self.monthly, source="admin", current_period_end=timezone.now() + timedelta(days=10))
        self.assertEqual(self.subscribe("yearly").status_code, 409)

    def test_can_subscribe_again_after_the_old_plan_has_ended(self):
        user = self.sign_in()
        self.subscribe("monthly")
        Subscription.objects.filter(user=user).update(current_period_end=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.subscribe("monthly").status_code, 201)

    def test_members_are_separate(self):
        self.sign_in(member("a@example.com"))
        self.subscribe("yearly")
        self.sign_in(member("b@example.com"))
        self.assertEqual(self.client.get(f"{BASE}/me/").data["plan"], "free")
        self.assertEqual(self.client.get(f"{BASE}/subscriptions/").data["data"], [])


class PaymentSafetyTests(PlanTestCase):
    @override_settings(DEMO_PAYMENTS=False)
    def test_with_demo_payments_off_nobody_gets_a_free_plan(self):
        user = self.sign_in()
        res = self.subscribe("yearly")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.data["error"], "payments_unavailable")
        self.assertFalse(Subscription.objects.filter(user=user).exists())
        self.assertEqual(self.client.get(f"{BASE}/me/").data["plan"], "free")

    def demo_payments_with(self, **env):
        """Load the settings file fresh, the way a real server does, and read DEMO_PAYMENTS."""
        import os
        import subprocess
        import sys
        from pathlib import Path
        clean = {k: v for k, v in os.environ.items() if k not in ("DEBUG", "DEMO_PAYMENTS")}
        clean.update(env)
        code = "from config import settings; print(settings.DEMO_PAYMENTS)"
        out = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parent.parent, env=clean,
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout.strip() == "True"

    def test_demo_payments_are_on_for_local_work_and_off_on_a_real_server(self):
        self.assertTrue(self.demo_payments_with(DEBUG="1"))                      # laptop
        self.assertFalse(self.demo_payments_with(DEBUG="0"))                     # Render: nobody gets a free plan
        self.assertTrue(self.demo_payments_with(DEBUG="0", DEMO_PAYMENTS="1"))   # only when switched on on purpose
        self.assertFalse(self.demo_payments_with(DEBUG="1", DEMO_PAYMENTS="0"))

    @override_settings(DEMO_PAYMENTS=False)
    def test_reading_plans_still_works_with_payments_off(self):
        self.sign_in()
        self.assertEqual(self.client.get(f"{BASE}/plans/").status_code, 200)


@override_settings(DEMO_PAYMENTS=True)
class CurrentAndCancelTests(PlanTestCase):
    def test_no_current_plan_for_a_free_member(self):
        self.sign_in()
        self.assertIsNone(self.client.get(f"{BASE}/subscriptions/current/").data["data"])

    def test_current_plan_after_subscribing(self):
        self.sign_in()
        self.subscribe("yearly")
        data = self.client.get(f"{BASE}/subscriptions/current/").data["data"]
        self.assertEqual(data["plan"]["name"], "Yearly")
        self.assertEqual(data["status"], "trialing")

    def test_ended_plans_are_not_current(self):
        user = self.sign_in()
        past = timezone.now() - timedelta(days=1)
        Subscription.objects.create(user=user, plan=self.monthly, started_at=past - timedelta(days=30), current_period_end=past)
        self.assertIsNone(self.client.get(f"{BASE}/subscriptions/current/").data["data"])

    def test_history_lists_all_plans_newest_first(self):
        user = self.sign_in()
        past = timezone.now() - timedelta(days=100)
        Subscription.objects.create(user=user, plan=self.monthly, started_at=past - timedelta(days=30), current_period_end=past)
        self.subscribe("yearly")
        rows = self.client.get(f"{BASE}/subscriptions/").data["data"]
        self.assertEqual([r["plan"]["code"] for r in rows], ["yearly", "monthly"])
        self.assertEqual(rows[1]["status"], "expired")

    def test_cancel_stops_renewal_but_keeps_pro_until_the_end(self):
        self.sign_in()
        self.subscribe("yearly")
        res = self.client.post(f"{BASE}/subscriptions/cancel/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["subscription"]["status"], "cancelled")
        self.assertFalse(res.data["subscription"]["auto_renews"])
        self.assertIsNotNone(res.data["subscription"]["cancelled_at"])
        self.assertEqual(res.data["user"]["plan"], "pro")                       # still Pro
        me = self.client.get(f"{BASE}/me/").data
        self.assertEqual((me["plan"], me["subscription_status"]), ("pro", "cancelled"))

    def test_cancelling_twice_is_fine_and_keeps_the_first_time(self):
        self.sign_in()
        self.subscribe("monthly")
        first = self.client.post(f"{BASE}/subscriptions/cancel/").data["subscription"]["cancelled_at"]
        second = self.client.post(f"{BASE}/subscriptions/cancel/")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.data["subscription"]["cancelled_at"], first)

    def test_cancel_with_no_plan(self):
        self.sign_in()
        res = self.client.post(f"{BASE}/subscriptions/cancel/")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.data["error"], "no_active_subscription")

    def test_cancel_after_the_plan_ended(self):
        user = self.sign_in()
        past = timezone.now() - timedelta(days=1)
        Subscription.objects.create(user=user, plan=self.monthly, started_at=past - timedelta(days=30), current_period_end=past)
        self.assertEqual(self.client.post(f"{BASE}/subscriptions/cancel/").status_code, 404)

    def test_cancel_only_touches_my_own_plan(self):
        other = member("other@example.com")
        Subscription.objects.create(user=other, plan=self.monthly, current_period_end=timezone.now() + timedelta(days=20))
        self.sign_in()
        self.assertEqual(self.client.post(f"{BASE}/subscriptions/cancel/").status_code, 404)
        self.assertIsNone(Subscription.objects.get(user=other).cancelled_at)

    def test_a_cancelled_member_can_start_a_new_plan_only_after_it_ends(self):
        user = self.sign_in()
        self.subscribe("monthly")
        self.client.post(f"{BASE}/subscriptions/cancel/")
        self.assertEqual(self.subscribe("yearly").status_code, 409)             # still covered until the end
        Subscription.objects.filter(user=user).update(current_period_end=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.subscribe("yearly").status_code, 201)
        self.assertEqual(self.client.get(f"{BASE}/me/").data["plan"], "pro")
