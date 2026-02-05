import os
import re

from django.db import models
from users.models import User


class Document(models.Model):
    STATUS_CHOICES = [
        ("pending", "Ожидает подтверждения"),
        ("approved", "Подтвержден"),
        ("rejected", "Отклонен"),
    ]
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="documents")
    file = models.FileField(upload_to="document/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    reason = models.TextField(blank=True, null=True, help_text="Причина отклонения")

    def __str__(self):
        path = self.file.name  # например, 'document/file_1lMFx5I.txt' или 'document\file_1lMFx5I.txt' на Windows
        # Удаляем суффикс, делая путь из папки и файла
        dirname = os.path.dirname(path)
        filename = os.path.basename(path)
        base, ext = os.path.splitext(filename)
        base_clean = re.sub(r"_[a-zA-Z0-9]+$", "", base)
        filename_clean = base_clean + ext

        if dirname:
            path_clean = os.path.join(dirname, filename_clean)
        else:
            path_clean = filename_clean

        # Заменяем все '\' на '/' для сравнения
        path_clean = path_clean.replace("\\", "/")
        return f"{self.owner.email} - {path_clean}"
