"""Configuração comum e identificadores do laboratório."""
import os
import re
from pathlib import Path

ALUNO_ID = "aluno-0571"
DEVICE_ID = "sensor-0571"
MODEL_VERSION = "iforest-0571-v1"


def run_id():
    valor = os.environ.get("RUN_ID", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", valor):
        raise ValueError("RUN_ID ausente ou invalido")
    return valor


def run_path():
    return Path(os.environ.get("DATA_DIR", "dados")) / run_id()


def filas():
    identificador = run_id()
    return f"telemetria-0571-{identificador}", f"dlq-0571-{identificador}"
