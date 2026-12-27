"""HTTP stateless: validação pura e leitura de resultados persistidos."""
import json
import os
from pathlib import Path

from flask import Flask, jsonify, request

from pipeline.config import ALUNO_ID, DEVICE_ID
from pipeline.validacao import EventoInvalido, validar_evento

RAIZ = Path(__file__).resolve().parents[1]


def create_app():
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=64 * 1024,
        RESUMO_PATH=os.environ.get("RESUMO_PATH", str(RAIZ / "snapshot/resumo_0571.json")),
        ANOMALIAS_PATH=os.environ.get("ANOMALIAS_PATH", str(RAIZ / "snapshot/anomalias_0571.json")),
    )

    @app.get("/health")
    def health():
        return jsonify(status="ok", aluno_id=ALUNO_ID, device_id=DEVICE_ID), 200

    @app.post("/iot/eventos/validar")
    def validar():
        if not request.is_json:
            return jsonify(erro="Content-Type deve ser application/json"), 400
        try:
            dados = validar_evento(request.get_json(silent=True))
        except EventoInvalido as err:
            return jsonify(erro=str(err), aluno_id=ALUNO_ID), 400
        # Endpoint de validação: não registra nem publica eventos.
        return jsonify(status="valido", event_id=dados["event_id"], aluno_id=ALUNO_ID), 200

    def ler_resultado(chave):
        try:
            dados = json.loads(Path(app.config[chave]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return jsonify(erro="Resultado ainda nao disponivel", aluno_id=ALUNO_ID), 503
        if not isinstance(dados, dict):
            return jsonify(erro="Resultado indisponivel", aluno_id=ALUNO_ID), 503
        return jsonify(dados), 200

    @app.get("/iot/0571/resumo")
    def resumo():
        return ler_resultado("RESUMO_PATH")

    @app.get("/iot/0571/anomalias")
    def anomalias():
        return ler_resultado("ANOMALIAS_PATH")

    @app.errorhandler(413)
    def limite(_):
        return jsonify(erro="Corpo da requisicao excede o limite"), 413

    return app


app = create_app()
