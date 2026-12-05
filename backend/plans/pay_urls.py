from django.urls import path

from . import pay_views

urlpatterns = [
    path("<str:order_id>/", pay_views.checkout_page),
    path("<str:order_id>/done/", pay_views.done_page),
]
