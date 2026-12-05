"""
A small client for Cashfree Payment Gateway (orders API). Only the calls Praana needs.

Test money:  CASHFREE_ENV=sandbox  with the Test App ID and Secret from the Cashfree dashboard.
Real money:  CASHFREE_ENV=production with the Production keys. Nothing else changes.
"""
import base64
import hashlib
import hmac
import json
import urllib.error
import urllib.request

from django.conf import settings

HOSTS = {"sandbox": "https://sandbox.cashfree.com/pg", "production": "https://api.cashfree.com/pg"}


class CashfreeError(Exception):
    """Cashfree could not be reached, or refused the request."""


def configured():
    return bool(settings.CASHFREE_APP_ID and settings.CASHFREE_SECRET_KEY)


def _call(method, path, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(HOSTS[settings.CASHFREE_ENV] + path, data=body, method=method, headers={
        "x-client-id": settings.CASHFREE_APP_ID,
        "x-client-secret": settings.CASHFREE_SECRET_KEY,
        "x-api-version": settings.CASHFREE_API_VERSION,
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(request, timeout=20) as res:
            return json.loads(res.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode()).get("message", "")
        except Exception:  # noqa: BLE001
            detail = ""
        raise CashfreeError(f"Cashfree said {e.code}. {detail}".strip()) from e
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise CashfreeError("Could not reach Cashfree.") from e


def create_order(order_id, amount, currency, user, return_url, notify_url=None):
    """Start an order. The answer holds payment_session_id, which the checkout page needs."""
    phone = "".join(c for c in (user.phone or "") if c.isdigit())[-10:]
    meta = {"return_url": return_url}
    if notify_url:
        meta["notify_url"] = notify_url
    return _call("POST", "/orders", {
        "order_id": order_id,
        "order_amount": float(amount),
        "order_currency": currency,
        # Cashfree needs a 10-digit phone. Members who gave none get a placeholder (fine for test mode).
        "customer_details": {"customer_id": f"member{user.pk}", "customer_email": user.email,
                             "customer_phone": phone if len(phone) == 10 else "9999999999", "customer_name": user.name[:100]},
        "order_meta": meta,
        "order_note": "Praana Pro",
    })


def get_order(order_id):
    return _call("GET", f"/orders/{order_id}")


def get_payments(order_id):
    result = _call("GET", f"/orders/{order_id}/payments")
    return result if isinstance(result, list) else []


def webhook_is_genuine(raw_body, signature, timestamp):
    """Cashfree signs every webhook: base64(HMAC-SHA256(timestamp + body, secret))."""
    if not (signature and timestamp and settings.CASHFREE_SECRET_KEY):
        return False
    digest = hmac.new(settings.CASHFREE_SECRET_KEY.encode(), timestamp.encode() + raw_body, hashlib.sha256).digest()
    return hmac.compare_digest(base64.b64encode(digest).decode(), signature)
