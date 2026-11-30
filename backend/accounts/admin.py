from datetime import timedelta

from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils import timezone
from unfold.admin import ModelAdmin, StackedInline
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from plans.models import Plan, Subscription

from .models import User, UserSettings


class AddUserForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "name")
        field_classes = {}


class ChangeUserForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = "__all__"


class SettingsInline(StackedInline):
    model = UserSettings
    extra = 0
    can_delete = False


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = ChangeUserForm
    add_form = AddUserForm
    change_password_form = AdminPasswordChangeForm
    ordering = ("-date_joined",)
    list_display = ("email", "name", "plan", "date_joined", "last_login", "email_verified", "is_active")
    list_filter = ("is_active", "is_staff", "email_verified")
    search_fields = ("email", "name")
    inlines = [SettingsInline]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("name", "phone", "avatar")}),
        ("Access", {"fields": ("email_verified", "is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "name", "password1", "password2")}),)
    actions = ["give_pro_30_days", "remove_pro"]

    @admin.display(description="Plan")
    def plan(self, obj):
        return "Pro" if obj.is_pro else "Free"

    @admin.action(description="Give Pro for 30 days")
    def give_pro_30_days(self, request, queryset):
        plan = Plan.objects.filter(code="monthly").first() or Plan.objects.first()
        if plan is None:
            self.message_user(request, "Create a plan first.", messages.ERROR)
            return
        now = timezone.now()
        for user in queryset:
            Subscription.objects.create(
                user=user, plan=plan, source=Subscription.Source.ADMIN,
                started_at=now, current_period_end=now + timedelta(days=30),
            )
        self.message_user(request, f"{queryset.count()} member(s) are now Pro.")

    @admin.action(description="Remove Pro (end subscriptions now)")
    def remove_pro(self, request, queryset):
        now = timezone.now()
        Subscription.objects.filter(user__in=queryset, current_period_end__gt=now).update(current_period_end=now)
        self.message_user(request, f"{queryset.count()} member(s) are now Free.")
