from django.urls import path

from .views import ResolutionDetailView, ResolutionListCreateView

urlpatterns = [
    path("", ResolutionListCreateView.as_view(), name="resolution-list-create"),
    path("<int:pk>/", ResolutionDetailView.as_view(), name="resolution-detail"),
]
