import base64
import hashlib
import hmac
import json
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User

from . import cashfree
from .models import Payment, PaymentOrder, Plan, Subscription

BASE = "/api/v1"
KEYS = dict(CASHFREE_APP_ID="test-id", CASHFREE_SECRET_KEY="test-secret", CASHFREE_ENV="sandbox", DEMO_PAYMENTS=False,
            SITE_URL="https://praana.example.com")


def setup_plan():
    return Plan.objects.create(code="yearly", name="Yearly", price=Decimal("1999.00"), duration_days=365, trial_days=7)


def member(email="a@example.com"):
    return User.objects.create_user(email=email, password="Lotus-Flow-2026", name="Asha", email_verified=True)


def paid_info(amount="1999.00"):
    return {"order_status": "PAID", "order_amount": float(amount)}


@override_settings(**KEYS)
class CashfreeOrderTests(APITestCase):
    def setUp(self):
        self.plan = setup_plan()
        self.user = member()
        self.client.force_authenticate(self.user)

    def create_order(self):
        with mock.patch("plans.cashfree.create_order", return_value={"payment_session_id": "session_abc"}) as made:
            res = self.client.post(f"{BASE}/payments/orders/", {"plan": "yearly"})
        return res, made

    def test_creating_an_order_returns_the_checkout_page_and_gives_no_plan_yet(self):
        res, made = self.create_order()
        self.assertEqual(res.status_code, 201)
        order = PaymentOrder.objects.get()
        self.assertEqual(res.data["checkout_url"], f"https://praana.example.com/pay/{order.order_id}/")
        self.assertEqual(order.amount, Decimal("1999.00"))
        self.assertEqual(order.status, "created")
        self.assertFalse(Subscription.objects.exists())  # no plan until Cashfree confirms
        self.assertTrue(made.call_args.kwargs["notify_url"].endswith("/api/v1/payments/webhook/"))

    def test_the_price_comes_from_the_server_never_from_the_app(self):
        with mock.patch("plans.cashfree.create_order", return_value={"payment_session_id": "s"}):
            self.client.post(f"{BASE}/payments/orders/", {"plan": "yearly", "amount": 1})
        self.assertEqual(PaymentOrder.objects.get().amount, Decimal("1999.00"))

    def test_unknown_plan_and_unverified_email_and_running_plan_are_refused(self):
        self.assertEqual(self.client.post(f"{BASE}/payments/orders/", {"plan": "nope"}).status_code, 400)
        self.user.email_verified = False
        self.user.save()
        self.assertEqual(self.client.post(f"{BASE}/payments/orders/", {"plan": "yearly"}).status_code, 403)
        self.user.email_verified = True
        self.user.save()
        Subscription.objects.create(user=self.user, plan=self.plan, current_period_end=timezone.now() + timedelta(days=5))
        self.assertEqual(self.client.post(f"{BASE}/payments/orders/", {"plan": "yearly"}).status_code, 409)

    def test_a_cashfree_outage_gives_a_clear_error_and_no_order(self):
        with mock.patch("plans.cashfree.create_order", side_effect=cashfree.CashfreeError("down")):
            res = self.client.post(f"{BASE}/payments/orders/", {"plan": "yearly"})
        self.assertEqual(res.status_code, 502)
        self.assertFalse(PaymentOrder.objects.exists())

    def test_paying_gives_the_plan_exactly_once_however_often_it_is_checked(self):
        self.create_order()
        order = PaymentOrder.objects.get()
        with mock.patch("plans.cashfree.get_order", return_value=paid_info()), \
             mock.patch("plans.cashfree.get_payments", return_value=[{"payment_status": "SUCCESS", "cf_payment_id": 777}]):
            first = self.client.post(f"{BASE}/payments/orders/{order.order_id}/verify/")
            again = self.client.post(f"{BASE}/payments/orders/{order.order_id}/verify/")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.data["status"], "paid")
        self.assertEqual(first.data["user"]["plan"], "pro")
        self.assertEqual(again.data["status"], "paid")
        self.assertEqual(Subscription.objects.count(), 1)
        payment = Payment.objects.get()
        self.assertEqual((payment.provider, payment.status, payment.provider_payment_id), ("cashfree", "paid", "777"))

    def test_unpaid_stays_waiting_and_a_wrong_amount_gives_nothing(self):
        self.create_order()
        order = PaymentOrder.objects.get()
        with mock.patch("plans.cashfree.get_order", return_value={"order_status": "ACTIVE", "order_amount": 1999.0}):
            self.assertEqual(self.client.post(f"{BASE}/payments/orders/{order.order_id}/verify/").data["status"], "created")
        with mock.patch("plans.cashfree.get_order", return_value=paid_info("1.00")):
            self.assertEqual(self.client.post(f"{BASE}/payments/orders/{order.order_id}/verify/").data["status"], "created")
        self.assertFalse(Subscription.objects.exists())

    def test_expired_orders_are_marked_and_never_give_a_plan(self):
        self.create_order()
        order = PaymentOrder.objects.get()
        with mock.patch("plans.cashfree.get_order", return_value={"order_status": "EXPIRED", "order_amount": 1999.0}):
            self.assertEqual(self.client.post(f"{BASE}/payments/orders/{order.order_id}/verify/").data["status"], "expired")
        self.assertFalse(Subscription.objects.exists())

    def test_nobody_can_check_or_use_someone_elses_order(self):
        self.create_order()
        order = PaymentOrder.objects.get()
        self.client.force_authenticate(member("b@example.com"))
        self.assertEqual(self.client.post(f"{BASE}/payments/orders/{order.order_id}/verify/").status_code, 404)

    def test_history_lists_paid_orders_only_for_this_member(self):
        self.create_order()
        order = PaymentOrder.objects.get()
        self.assertEqual(self.client.get(f"{BASE}/payments/").data["data"], [])  # still waiting
        with mock.patch("plans.cashfree.get_order", return_value=paid_info()), mock.patch("plans.cashfree.get_payments", return_value=[]):
            self.client.post(f"{BASE}/payments/orders/{order.order_id}/verify/")
        rows = self.client.get(f"{BASE}/payments/").data["data"]
        self.assertEqual([(r["plan"], r["amount"], r["status"]) for r in rows], [("Yearly", 1999.0, "paid")])
        self.client.force_authenticate(member("b@example.com"))
        self.assertEqual(self.client.get(f"{BASE}/payments/").data["data"], [])

    def test_the_trial_still_needs_no_payment_but_a_paid_plan_cannot_skip_paying(self):
        res = self.client.post(f"{BASE}/subscriptions/", {"plan": "yearly"})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["subscription"]["status"], "trialing")
        self.assertFalse(Payment.objects.exists())
        other = member("c@example.com")
        Subscription.objects.create(user=other, plan=self.plan, current_period_end=timezone.now())  # trial already used
        self.client.force_authenticate(other)
        res = self.client.post(f"{BASE}/subscriptions/", {"plan": "yearly"})
        self.assertEqual(res.status_code, 402)
        self.assertEqual(res.data["error"], "payment_required")

    def test_without_keys_payments_are_unavailable(self):
        with override_settings(CASHFREE_APP_ID="", CASHFREE_SECRET_KEY=""):
            self.assertEqual(self.client.post(f"{BASE}/payments/orders/", {"plan": "yearly"}).status_code, 503)


