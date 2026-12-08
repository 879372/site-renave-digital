"""Atualização de consultas, chamada direto pela API (webhook) e pelo cron de varredura."""

import logging
from datetime import timedelta

from django.utils import timezone

from integrations.http import ProviderError

from . import service
from .models import Consulta

logger = logging.getLogger(__name__)


def refresh_consulta(provider_consulta_id: str) -> None:
    """Uma tentativa. Se falhar, a varredura de pendentes (cron a cada 5 min) tenta de novo."""
    consulta = Consulta.objects.filter(provider_consulta_id=provider_consulta_id).select_related("organization", "reservation").first()
    if consulta is None:
        return
    try:
        service.refresh(consulta)
    except ProviderError:
        logger.warning("Consulta %s não pôde ser atualizada agora; a varredura tenta de novo", consulta.pk)


def sweep_pending() -> int:
    """Contingência do webhook: revisa consultas em processamento há mais de 5 minutos."""
    limit = timezone.now() - timedelta(minutes=5)
    ids = list(
        Consulta.objects.filter(status__in=[Consulta.Status.PENDING, Consulta.Status.PROCESSING], updated_at__lt=limit)
        .exclude(provider_consulta_id="")
        .values_list("provider_consulta_id", flat=True)[:200]
    )
    for provider_id in ids:
        try:
            refresh_consulta(provider_id)
        except Exception:
            logger.exception("Falha ao revisar a consulta %s", provider_id)
    return len(ids)
