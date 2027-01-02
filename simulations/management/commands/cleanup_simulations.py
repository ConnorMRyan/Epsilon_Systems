import os
import time
from django.core.management.base import BaseCommand
from simulations.models import SimulationHistory
from django.conf import settings

class Command(BaseCommand):
    help = 'Cleans up simulation result files older than 7 days'

    def handle(self, *args, **kwargs):
        media_root = settings.MEDIA_ROOT
        if not os.path.isdir(media_root):
            return  # No map has been drawn yet.
        seven_days_ago = time.time() - 7 * 86400

        for filename in os.listdir(media_root):
            file_path = os.path.join(media_root, filename)
            if os.path.isfile(file_path):
                file_time = os.path.getmtime(file_path)
                if file_time < seven_days_ago:
                    os.remove(file_path)
                    self.stdout.write(self.style.SUCCESS(f'Deleted {filename}'))
