from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.fields import DateTimeField
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import UserSerializer

from . import cashfree, payments
from .models import Payment, PaymentOrder, Plan, Subscription
from .serializers import PlanSerializer, SubscribeSerializer, SubscriptionSerializer, baseline_per_month


class PaymentsUnavailable(APIException):
    status_code = 503
    default_detail = {"error": "payments_unavailable", "message": "Payments are not switched on yet."}
    default_code = "payments_unavailable"


class PaymentRequired(APIException):
    status_code = 402
    default_code = "payment_required"
    default_detail = {"error": "payment_required", "message": "This plan has to be paid for. Please pay to continue."}


class EmailNotVerified(APIException):
    status_code = 403
    default_code = "email_not_verified"
    default_detail = {"error": "email_not_verified", "message": "Please verify your email first."}


class AlreadySubscribed(APIException):
    status_code = 409
    default_code = "already_subscribed"

    def __init__(self, until):
        super().__init__({"error": "already_subscribed", "message": "You already have an active plan.",
                          "current_period_end": until})


def active_plans():
    return Plan.objects.filter(is_active=True).order_by("sort_order")


def current_subscription(user):
    """The member's running subscription (trial, paid, cancelled-but-not-ended, or admin-given)."""
    return user.subscriptions.filter(current_period_end__gt=timezone.now()).select_related("plan") \
        .order_by("-current_period_end").first()


def trial_available(user):
    """One free trial per member: only members who have never had any plan can use it."""
    return not Subscription.objects.filter(user=user).exists()


class PlanListView(APIView):
    """GET /plans/  ->  the plan cards, with price per month and how much each longer plan saves."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        plans = list(active_plans())
        data = PlanSerializer(plans, many=True, context={"baseline": baseline_per_month(plans)}).data
        return Response({"data": data, "meta": {"trial_available": trial_available(request.user)}})


class SubscriptionListView(APIView):
    """
    GET /subscriptions/   ->  this member's plan history, newest first
    POST /subscriptions/  {plan}  ->  start a plan (with the free trial if the member has not used it)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        subs = request.user.subscriptions.select_related("plan")
        return Response({"data": SubscriptionSerializer(subs, many=True, context={"request": request}).data})

    def post(self, request):
        # With Cashfree connected, this only starts the free trial. Paid plans go through /payments/orders/.
        # Without it, "paying" just starts the plan. That is for demos only, so it is off on a real server
        # unless DEMO_PAYMENTS=1 is set on purpose.
        if not (cashfree.configured() or settings.DEMO_PAYMENTS):
            raise PaymentsUnavailable()
        if not request.user.email_verified:
            raise EmailNotVerified()  # one free trial per real email

        serializer = SubscribeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ref = serializer.validated_data["plan"].strip()
        by_id = ref.isdigit() and len(ref) <= 9  # a very long number cannot be a real id
        plan = (active_plans().filter(pk=int(ref)) if by_id else active_plans().filter(code=ref.lower())).first()
        if plan is None:
            raise ValidationError({"plan": "This plan does not exist."})

        with transaction.atomic():
            member = User.objects.select_for_update().get(pk=request.user.pk)  # a double tap waits here, then sees the plan
            running = current_subscription(member)
            if running:
                raise AlreadySubscribed(DateTimeField().to_representation(running.current_period_end))

            now = timezone.now()
            with_trial = trial_available(member) and plan.trial_days > 0
            if cashfree.configured() and not with_trial:
                raise PaymentRequired()
            if with_trial:
                trial_end = now + timedelta(days=plan.trial_days)
                sub = Subscription.objects.create(
                    user=member, plan=plan, source=Subscription.Source.TRIAL, started_at=now,
                    trial_ends_at=trial_end, current_period_end=trial_end + timedelta(days=plan.duration_days))
            else:
                sub = Subscription.objects.create(
                    user=member, plan=plan, source=Subscription.Source.PAYMENT, started_at=now,
                    current_period_end=now + timedelta(days=plan.duration_days))
                Payment.objects.create(subscription=sub, amount=plan.price, currency=plan.currency, provider="demo",
                                       status=Payment.Status.PAID, paid_at=now)

        ctx = {"request": request}
        return Response(
            {"subscription": SubscriptionSerializer(sub, context=ctx).data, "user": UserSerializer(member, context=ctx).data},
            status=status.HTTP_201_CREATED,
        )


