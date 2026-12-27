import json
import pytest
from api.app import create_app
from pipeline.simulador_iot import gerar_evento


@pytest.fixture
def cliente(tmp_path):
    app = create_app()
    app.config.update(TESTING=True,
        RESUMO_PATH=str(tmp_path / "resumo.json"),
        ANOMALIAS_PATH=str(tmp_path / "anomalias.json"))
    return app.test_client()


def test_health_endpoint(cliente):
    resposta = cliente.get("/health")
    assert resposta.status_code == 200
    assert resposta.get_json()["status"] == "ok"
    assert resposta.get_json()["aluno_id"] == "aluno-0571"


def test_validacao_stateless(cliente):
    evento = gerar_evento(24.8, 66)
    resposta = cliente.post("/iot/eventos/validar", json=evento)
    assert resposta.status_code == 200
    assert resposta.get_json()["event_id"] == evento["event_id"]
    # Não persiste estado na requisição nem altera sua resposta.
    assert cliente.post("/iot/eventos/validar", json=evento).get_json() == resposta.get_json()


@pytest.mark.parametrize("alteracao", [
    {"temperatura_c": "invalido"}, {"umidade_pct": 101},
    {"event_id": "sem-uuid"}, {"device_id": "incorreto"},
    {"timestamp": "2026-01-01T00:00:00"}, {"temperatura_c": True},
])
def test_validacao_rejeita_campo_invalido(cliente, alteracao):
    evento = gerar_evento(25, 65)
    evento.update(alteracao)
    assert cliente.post("/iot/eventos/validar", json=evento).status_code == 400


def test_validacao_campo_ausente(cliente):
    evento = gerar_evento(25, 65)
    del evento["temperatura_c"]
    resposta = cliente.post("/iot/eventos/validar", json=evento)
    assert resposta.status_code == 400
    assert "temperatura_c" in resposta.get_json()["erro"]


def test_validacao_json_malformado(cliente):
    resposta = cliente.post("/iot/eventos/validar", data="{", content_type="application/json")
    assert resposta.status_code == 400
    assert cliente.post("/iot/eventos/validar", data="x").status_code == 400


def test_snapshot_ausente(cliente):
    assert cliente.get("/iot/0571/resumo").status_code == 503


def test_leitura_snapshot(cliente):
    # Fixture artificial restrita a testes, não é uma evidência de execução.
    from pathlib import Path
    dados = {"aluno_id": "aluno-0571", "eventos_validos": 5}
    Path(cliente.application.config["RESUMO_PATH"]).write_text(json.dumps(dados))
    Path(cliente.application.config["ANOMALIAS_PATH"]).write_text('{"total": 1, "anomalias": []}')
    assert cliente.get("/iot/0571/resumo").get_json() == dados
    assert cliente.get("/iot/0571/anomalias").get_json()["total"] == 1
