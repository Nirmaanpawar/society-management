from django.urls import path

from .views import SocietyDetailView, SocietyListCreateView

urlpatterns = [
    path("", SocietyListCreateView.as_view(), name="society-list-create"),
    path("<int:pk>/", SocietyDetailView.as_view(), name="society-detail"),
]
