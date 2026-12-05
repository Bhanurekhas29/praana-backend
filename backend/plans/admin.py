from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Payment, PaymentOrder, Plan, Subscription


@admin.register(Plan)
class PlanAdmin(ModelAdmin):
    list_display = ("name", "code", "price", "currency", "duration_days", "trial_days", "is_best_value", "is_active")
    list_editable = ("price", "is_active")


@admin.register(Subscription)
class SubscriptionAdmin(ModelAdmin):
    list_display = ("user", "plan", "source", "status", "started_at", "current_period_end")
    list_filter = ("source", "plan")
    search_fields = ("user__email",)
    autocomplete_fields = ("user",)


@admin.register(Payment)
class PaymentAdmin(ModelAdmin):
    list_display = ("subscription", "amount", "currency", "status", "paid_at")
    list_filter = ("status",)


@admin.register(PaymentOrder)
class PaymentOrderAdmin(ModelAdmin):
    list_display = ("order_id", "user", "plan", "amount", "status", "created_at", "paid_at")
    list_filter = ("status", "plan")
    search_fields = ("order_id", "user__email", "cf_payment_id")
    readonly_fields = [f.name for f in PaymentOrder._meta.fields if f.name != "id"]
    exclude = ("session_id",)

    def has_add_permission(self, request):
        return False
