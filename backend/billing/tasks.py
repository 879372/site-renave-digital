"""Chamadas ao gateway de pagamento feitas direto na requisição (uma tentativa)."""

import logging

from integrations.http import ProviderError

logger = logging.getLogger(__name__)


def push_invoice(invoice_id: int) -> None:
    from . import gateway
    from .models import Invoice

    invoice = Invoice.objects.select_related("organization").filter(pk=invoice_id).first()
    if invoice is None:
        return
    try:
        gateway.push_invoice(invoice)
    except ProviderError as exc:
        logger.error("Fatura %s não enviada ao gateway: %s", invoice.public_id, exc)
    except Exception:
        logger.exception("Falha inesperada ao enviar a fatura %s ao gateway", invoice.public_id)


def cancel_gateway_payment(invoice_id: int) -> None:
    from . import gateway
    from .models import Invoice

    invoice = Invoice.objects.select_related("organization").filter(pk=invoice_id).first()
    if invoice is None:
        return
    try:
        gateway.cancel_payment(invoice)
    except Exception as exc:
        logger.warning("Não foi possível cancelar a cobrança da fatura %s: %s", invoice.public_id, exc)


def run_daily() -> None:
    from .service import run_daily as run

    run()


def confirm_checkout_payment(reference, transaction_nsu, slug) -> bool:
    """Uma tentativa no webhook. Se o pagamento ainda não aparecer no payment_check,
    a confirmação acontece no retorno autenticado do checkout (billing.views)."""
    from .webhooks import confirm_checkout

    try:
        if confirm_checkout(reference, transaction_nsu, slug):
            return True
        logger.info("Checkout ainda não confirmado pelo provedor; aguardando o retorno autenticado")
    except ProviderError:
        logger.warning("Checkout não pôde ser confirmado; revisão necessária")
    except Exception:
        logger.exception("Falha inesperada ao confirmar checkout")
    return False
