import json
import sqlite3
import uuid
from types import SimpleNamespace

from pipeline.armazenamento import Repositorio
from pipeline.simulador_iot import criar_cenario
from ia.treinamento import treinar


def test_medalhao_e_idempotencia(tmp_path, modelo):
    estimador, meta = modelo
    repo = Repositorio(tmp_path / "teste.sqlite3")
    cenario = criar_cenario()
    mensagens = []
    for tipo, evento in cenario:
        mid = str(uuid.uuid4())
        payload = json.dumps(evento).encode()
        r = repo.processar(mid, payload, estimador)
        assert r["status"] == tipo
        mensagens.append((mid, payload, r))
    assert mensagens[5][2]["antes"] == mensagens[5][2]["depois"] == 5
    assert mensagens[6][2]["antes"] == mensagens[6][2]["depois"] == 5
    assert repo.contar("bronze") == 7
    assert repo.contar("silver") == 5
    assert repo.contar("gold") == 5
    # Simula reentrega da MESMA mensagem pelo broker.
    repetida = repo.processar(mensagens[0][0], mensagens[0][1], estimador)
    assert repetida["reentrega"]
    assert repo.contar("bronze") == 7
    assert repo.contar("silver") == 5
    resumo = repo.resumo("teste-0571", meta)
    assert resumo["eventos_duplicados"] == resumo["eventos_invalidos"] == 1
    assert resumo["eventos_normais"] + resumo["anomalias_detectadas"] == 5
    assert resumo["anomalias_detectadas"] >= 1
    assert resumo["temperatura_media_c"] == round((25 + 24.2 + 26.4 + 42 + 12) / 5, 2)
    repo.fechar()


def test_ack_so_apos_commit_e_reject_sem_requeue(tmp_path, monkeypatch):
    # Teste de unidade com canal AMQP substituído; não é o teste real do broker.
    from pipeline import consumidor
    monkeypatch.setenv("RUN_ID", "teste-ack")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    destino = tmp_path / "teste-ack"
    treinar(destino)
    mensagens = [(str(uuid.uuid4()), json.dumps(e).encode()) for _, e in criar_cenario()]
    acoes = []

    class CanalTeste:
        def basic_get(self, **kwargs):
            assert kwargs["auto_ack"] is False
            i = len(acoes)
            if i >= len(mensagens):
                return None, None, None
            mid, corpo = mensagens[i]
            return SimpleNamespace(delivery_tag=i + 1), SimpleNamespace(message_id=mid), corpo

        def _verificar_commit(self, delivery_tag):
            mid = mensagens[delivery_tag - 1][0]
            with sqlite3.connect(destino / "pipeline.sqlite3") as conexao:
                linha = conexao.execute(
                    "SELECT status FROM bronze WHERE message_id = ?", (mid,)
                ).fetchone()
            assert linha is not None
            return linha[0]

        def basic_ack(self, delivery_tag):
            assert self._verificar_commit(delivery_tag) in ("VALIDO", "DUPLICADO")
            acoes.append("ACK")

        def basic_reject(self, delivery_tag, requeue):
            assert requeue is False
            assert self._verificar_commit(delivery_tag) == "INVALIDO"
            acoes.append("REJECT")

    canal = CanalTeste()
    monkeypatch.setattr(consumidor, "conectar",
                        lambda: (SimpleNamespace(close=lambda: None), canal))
    consumidor.main()
    assert acoes == ["ACK"] * 6 + ["REJECT"]
    resumo = json.loads((destino / "resumo_0571.json").read_text())
    anomalias = json.loads((destino / "anomalias_0571.json").read_text())
    assert resumo["eventos_validos"] == 5
    assert resumo["anomalias_detectadas"] == anomalias["total"]


def test_json_invalido_isolado(tmp_path, modelo):
    estimador, _ = modelo
    repo = Repositorio(tmp_path / "malformado.sqlite3")
    r = repo.processar(str(uuid.uuid4()), b"{", estimador)
    assert r["status"] == "INVALIDO"
    assert repo.contar("bronze") == 1
    assert repo.contar("silver") == repo.contar("gold") == 0
    repo.fechar()
