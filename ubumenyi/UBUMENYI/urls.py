from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from . import media

urlpatterns = [
    # Staff change their password on the site's page, which limits wrong tries.
    path(settings.ADMIN_PATH + "password_change/",
         RedirectView.as_view(pattern_name="password_change")),
    path(settings.ADMIN_PATH, admin.site.urls),
    path("", include("security.urls")),
    path("", include("portal.urls")),
    path("", include("culture.urls")),
    path("", include("community.urls")),
    path("", include("learn.root_urls")),
    path("learn/", include("learn.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, view=media.serve,
                          document_root=settings.MEDIA_ROOT)
