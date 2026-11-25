from django.urls import path

from . import views

urlpatterns = [
    path("home/", views.HomeView.as_view()),
    path("me/stats/", views.StatsView.as_view()),
    path("me/badges/", views.BadgeListView.as_view()),
    path("me/practice/", views.PracticeCreateView.as_view()),
    path("me/favorites/", views.FavoritesView.as_view()),
    path("me/favorites/<str:item_type>/<int:item_id>/", views.FavoriteDeleteView.as_view()),
]
