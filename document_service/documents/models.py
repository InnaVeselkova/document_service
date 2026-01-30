from django.db import models
from users.models import User


class Document(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ожидает подтверждения'),
        ('approved', 'Подтвержден'),
        ('rejected', 'Отклонен'),
    ]
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='documents')
    file = models.FileField(upload_to='document/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    reason = models.TextField(blank=True, null=True, help_text='Причина отклонения')

    def __str__(self):
        return f"{self.user.email} - {self.file.name}"
