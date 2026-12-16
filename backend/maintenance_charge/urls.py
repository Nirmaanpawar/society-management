from django.urls import path

from .views import MaintenanceChargeDetailView, MaintenanceChargeListCreateView

urlpatterns = [
    path("", MaintenanceChargeListCreateView.as_view(), name="maintenance-charge-list-create"),
    path("<int:pk>/", MaintenanceChargeDetailView.as_view(), name="maintenance-charge-detail"),
]
