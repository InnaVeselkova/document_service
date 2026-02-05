from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied
from .models import Document
from .serializers import DocumentSerializer


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Document.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        print("VIEWSET.PERFORM_CREATE CALLED", serializer.validated_data)
        serializer.save()

    def perform_destroy(self, instance):
        if instance.owner != self.request.user:
            raise PermissionDenied("Вы можете удалять только свои документы")
        instance.delete()
