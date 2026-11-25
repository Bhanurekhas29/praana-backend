from django.urls import path

from . import views

urlpatterns = [
    path("plans/", views.PlanListView.as_view()),
    path("subscriptions/", views.SubscriptionListView.as_view()),
    path("subscriptions/current/", views.CurrentSubscriptionView.as_view()),
    path("subscriptions/cancel/", views.CancelSubscriptionView.as_view()),
]
