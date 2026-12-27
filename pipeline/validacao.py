"""A mesma validação é usada pelo consumidor e pelo endpoint REST."""
import math
import uuid
from datetime import datetime, timezone

from pipeline.config import DEVICE_ID


class EventoInvalido(ValueError):
    """Mensagem incompatível com o contrato de telemetria."""


def validar_evento(evento):
    if not isinstance(evento, dict):
        raise EventoInvalido("O evento deve ser um objeto JSON")

    campos = ("event_id", "device_id", "timestamp", "temperatura_c", "umidade_pct")
    for campo in campos:
        if campo not in evento:
            raise EventoInvalido(f"Campo obrigatorio ausente: {campo}")

    if not isinstance(evento["event_id"], str):
        raise EventoInvalido("event_id deve ser UUID em texto")
    try:
        event_id = str(uuid.UUID(evento["event_id"]))
    except (ValueError, AttributeError, TypeError) as erro:
        raise EventoInvalido("event_id deve ser um UUID valido") from erro

    if evento["device_id"] != DEVICE_ID:
        raise EventoInvalido("device_id deve ser sensor-0571")

    try:
        if not isinstance(evento["timestamp"], str):
            raise ValueError
        instante = datetime.fromisoformat(evento["timestamp"])
        if instante.tzinfo is None:
            raise ValueError
        timestamp = instante.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError, OverflowError) as erro:
        raise EventoInvalido("timestamp deve ser ISO 8601 com fuso horario") from erro

    valores = {}
    for campo in ("temperatura_c", "umidade_pct"):
        valor = evento[campo]
        if type(valor) not in (int, float):
            raise EventoInvalido(f"Valor nao numerico: {campo}")
        try:
            valor = float(valor)
        except (ValueError, OverflowError) as erro:
            raise EventoInvalido(f"Valor invalido: {campo}") from erro
        if not math.isfinite(valor):
            raise EventoInvalido(f"Valor nao finito: {campo}")
        valores[campo] = valor
    if not -50 <= valores["temperatura_c"] <= 80:
        raise EventoInvalido("Temperatura fora da faixa fisica simulada")
    if not 0 <= valores["umidade_pct"] <= 100:
        raise EventoInvalido("Umidade fora do intervalo de 0 a 100")

    # Normaliza UUID, fuso horário e valores; ignora atributos desconhecidos.
    return {"event_id": event_id, "device_id": DEVICE_ID, "timestamp": timestamp, **valores}
