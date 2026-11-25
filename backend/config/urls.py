from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from accounts.views import reset_password_page


def health(request):
    """Render pings this to know the service is up."""
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health/", health),
    path("admin/", admin.site.urls),
    path("reset-password/", reset_password_page),  # page opened from the password reset email
    path("api/v1/", include("accounts.urls")),
    path("api/v1/", include("catalog.urls")),
    path("api/v1/", include("live.urls")),
    path("api/v1/", include("gallery.urls")),
    path("api/v1/", include("activity.urls")),
    path("api/v1/", include("plans.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
