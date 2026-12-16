from django.db.models import Q
from rest_framework import generics

from accounts.permissions import (
    BILLING_MANAGEMENT_ROLES,
    IsFinancialManagerOrUnitOwnerReadOnly,
    is_platform_admin,
    society_ids_for,
)
from .models import PaymentAllocation
from .serializers import PaymentAllocationSerializer


def _allocation_base_queryset():
    return PaymentAllocation.objects.select_related(
        "payment",
        "payment__unit",
        "payment__unit__building",
        "payment__unit__building__society",
        "maintenance_charge",
    ).order_by("id")


class PaymentAllocationListCreateView(generics.ListCreateAPIView):
    serializer_class = PaymentAllocationSerializer
    permission_classes = [IsFinancialManagerOrUnitOwnerReadOnly]

    def get_queryset(self):
        user = self.request.user
        queryset = _allocation_base_queryset()
        if not is_platform_admin(user):
            billing_societies = society_ids_for(user, BILLING_MANAGEMENT_ROLES)
            user_societies = society_ids_for(user)
            queryset = queryset.filter(
                Q(payment__unit__building__society_id__in=billing_societies)
                | Q(
                    payment__unit__building__society_id__in=user_societies,
                    payment__unit__ownerships__owner__user=user,
                )
            ).distinct()

        payment_id = self.request.query_params.get("payment")
        charge_id = self.request.query_params.get("maintenance_charge")
        unit_id = self.request.query_params.get("unit")
        if payment_id:
            queryset = queryset.filter(payment_id=payment_id)
        if charge_id:
            queryset = queryset.filter(maintenance_charge_id=charge_id)
        if unit_id:
            queryset = queryset.filter(payment__unit_id=unit_id)
        return queryset


class PaymentAllocationDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PaymentAllocationSerializer
    permission_classes = [IsFinancialManagerOrUnitOwnerReadOnly]

    def get_queryset(self):
        user = self.request.user
        queryset = _allocation_base_queryset()
        if is_platform_admin(user):
            return queryset
        billing_societies = society_ids_for(user, BILLING_MANAGEMENT_ROLES)
        user_societies = society_ids_for(user)
        return queryset.filter(
            Q(payment__unit__building__society_id__in=billing_societies)
            | Q(
                payment__unit__building__society_id__in=user_societies,
                payment__unit__ownerships__owner__user=user,
            )
        ).distinct()
