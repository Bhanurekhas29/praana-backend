from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Payment, Plan, Subscription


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
