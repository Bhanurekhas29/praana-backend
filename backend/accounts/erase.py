from django.db import transaction
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken


@transaction.atomic
def erase_member(user):
    """Remove a member's personal data and sign them out everywhere."""
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)  # every phone they were signed in on is signed out

    if user.avatar:
        user.avatar.delete(save=False)

    if not user.subscriptions.exists():
        user.delete()  # nothing to keep: remove the row completely (their activity goes with it)
        return

    # They had a plan, so payment records must stay. Keep an empty shell and remove everything personal.
    user.favorite_videos.all().delete()
    user.favorite_asanas.all().delete()
    user.video_progress.all().delete()
    user.practice_logs.all().delete()
    user.badges.all().delete()
    user.email_codes.all().delete()
    user.support_requests.all().delete()
    user.payment_orders.filter(subscription__isnull=True).delete()  # unpaid attempts; paid ones are the payment record
    if hasattr(user, "settings"):
        user.settings.delete()
    user.email = f"deleted-{user.pk}@deleted.invalid"
    user.name = "Deleted member"
    user.phone = ""
    user.avatar = ""
    user.email_verified = False
    user.is_active = False
    user.set_unusable_password()
    user.save()
