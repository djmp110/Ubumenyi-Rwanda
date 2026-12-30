from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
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

urlpatterns.append(re_path(r"^%s(?P<path>.*)$" % settings.MEDIA_URL.lstrip("/"),
                           media.uploaded, name="uploaded_file"))
