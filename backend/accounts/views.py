from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .serializers import UserMeSerializer


class CurrentUserView(generics.RetrieveAPIView):
    """Return the authenticated user's profile and active society roles."""

    serializer_class = UserMeSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user
