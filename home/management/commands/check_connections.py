import time

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from home.connection import mark_offline, offline_after
from home.models import Equipment


class Command(BaseCommand):
    help = "Detects equipment whose data has stopped and generates an alert."

    def add_arguments(self, parser):
        parser.add_argument("--loop", action="store_true", help="Re-checks every 15 seconds")

    def run_once(self):
        limit = timezone.now() - offline_after()
        stale = Equipment.objects.filter(is_online=True).filter(
            Q(last_seen__lt=limit) | Q(last_seen__isnull=True)
        )
        for eq in stale:
            mark_offline(eq)
            self.stdout.write(f"offline: {eq}")

    def handle(self, *args, **opts):
        while True:
            self.run_once()
            if not opts["loop"]:
                break
            time.sleep(15)