@override_settings(**KEYS)
class WebhookAndPagesTests(APITestCase):
    def setUp(self):
        self.plan = setup_plan()
        self.user = member()
        self.order = PaymentOrder.objects.create(order_id="PRAtest1", user=self.user, plan=self.plan, amount=self.plan.price,
                                                 session_id="session_abc")

    def signed(self, body):
        raw = json.dumps(body).encode()
        ts = "1700000000"
        sig = base64.b64encode(hmac.new(b"test-secret", ts.encode() + raw, hashlib.sha256).digest()).decode()
        return raw, {"HTTP_X_WEBHOOK_SIGNATURE": sig, "HTTP_X_WEBHOOK_TIMESTAMP": ts}

    def post_hook(self, raw, headers):
        return self.client.post(f"{BASE}/payments/webhook/", raw, content_type="application/json", **headers)

    def test_a_genuine_webhook_gives_the_plan(self):
        raw, headers = self.signed({"data": {"order": {"order_id": "PRAtest1"}}})
        with mock.patch("plans.cashfree.get_order", return_value=paid_info()), mock.patch("plans.cashfree.get_payments", return_value=[]):
            self.assertEqual(self.post_hook(raw, headers).status_code, 200)
        self.assertEqual(Subscription.objects.filter(user=self.user).count(), 1)

    def test_a_forged_webhook_does_nothing(self):
        raw, headers = self.signed({"data": {"order": {"order_id": "PRAtest1"}}})
        headers["HTTP_X_WEBHOOK_SIGNATURE"] = "forged"
        with mock.patch("plans.cashfree.get_order", return_value=paid_info()) as asked:
            self.assertEqual(self.post_hook(raw, headers).status_code, 400)
        asked.assert_not_called()
        self.assertFalse(Subscription.objects.exists())
        self.assertEqual(self.client.post(f"{BASE}/payments/webhook/", {}, format="json").status_code, 400)

    def test_checkout_page_opens_for_a_waiting_order_only(self):
        res = self.client.get("/pay/PRAtest1/")
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "session_abc")
        self.assertContains(res, 'mode: "sandbox"')
        self.assertEqual(self.client.get("/pay/PRAnothing/").status_code, 404)
        PaymentOrder.objects.filter(pk=self.order.pk).update(status="paid")
        self.assertEqual(self.client.get("/pay/PRAtest1/").status_code, 404)

    def test_return_page_confirms_a_payment(self):
        with mock.patch("plans.cashfree.get_order", return_value=paid_info()), mock.patch("plans.cashfree.get_payments", return_value=[]):
            res = self.client.get("/pay/PRAtest1/done/")
        self.assertContains(res, "Payment received")
        self.assertEqual(Subscription.objects.filter(user=self.user).count(), 1)

    def test_return_page_when_cashfree_is_unreachable_says_so_instead_of_crashing(self):
        with mock.patch("plans.cashfree.get_order", side_effect=cashfree.CashfreeError("down")):
            res = self.client.get("/pay/PRAtest1/done/")
        self.assertContains(res, "Checking your payment")
        self.assertFalse(Subscription.objects.exists())

    def test_signature_check(self):
        raw, headers = self.signed({"a": 1})
        self.assertTrue(cashfree.webhook_is_genuine(raw, headers["HTTP_X_WEBHOOK_SIGNATURE"], headers["HTTP_X_WEBHOOK_TIMESTAMP"]))
        self.assertFalse(cashfree.webhook_is_genuine(raw + b"x", headers["HTTP_X_WEBHOOK_SIGNATURE"], headers["HTTP_X_WEBHOOK_TIMESTAMP"]))
        self.assertFalse(cashfree.webhook_is_genuine(raw, "", ""))
