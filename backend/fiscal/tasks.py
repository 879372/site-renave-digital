import logging

from integrations.http import ProviderError

from . import service
from .models import NotaFiscal

logger = logging.getLogger(__name__)


def emitir_nfe(nota_id: int) -> None:
    """Emite na hora, dentro da requisição. Em falha de comunicação, libera a reserva
    e deixa a nota em erro para o usuário reenviar (sem novas tentativas automáticas)."""
    nota = NotaFiscal.objects.select_related("organization", "vehicle", "reservation").filter(pk=nota_id).first()
    if nota is None:
        return
    try:
        service.emitir(nota)
    except ProviderError:
        if nota.reservation:
            from wallet import service as wallet

            wallet.release(nota.reservation, "falha de comunicação")
            nota.reservation = None
            nota.save(update_fields=["reservation", "updated_at"])
    except Exception:
        logger.exception("Falha inesperada ao emitir a NF-e %s", nota_id)
