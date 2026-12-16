from django.urls import path

from .views import UserSocietyRoleDetailView, UserSocietyRoleListCreateView

urlpatterns = [
    path("", UserSocietyRoleListCreateView.as_view(), name="user-society-role-list-create"),
    path("<int:pk>/", UserSocietyRoleDetailView.as_view(), name="user-society-role-detail"),
]