class CurrentSubscriptionView(APIView):
    """GET /subscriptions/current/  ->  the running plan, or data: null. Used by Manage plan."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sub = current_subscription(request.user)
        return Response({"data": SubscriptionSerializer(sub, context={"request": request}).data if sub else None})


class CancelSubscriptionView(APIView):
    """
    POST /subscriptions/cancel/  ->  stop renewing. Pro access stays until the end of the period already covered.
    Cancelling twice is fine.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        with transaction.atomic():
            sub = current_subscription(request.user)
            if sub is None:
                return Response({"error": "no_active_subscription", "message": "You do not have an active plan."},
                                status=status.HTTP_404_NOT_FOUND)
            if sub.cancelled_at is None:
                sub.cancelled_at = timezone.now()
                sub.save(update_fields=["cancelled_at"])
        return Response({"subscription": SubscriptionSerializer(sub, context={"request": request}).data,
                         "user": UserSerializer(request.user, context={"request": request}).data})


def plan_from(ref):
    ref = str(ref or "").strip()
    by_id = ref.isdigit() and len(ref) <= 9
    return (active_plans().filter(pk=int(ref)) if by_id else active_plans().filter(code=ref.lower())).first()


def order_answer(order, request):
    sub = order.subscription
    return {"order_id": order.order_id, "status": order.status,
            "subscription": SubscriptionSerializer(sub, context={"request": request}).data if sub else None,
            "user": UserSerializer(request.user, context={"request": request}).data}


class CreateOrderView(APIView):
    """POST /payments/orders/ {plan}  ->  an order at Cashfree, and the page address to pay on."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not cashfree.configured():
            raise PaymentsUnavailable()
        if not request.user.email_verified:
            raise EmailNotVerified()
        plan = plan_from(request.data.get("plan"))
        if plan is None:
            raise ValidationError({"plan": "This plan does not exist."})
        running = current_subscription(request.user)
        if running:
            raise AlreadySubscribed(DateTimeField().to_representation(running.current_period_end))

        order_id = payments.new_order_id()
        base = settings.SITE_URL.rstrip("/")
        try:
            made = cashfree.create_order(
                order_id, plan.price, plan.currency, request.user, return_url=f"{base}/pay/{order_id}/done/",
                notify_url=f"{base}/api/v1/payments/webhook/" if base.startswith("https://") else None)
        except cashfree.CashfreeError as e:
            return Response({"error": "payment_gateway", "message": "We could not start the payment. Please try again."},
                            status=status.HTTP_502_BAD_GATEWAY)
        session_id = made.get("payment_session_id", "")
        if not session_id:
            return Response({"error": "payment_gateway", "message": "We could not start the payment. Please try again."},
                            status=status.HTTP_502_BAD_GATEWAY)
        PaymentOrder.objects.create(order_id=order_id, user=request.user, plan=plan, amount=plan.price,
                                    currency=plan.currency, session_id=session_id)
        return Response({"order_id": order_id, "checkout_url": f"{base}/pay/{order_id}/", "amount": float(plan.price),
                         "currency": plan.currency}, status=status.HTTP_201_CREATED)


class VerifyOrderView(APIView):
    """POST /payments/orders/<order_id>/verify/  ->  ask Cashfree if it was paid, and give the plan if so."""
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        order = PaymentOrder.objects.filter(order_id=order_id, user=request.user).first()
        if order is None:
            return Response({"error": "not_found", "message": "We could not find this payment."}, status=status.HTTP_404_NOT_FOUND)
        try:
            order = payments.settle(order_id)
        except cashfree.CashfreeError:
            return Response({"error": "payment_gateway", "message": "We could not check the payment just now. Please try again."},
                            status=status.HTTP_502_BAD_GATEWAY)
        return Response(order_answer(order, request))


class PaymentHistoryView(APIView):
    """GET /payments/  ->  this member's receipts: paid and cancelled payments, newest first."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = request.user.payment_orders.exclude(status=PaymentOrder.Status.CREATED).select_related("plan")[:50]
        return Response({"data": [{
            "order_id": o.order_id, "plan": o.plan.name, "amount": float(o.amount), "currency": o.currency,
            "status": o.status, "paid_at": o.paid_at, "created_at": o.created_at} for o in rows]})


class CashfreeWebhookView(APIView):
    """POST /payments/webhook/  <-  Cashfree tells us a payment happened. We check the signature, then ask Cashfree."""
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        raw = request.body
        if not cashfree.webhook_is_genuine(raw, request.headers.get("x-webhook-signature", ""),
                                           request.headers.get("x-webhook-timestamp", "")):
            return Response(status=status.HTTP_400_BAD_REQUEST)
        order_id = ((request.data.get("data") or {}).get("order") or {}).get("order_id")
        if order_id and PaymentOrder.objects.filter(order_id=order_id).exists():
            try:
                payments.settle(order_id)
            except cashfree.CashfreeError:
                return Response(status=status.HTTP_503_SERVICE_UNAVAILABLE)  # Cashfree will send it again
        return Response(status=status.HTTP_200_OK)
