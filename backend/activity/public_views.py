"""Pages and triggers reached from outside the app: the unsubscribe link in emails, and the scheduler's trigger."""
import hmac

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from accounts.models import UserSettings

from live import class_email

from . import outreach


def unsubscribe_page(request, token):
    """GET shows the page and unsubscribes in one step (a mail scanner opening it only turns promos off, which is safe)."""
    user = outreach.user_from_unsubscribe_token(token)
    if user is None:
        return render(request, "emails/unsubscribed.html", {"ok": False}, status=404)
    UserSettings.objects.update_or_create(user=user, defaults={"promo_emails": False})
    return render(request, "emails/unsubscribed.html", {"ok": True})


@csrf_exempt
@require_POST
def run_recurring_email(request):
    """
    POST /api/v1/internal/run-recurring-email/ with the header X-Cron-Secret.
    A scheduler (Render cron job, or a free pinger such as cron-job.org) calls this every 15 minutes or so;
    it only sends when the admin has switched the recurring email (or the Zoom link emails) on and something is due. Disabled unless CRON_SECRET is set.
    """
    secret = getattr(settings, "CRON_SECRET", "")
    given = request.headers.get("X-Cron-Secret", "")
    if not secret or not hmac.compare_digest(secret.encode(), given.encode()):
        return JsonResponse({"error": "forbidden"}, status=403)
    result = outreach.run_recurring()
    links = class_email.run_class_reminders()  # the Zoom link emails before each live class
    return JsonResponse({"sent": result.sent if result else 0, "failed": result.failed if result else 0, "ran": bool(result),
                         "class_links": len(links), "class_link_emails": sum(r.sent for r in links)})
