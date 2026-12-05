"""Turning a Cashfree order into a plan. Nothing here trusts the app or the browser: Cashfree is asked."""
import uuid
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from . import cashfree
from .models import Payment, PaymentOrder, Subscription


def new_order_id():
    return "PRA" + uuid.uuid4().hex  # long and random: it is also the secret link to the checkout page


def settle(order_id):
    """
    Ask Cashfree about the order and update ours. Safe to call many times, from the app, the return page and
    the webhook at once: the plan is created exactly once. Raises CashfreeError if Cashfree cannot be reached.
    """
    order = PaymentOrder.objects.get(order_id=order_id)
    if order.status != PaymentOrder.Status.CREATED:
        return order

    info = cashfree.get_order(order_id)
    cf_status = (info.get("order_status") or "").upper()
    if cf_status == "PAID" and Decimal(str(info.get("order_amount", "0"))) == order.amount:
        paid_ref = ""
        try:
            for p in cashfree.get_payments(order_id):
                if (p.get("payment_status") or "").upper() == "SUCCESS":
                    paid_ref = str(p.get("cf_payment_id", ""))
                    break
        except cashfree.CashfreeError:
            pass  # the payment id is only for our records
        return _mark_paid(order_id, paid_ref)
    if cf_status in ("EXPIRED", "TERMINATED", "TERMINATION_REQUESTED"):
        PaymentOrder.objects.filter(order_id=order_id, status=PaymentOrder.Status.CREATED).update(status=PaymentOrder.Status.EXPIRED)
        order.refresh_from_db()
    return order


def _mark_paid(order_id, paid_ref):
    with transaction.atomic():
        order = PaymentOrder.objects.select_for_update().select_related("plan", "user").get(order_id=order_id)
        if order.status == PaymentOrder.Status.PAID:
            return order  # another request got here first

        now = timezone.now()
        running = order.user.subscriptions.filter(current_period_end__gt=now).order_by("-current_period_end").first()
        start = running.current_period_end if running else now  # a plan bought while one runs begins when that one ends
        sub = Subscription.objects.create(
            user=order.user, plan=order.plan, source=Subscription.Source.PAYMENT, started_at=now,
            current_period_end=start + timedelta(days=order.plan.duration_days), provider_ref=order.order_id)
        Payment.objects.create(subscription=sub, amount=order.amount, currency=order.currency, provider="cashfree",
                               provider_payment_id=paid_ref or order.order_id, status=Payment.Status.PAID, paid_at=now)
        order.status = PaymentOrder.Status.PAID
        order.paid_at = now
        order.cf_payment_id = paid_ref
        order.subscription = sub
        order.save(update_fields=["status", "paid_at", "cf_payment_id", "subscription"])
        return order
