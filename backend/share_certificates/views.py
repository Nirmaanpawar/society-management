from django.http import FileResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import NotFound

from .models import ShareCertificate
from .serializers import ShareCertificateSerializer, ShareCertificateCancelSerializer
from .permissions import IsAdminOrManager
from accounts.permissions import is_platform_admin, society_ids_for, MANAGER_ROLES


class ShareCertificateListCreateView(generics.ListCreateAPIView):
    serializer_class = ShareCertificateSerializer
    permission_classes = [IsAdminOrManager]

    def get_queryset(self):
        user = self.request.user

        if is_platform_admin(user):
            return ShareCertificate.objects.all()

        # Facility Manager can access certificates
        # belonging to societies where they are assigned.
        return ShareCertificate.objects.filter(
            society_id__in=society_ids_for(user, MANAGER_ROLES)
        )

    def perform_create(self, serializer):
        serializer.save()


class ShareCertificateDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = ShareCertificateSerializer
    permission_classes = [IsAdminOrManager]

    def get_queryset(self):
        user = self.request.user

        if is_platform_admin(user):
            return ShareCertificate.objects.all()

        return ShareCertificate.objects.filter(society_id__in=society_ids_for(user, MANAGER_ROLES))


class ShareCertificateCancelView(generics.UpdateAPIView):
    serializer_class = ShareCertificateSerializer
    permission_classes = [IsAdminOrManager]

    def get_queryset(self):
        user = self.request.user

        if is_platform_admin(user):
            return ShareCertificate.objects.all()

        return ShareCertificate.objects.filter(society_id__in=society_ids_for(user, MANAGER_ROLES))

    def get_serializer_class(self):
        return ShareCertificateCancelSerializer

    def perform_update(self, serializer):
        serializer.save(status=ShareCertificate.Status.CANCELLED)


class ShareCertificateDownloadView(generics.GenericAPIView):
    serializer_class = ShareCertificateSerializer
    permission_classes = [IsAdminOrManager]

    def get_queryset(self):
        user = self.request.user

        if is_platform_admin(user):
            return ShareCertificate.objects.all()

        return ShareCertificate.objects.filter(society_id__in=society_ids_for(user, MANAGER_ROLES))

    @extend_schema(responses={(200, "application/pdf"): OpenApiTypes.BINARY})
    def get(self, request, pk):
        certificate = get_object_or_404(self.get_queryset(), pk=pk)

        if not certificate.certificate_file:
            raise NotFound("Certificate file is not available.")

        return FileResponse(
            certificate.certificate_file.open("rb"),
            as_attachment=True,
            filename=certificate.certificate_file.name.split("/")[-1],
        )
