from django.urls import path

from . import views

urlpatterns = [
    path("asana-categories/", views.AsanaCategoryListView.as_view()),
    path("asanas/", views.AsanaListView.as_view()),
    path("asanas/<int:pk>/", views.AsanaDetailView.as_view()),
    path("video-categories/", views.VideoCategoryListView.as_view()),
    path("videos/", views.VideoListView.as_view()),
    path("videos/featured/", views.FeaturedVideoView.as_view()),
    path("videos/continue-watching/", views.ContinueWatchingView.as_view()),
    path("videos/<int:pk>/", views.VideoDetailView.as_view()),
    path("videos/<int:pk>/progress/", views.VideoProgressView.as_view()),
]
