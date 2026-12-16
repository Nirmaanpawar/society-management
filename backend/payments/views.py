from decimal import Decimal
from django.db.models import DecimalField, Q, Sum
from django.db.models.functions import Coalesce
from rest_framework import generics

from accounts.mixins import ProtectedDeleteMixin
from accounts.permissions import (
    BILLING_MANAGEMENT_ROLES,
    IsFinancialManagerOrUnitOwnerReadOnly,
    is_platform_admin,
    society_ids_for,
)
from .models import Payment
from .serializers import PaymentSerializer


def _payment_base_queryset():
    return Payment.objects.select_related(
        "unit", "unit__building", "unit__building__society", "paid_by_owner"
    ).annotate(
        _allocated_amount=Coalesce(
            Sum("allocations__amount"),
            Decimal("0.00"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
    ).order_by("id")


class PaymentListCreateView(generics.ListCreateAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsFinancialManagerOrUnitOwnerReadOnly]

    def get_queryset(self):
        user = self.request.user
        queryset = _payment_base_queryset()
        if not is_platform_admin(user):
            billing_societies = society_ids_for(user, BILLING_MANAGEMENT_ROLES)
            user_societies = society_ids_for(user)
            queryset = queryset.filter(
                Q(unit__building__society_id__in=billing_societies)
                | Q(unit__building__society_id__in=user_societies, unit__ownerships__owner__user=user)
            ).distinct()

        unit_id = self.request.query_params.get("unit")
        building_id = self.request.query_params.get("building")
        method = self.request.query_params.get("method")
        payment_status = self.request.query_params.get("status")
        paid_by_owner = self.request.query_params.get("paid_by_owner")

        if unit_id:
            queryset = queryset.filter(unit_id=unit_id)
        if building_id:
            queryset = queryset.filter(unit__building_id=building_id)
        if method:
            queryset = queryset.filter(method=method)
        if payment_status:
            queryset = queryset.filter(status=payment_status)
        if paid_by_owner:
            queryset = queryset.filter(paid_by_owner_id=paid_by_owner)
        return queryset


class PaymentDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsFinancialManagerOrUnitOwnerReadOnly]
    protected_error_message = "Cannot delete payment while payment allocations exist."

    def get_queryset(self):
        user = self.request.user
        queryset = _payment_base_queryset()
        if is_platform_admin(user):
            return queryset
        billing_societies = society_ids_for(user, BILLING_MANAGEMENT_ROLES)
        user_societies = society_ids_for(user)
        return queryset.filter(
            Q(unit__building__society_id__in=billing_societies)
            | Q(unit__building__society_id__in=user_societies, unit__ownerships__owner__user=user)
        ).distinct()
