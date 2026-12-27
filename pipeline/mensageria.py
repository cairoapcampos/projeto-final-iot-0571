"""Conexão compartilhada; DLQ por roteamento do exchange padrão."""
import os
import pika

from pipeline.config import filas


def conectar():
    parametros = pika.ConnectionParameters(
        host=os.environ.get("RABBITMQ_HOST", "broker"),
        port=5672,
        credentials=pika.PlainCredentials(
            os.environ["RABBITMQ_USER"],
            os.environ["RABBITMQ_PASSWORD"],
        ),
        heartbeat=60,
        blocked_connection_timeout=30,
        connection_attempts=20,
        retry_delay=3,
        socket_timeout=5,
    )
    conexao = pika.BlockingConnection(parametros)
    canal = conexao.channel()
    fila, dlq = filas()
    canal.queue_declare(queue=dlq, durable=True)
    canal.queue_declare(
        queue=fila, durable=True,
        arguments={"x-dead-letter-exchange": "", "x-dead-letter-routing-key": dlq},
    )
    return conexao, canal
