from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)


urlpatterns = [

    path("admin/", admin.site.urls),

    path(
        "api/schema/",
        SpectacularAPIView.as_view(permission_classes=[AllowAny]),
        name="schema",
    ),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[AllowAny]),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema", permission_classes=[AllowAny]),
        name="redoc",
    ),

    path(
        "api/accounts/",
        include("accounts.urls"),
    ),

    path(
        "api/societies/",
        include("societies.urls"),
    ),

    path(
        "api/user-society-roles/",
        include("user_society_roles.urls"),
    ),

    path(
        "api/buildings/",
        include("buildings.urls")
    ),

    path(
        "api/units/",
        include("buildings.unit_urls"),
    ),

    path(
        "api/owners/",
        include("owners.urls"),
    ),

    path(
        "api/ownerships/",
        include("ownership.urls"),
    ),

    path(
        "api/maintenance-charges/",
        include("maintenance_charge.urls"),
    ),

    path(
        "api/payments/",
        include("payments.urls"),
    ),

    path(
        "api/payment-allocations/",
        include("payment_allocation.urls"),
    ),

    path(
        "api/meetings/",
        include("meetings.urls"),
    ),

    path(
        "api/resolutions/",
        include("resolutions.urls"),
    ),

    path(
        "api/assets/",
        include("assets.urls")
    ),

    path(
        "api/token/",
        TokenObtainPairView.as_view(),
        name="token_obtain_pair"
    ),

    path(
        "api/token/refresh/",
        TokenRefreshView.as_view(),
        name="token_refresh"
    ),

    path(
    "api/maintenance/",
    include("maintenance.urls")
    ),
    path(
    "api/share-certificates/",
    include("share_certificates.urls"),
    ),
]

urlpatterns += static(
    settings.MEDIA_URL,
    document_root=settings.MEDIA_ROOT,
)