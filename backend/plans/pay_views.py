"""The two web pages of a payment: the Cashfree checkout (opened from the app) and the page Cashfree sends the member back to."""
from django.conf import settings
from django.http import Http404
from django.shortcuts import render

from . import cashfree, payments
from .models import PaymentOrder


def checkout_page(request, order_id):
    order = PaymentOrder.objects.filter(order_id=order_id, status=PaymentOrder.Status.CREATED).select_related("plan").first()
    if order is None or not order.session_id:
        raise Http404()
    return render(request, "payments/checkout.html", {"order": order, "session_id": order.session_id, "mode": settings.CASHFREE_ENV})


def done_page(request, order_id):
    order = PaymentOrder.objects.filter(order_id=order_id).select_related("plan").first()
    if order is None:
        raise Http404()
    unreachable = False
    try:
        order = payments.settle(order_id)
    except cashfree.CashfreeError:
        unreachable = True
    state = "paid" if order.status == PaymentOrder.Status.PAID else "failed" if order.status == PaymentOrder.Status.EXPIRED else "waiting"
    return render(request, "payments/result.html", {"order": order, "state": state, "unreachable": unreachable})
