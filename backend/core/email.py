"""Envio de e-mails transacionais logo após o commit, na própria requisição, com reply-to para o suporte."""

import logging
import uuid

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction

from .email_backend import DELIVERY_HEADER, ResendDeliveryError

logger = logging.getLogger(__name__)


def _deliver(subject: str, body: str, to: list[str]):
    """Uma tentativa (timeout de EMAIL_TIMEOUT). Falha é registrada e não derruba a resposta da API."""
    message = EmailMessage(
        subject=subject,
        body=body,
        to=to,
        reply_to=[settings.SUPPORT_EMAIL],
        headers={DELIVERY_HEADER: str(uuid.uuid4())},
    )
    try:
        message.send(fail_silently=False)
    except ResendDeliveryError as exc:
        if exc.retryable:
            logger.warning("Falha temporária no envio de e-mail; não será reenviado automaticamente")
        else:
            logger.error("Envio de e-mail recusado; confira a configuração do Resend")
        return None
    except Exception:
        logger.warning("Falha ao enviar e-mail; não será reenviado automaticamente", exc_info=True)
        return None
    provider_id = getattr(message, "resend_message_id", None)
    logger.info("E-mail aceito pelo provedor", extra={"data": {"provider_id": provider_id}})
    return {"provider_id": provider_id}


def send(subject: str, body: str, to: list[str]) -> None:
    """Envia após o commit da transação (não envia e-mail de operação desfeita)."""
    footer = "\n\n—\nREVENDA DIGITAL\nEste é um e-mail automático. Para falar com a gente, responda esta mensagem."
    transaction.on_commit(lambda: _deliver(subject, body + footer, to), robust=True)
