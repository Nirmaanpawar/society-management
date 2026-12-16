from django.urls import path

from .views import OwnershipDetailView, OwnershipListCreateView

urlpatterns = [
    path("", OwnershipListCreateView.as_view(), name="ownership-list-create"),
    path("<int:pk>/", OwnershipDetailView.as_view(), name="ownership-detail"),
]
