from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import Document
from .tasks import send_notification_email


@receiver(pre_save, sender=Document)
def document_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            old = Document.objects.get(pk=instance.pk)
            instance._old_status = old.status
        except Document.DoesNotExist:
            instance._old_status = None
    else:
        instance._old_status = None


@receiver(post_save, sender=Document)
def document_notifications(sender, instance, created, **kwargs):
    if created:
        subject = f"Новый документ загружен: {instance.id}"
        message = f"Пользователь {instance.owner.email} загрузил файл {instance.file.name}. Проверьте админку."
        admin_emails = ["admin@example.com"]  # Замени на реальный email
        send_notification_email.delay(subject, message, admin_emails)
    else:
        old_status = getattr(instance, "_old_status", None)
        if old_status != instance.status:
            if instance.status == "approved":
                subject = "Ваш документ подтвержден! ✅"
                message = f"Документ {instance.file.name} прошел проверку."
                send_notification_email.delay(subject, message, [instance.owner.email])
            elif instance.status == "rejected":
                subject = "Ваш документ отклонен ❌"
                message = f"Документ {instance.file.name} отклонен. Причина: {instance.reason}"
                send_notification_email.delay(subject, message, [instance.owner.email])
