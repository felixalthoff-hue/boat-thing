"""Maps web addresses to the code that handles them."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Django's ready-made login and logout pages
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("boats.urls")),
]
