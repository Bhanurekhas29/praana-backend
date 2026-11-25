from django.urls import path

from . import views

urlpatterns = [
    path("albums/", views.AlbumListView.as_view()),
    path("photos/", views.PhotoListView.as_view()),
]
