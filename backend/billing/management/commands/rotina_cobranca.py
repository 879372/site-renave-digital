from django.core.management.base import BaseCommand

from billing.service import run_daily


class Command(BaseCommand):
    help = "Fim de testes, fechamento mensal e inadimplência. Idempotente (cron do Railway de hora em hora)."

    def handle(self, *args, **options):
        run_daily()
        self.stdout.write("Rotina de cobrança concluída.")
