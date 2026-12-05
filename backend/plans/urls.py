from django.urls import path

from . import views

urlpatterns = [
    path("plans/", views.PlanListView.as_view()),
    path("subscriptions/", views.SubscriptionListView.as_view()),
    path("subscriptions/current/", views.CurrentSubscriptionView.as_view()),
    path("subscriptions/cancel/", views.CancelSubscriptionView.as_view()),
    path("payments/", views.PaymentHistoryView.as_view()),
    path("payments/orders/", views.CreateOrderView.as_view()),
    path("payments/orders/<str:order_id>/verify/", views.VerifyOrderView.as_view()),
    path("payments/webhook/", views.CashfreeWebhookView.as_view()),
]
