import logging

from . import service
from .models import ComunicacaoVenda

logger = logging.getLogger(__name__)


def refresh_by_token(token: str) -> None:
    cv = ComunicacaoVenda.objects.select_related("organization").filter(notify_token=token).first()
    if cv is None:
        return
    try:
        service.refresh(cv)
    except Exception:
        logger.exception("Falha ao atualizar a comunicação de venda %s", cv.pk)
