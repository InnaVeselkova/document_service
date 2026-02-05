from rest_framework import serializers
from .models import Document


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["id", "owner", "file", "status", "uploaded_at", "reason"]
        read_only_fields = ["id", "status", "uploaded_at", "owner"]

    def create(self, validated_data):
        print("SERIALIZER.CREATE CALLED", validated_data)
        request = self.context.get("request")
        return Document.objects.create(owner=request.user, **validated_data)
