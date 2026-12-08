from django.core.management.base import BaseCommand

from consultas.tasks import sweep_pending


class Command(BaseCommand):
    help = "Revisa consultas pendentes há mais de 5 minutos (cron do Railway a cada 5 min)."

    def handle(self, *args, **options):
        total = sweep_pending()
        self.stdout.write(f"{total} consulta(s) revisada(s).")
