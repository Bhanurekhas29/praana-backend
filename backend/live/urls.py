from django.urls import path

from . import views

urlpatterns = [
    path("live-classes/", views.LiveClassListView.as_view()),
    path("live-classes/<int:pk>/", views.LiveClassDetailView.as_view()),
]
