"""NessWebServer URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf.urls.static import static
from django.urls import path, include
from django.views.generic import TemplateView
from django.views.i18n import JavaScriptCatalog
from rest_framework.authtoken import views as rest_views
from django.contrib.auth import views as auth_views

from NessWebServer import settings
from NessWebServer.api.router import api_logout, main_router
from users.views import locked_out
from error_page import errors as error_pages

urlpatterns = [
    path("admin/", admin.site.urls),
    path('accounts/login/', auth_views.LoginView.as_view(template_name='users/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(template_name='users/logout.html'), name='logout'),
    path('user/', include('users.urls')),
    path('', include('ness_comms.urls')),
    path('locked-out/', locked_out, name='locked-out'),

    # Language selection (login page) — gives the built-in set_language
    # view at /i18n/setlang/, and the JS translation catalog the dashboard's
    # inline script uses for runtime-set text (arming state, siren, etc.)
    path('i18n/', include('django.conf.urls.i18n')),
    path('jsi18n/', JavaScriptCatalog.as_view(), name='javascript-catalog'),

    path('api/', include(main_router.urls)),
    path('api/api-token-auth/', rest_views.obtain_auth_token, name='api-token-auth'),
    path('api/logout/', api_logout, name='api-logout'),

    # Service worker must be served from the root scope
    path('sw.js', TemplateView.as_view(
        template_name='sw.js',
        content_type='application/javascript',
    ), name='sw'),

    # Preview every friendly error page (superusers only, or anyone in DEBUG).
    path('error-preview/', error_pages.preview, name='error-preview'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Friendly error pages (see error_page/errors.py). CSRF_FAILURE_VIEW is set in settings.
handler400 = 'error_page.errors.bad_request'
handler403 = 'error_page.errors.permission_denied'
handler404 = 'error_page.errors.page_not_found'
handler500 = 'error_page.errors.server_error'
