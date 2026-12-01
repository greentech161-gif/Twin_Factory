from django.db.models.signals import post_save
from django.dispatch import receiver

from home.models import Alert

from .models import AuditLog
from .services import log_action


@receiver(post_save, sender=Alert)
def log_alert_created(sender, instance, created, **kwargs):
    if created:
        log_action(
            f"تنبيه جديد ({instance.get_severity_display()}): "
            f"{instance.source.name} - {instance.get_alert_type_display()}",
            source=AuditLog.Source.AUTO,
        )