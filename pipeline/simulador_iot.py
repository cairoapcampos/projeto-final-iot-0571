"""Cinco eventos distintos, uma republicação e um evento inválido."""
import json
import time
import uuid
from datetime import datetime, timezone
import pika

from pipeline.config import DEVICE_ID, filas
from pipeline.mensageria import conectar

# Valores de demonstração independentes dos dados de treinamento.
LEITURAS = [(25.0, 65.0), (24.2, 61.0), (26.4, 69.5), (42.0, 30.0), (12.0, 95.0)]


def agora():
    return datetime.now(timezone.utc).isoformat()


def gerar_evento(temperatura, umidade):
    return {
        "event_id": str(uuid.uuid4()), "device_id": DEVICE_ID,
        "timestamp": agora(), "temperatura_c": temperatura, "umidade_pct": umidade,
    }


def criar_cenario():
    validos = [gerar_evento(t, u) for t, u in LEITURAS]
    invalido = gerar_evento(26.0, 62.0)
    del invalido["temperatura_c"]
    return (
        [("VALIDO", evento) for evento in validos]
        + [("DUPLICADO", validos[0].copy()), ("INVALIDO", invalido)]
    )


def main():
    conexao, canal = conectar()
    fila, _ = filas()
    canal.confirm_delivery()
    try:
        for tipo, evento in criar_cenario():
            message_id = str(uuid.uuid4())
            payload = json.dumps(evento, ensure_ascii=False)
            canal.basic_publish(
                exchange="", routing_key=fila, body=payload.encode("utf-8"),
                mandatory=True,
                properties=pika.BasicProperties(
                    message_id=message_id, content_type="application/json",
                    delivery_mode=2,
                ),
            )
            print(f"[{agora()}] [INGESTAO] {tipo} message_id={message_id} {payload}", flush=True)
            time.sleep(0.25)
        print(f"[INGESTAO] {DEVICE_ID} fila={fila} total_publicados=7", flush=True)
    finally:
        conexao.close()


if __name__ == "__main__":
    main()
