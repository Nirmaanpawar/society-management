from django.urls import path

from .views import OwnerDetailView, OwnerListCreateView

urlpatterns = [
    path("", OwnerListCreateView.as_view(), name="owner-list-create"),
    path("<int:pk>/", OwnerDetailView.as_view(), name="owner-detail"),
]
