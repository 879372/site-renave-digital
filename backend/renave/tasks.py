import logging

from integrations.http import ProviderError
from vault.models import Certificate

from . import service
from .models import StockVehicle

logger = logging.getLogger(__name__)


def sync_certificate_to_carven(certificate_id: int) -> None:
    cert = Certificate.objects.select_related("organization").filter(pk=certificate_id, is_active=True).first()
    if cert is None:
        return
    try:
        service.sync_certificate(cert)
    except ProviderError:
        logger.warning("Certificado %s não sincronizado com a Carven agora", certificate_id)
    except Exception:
        return  # erro de negócio já gravado em carven_sync_error


def resolve_stock_id(vehicle_id: int) -> None:
    """Uma tentativa logo após a entrada. Se o RENAVE ainda não listar o veículo,
    o id é resolvido em "Atualizar estoque" (service.sync_stock)."""
    vehicle = StockVehicle.objects.select_related("organization").filter(pk=vehicle_id).first()
    if vehicle is None or vehicle.id_estoque:
        return
    try:
        service.resolve_id(vehicle)
    except Exception:
        logger.warning("id_estoque do veículo %s ainda não disponível", vehicle_id)
