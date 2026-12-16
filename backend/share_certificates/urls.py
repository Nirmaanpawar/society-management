from django.urls import path

from .views import (
    ShareCertificateListCreateView,
    ShareCertificateDetailView,
    ShareCertificateCancelView,
    ShareCertificateDownloadView,
)

urlpatterns = [
    path(
        "",
        ShareCertificateListCreateView.as_view(),
        name="share-certificate-list-create",
    ),
    path(
        "<int:pk>/",
        ShareCertificateDetailView.as_view(),
        name="share-certificate-detail",
    ),
    path(
        "<int:pk>/cancel/",
        ShareCertificateCancelView.as_view(),
        name="share-certificate-cancel",
    ),
    path(
        "<int:pk>/download/",
        ShareCertificateDownloadView.as_view(),
        name="share-certificate-download",
    ),
]