from django.urls import path
from .views import BuildingListCreateView


urlpatterns = [
    path(
        "buildings/",
        BuildingListCreateView.as_view(),
        name="building-list-create"
    ),
]