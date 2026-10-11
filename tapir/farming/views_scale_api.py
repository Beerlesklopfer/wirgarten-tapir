# STUB BEGIN [M5/AP5.2] Harvest scale API, compatible with the Micro Farm Planner public API.
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView


class ScaleApiStubView(APIView):
    """Authenticated via the X-API-Key header against ScaleApiKey (M5)."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    @extend_schema(exclude=True)
    def get(self, request, *args, **kwargs):
        return self.not_implemented()

    @extend_schema(exclude=True)
    def post(self, request, *args, **kwargs):
        return self.not_implemented()

    @staticmethod
    def not_implemented():
        return Response(
            {"detail": "Die Waagen-Schnittstelle folgt in Meilenstein M5."},
            status=status.HTTP_501_NOT_IMPLEMENTED,
        )


# STUB END [M5/AP5.2]
