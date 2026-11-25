"""
The Free / Pro rule, in one place.

    locked = the item is Pro  AND  the member is not Pro

List endpoints show every published item with a `locked` flag (so the app can draw the padlock).
Detail endpoints refuse a locked item with 403 {"error": "pro_required"} and send nothing from it.
"""
from rest_framework.exceptions import PermissionDenied

from .models import Access


class ProRequired(PermissionDenied):
    default_detail = {"error": "pro_required", "message": "Upgrade to Pro to open this item."}
    default_code = "pro_required"


def member_is_pro(request):
    """Asked once per request, so a list of 50 items does not run 50 subscription queries."""
    if not hasattr(request, "_praana_is_pro"):
        request._praana_is_pro = bool(request.user.is_authenticated and request.user.is_pro)
    return request._praana_is_pro


def is_locked(access, request):
    return access == Access.PRO and not member_is_pro(request)


def require_unlocked(obj, request):
    if is_locked(obj.access, request):
        raise ProRequired()
