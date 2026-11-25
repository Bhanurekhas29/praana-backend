from decimal import ROUND_HALF_UP, Decimal

from rest_framework import serializers

from .models import Plan, Subscription


def months_in(plan):
    """30 days = 1 month. 90 days = 3 months. 365 days = 12 months."""
    return max(1, round(plan.duration_days / 30))


def per_month(plan):
    return (plan.price / months_in(plan)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def baseline_per_month(plans):
    """What one month costs on the shortest plan. Savings on longer plans are measured against it."""
    plans = list(plans)
    monthly = next((p for p in plans if p.code == "monthly"), None)
    if monthly:
        return per_month(monthly)
    return max((per_month(p) for p in plans), default=Decimal("0"))


class PlanSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(max_digits=10, decimal_places=2, coerce_to_string=False)
    months = serializers.SerializerMethodField()
    price_per_month = serializers.SerializerMethodField()
    savings_percent = serializers.SerializerMethodField()

    class Meta:
        model = Plan
        fields = ("id", "code", "name", "price", "currency", "duration_days", "trial_days",
                  "months", "price_per_month", "savings_percent", "is_best_value")

    def get_months(self, plan):
        return months_in(plan)

    def get_price_per_month(self, plan):
        return float(per_month(plan))

    def get_savings_percent(self, plan):
        base = self.context.get("baseline") or Decimal("0")
        if not base:
            return 0
        return max(0, int(((1 - per_month(plan) / base) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)
    status = serializers.CharField(read_only=True)
    auto_renews = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = ("id", "plan", "status", "source", "started_at", "trial_ends_at",
                  "current_period_end", "cancelled_at", "auto_renews")

    def get_auto_renews(self, sub):
        return sub.status in ("trialing", "active")  # not cancelled, not expired


class SubscribeSerializer(serializers.Serializer):
    plan = serializers.CharField()  # the plan code ("yearly") or its id
