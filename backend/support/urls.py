from django.urls import path

from . import views

urlpatterns = [
    path("support/faqs/", views.FaqListView.as_view()),
    path("support/requests/", views.SupportRequestView.as_view()),
]
