from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from .models import Alert

def offline_after():
    return timedelta(seconds=getattr(settings, "DEVICE_OFFLINE_AFTER_SECONDS", 60))

# It compares the time when data was last received with the current time, and determines whether the sensor is online or not.
def is_connected(eq):
    return bool(eq.last_seen and timezone.now() - eq.last_seen <= offline_after())

def mark_seen(eq):
    was_offline = not eq.is_online
    eq.last_seen = timezone.now()
    eq.is_online = True
    eq.save(update_fields=["last_seen", "is_online"])
    if was_offline: 
        Alert.objects.filter(
            source=eq, alert_type="connection", is_resolved=False
        ).update(is_resolved=True)


def mark_offline(eq):
    eq.is_online = False
    eq.save(update_fields=["is_online"])
    already = Alert.objects.filter(
        source=eq, alert_type="connection", is_resolved=False
    ).exists()
    if not already: 
        since = (
            timezone.localtime(eq.last_seen).strftime("%Y-%m-%d %H:%M")
            if eq.last_seen else "غير معروف"
        )
        Alert.objects.create(
            alert_type="connection",
            severity="high",
            source=eq,
            message=f"توقفت بيانات الحساسات من المعدة {eq.name}. آخر قراءة: {since}",
        )