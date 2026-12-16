from django.urls import path

from .views import PaymentAllocationDetailView, PaymentAllocationListCreateView

urlpatterns = [
    path("", PaymentAllocationListCreateView.as_view(), name="payment-allocation-list-create"),
    path("<int:pk>/", PaymentAllocationDetailView.as_view(), name="payment-allocation-detail"),
]
