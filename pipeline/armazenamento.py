"""Medalhão didático: três tabelas SQLite e exportação de resultados."""
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from ia.inferencia import classificar
from pipeline.config import ALUNO_ID, DEVICE_ID, MODEL_VERSION
from pipeline.validacao import EventoInvalido, validar_evento


def agora():
    return datetime.now(timezone.utc).isoformat()


def gravar_json(path: Path, objeto):
    temporario = path.with_suffix(".tmp")
    temporario.write_text(json.dumps(objeto, indent=2, ensure_ascii=False), encoding="utf-8")
    temporario.replace(path)


class Repositorio:
    def __init__(self, arquivo: Path):
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(arquivo)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS bronze (
                message_id TEXT PRIMARY KEY,
                event_id TEXT,
                payload TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('VALIDO','DUPLICADO','INVALIDO')),
                motivo TEXT NOT NULL,
                recebido_em TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS silver (
                event_id TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                temperatura_c REAL NOT NULL,
                umidade_pct REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS gold (
                event_id TEXT PRIMARY KEY REFERENCES silver(event_id),
                classe TEXT NOT NULL CHECK(classe IN ('NORMAL','ANOMALIA')),
                score REAL NOT NULL,
                modelo TEXT NOT NULL
            );
        """)

    def contar(self, camada):
        # Não aceitar nomes de tabela vindos do usuário.
        if camada not in {"bronze", "silver", "gold"}:
            raise ValueError("Camada invalida")
        return self.db.execute(f"SELECT COUNT(*) FROM {camada}").fetchone()[0]

    def processar(self, message_id, corpo, modelo):
        """Um único commit armazena Bronze e, quando válido, Silver e Gold."""
        id_ausente = not isinstance(message_id, str) or not message_id
        if id_ausente:
            message_id = "sem-id-" + hashlib.sha256(corpo).hexdigest()
        payload = corpo.decode("utf-8", errors="replace")
        antes = self.contar("silver")
        anterior = self.db.execute(
            "SELECT status, event_id, motivo FROM bronze WHERE message_id = ?", (message_id,)
        ).fetchone()
        if anterior:
            return {**dict(anterior), "message_id": message_id,
                    "antes": antes, "depois": antes, "reentrega": True, "inferencia": None}

        evento_id = None
        motivo = ""
        inferencia = None
        with self.db:
            try:
                evento = json.loads(corpo.decode("utf-8"))
                if isinstance(evento, dict):
                    evento_id = str(evento.get("event_id", ""))[:128]
                if id_ausente:
                    raise EventoInvalido("message_id ausente")
                evento = validar_evento(evento)
                evento_id = evento["event_id"]
            except (EventoInvalido, UnicodeError, json.JSONDecodeError) as erro:
                status = "INVALIDO"
                motivo = str(erro)
            else:
                existe = self.db.execute(
                    "SELECT 1 FROM silver WHERE event_id = ?", (evento_id,)
                ).fetchone()
                if existe:
                    status = "DUPLICADO"
                    motivo = "event_id ja processado"
                else:
                    status = "VALIDO"
                    # Inferência somente após validação e deduplicação.
                    inferencia = classificar(modelo, evento)
                    self.db.execute(
                        "INSERT INTO silver VALUES (?, ?, ?, ?, ?)",
                        (evento_id, evento["device_id"], evento["timestamp"],
                         evento["temperatura_c"], evento["umidade_pct"]),
                    )
                    self.db.execute("INSERT INTO gold VALUES (?, ?, ?, ?)",
                        (evento_id, inferencia["classe"], inferencia["score"], MODEL_VERSION))
            self.db.execute("INSERT INTO bronze VALUES (?, ?, ?, ?, ?, ?)",
                (message_id, evento_id, payload, status, motivo, agora()))
        # A confirmação ao broker será feita pelo consumidor SOMENTE após este commit.
        return {"message_id": message_id, "event_id": evento_id, "status": status,
                "motivo": motivo, "antes": antes, "depois": self.contar("silver"),
                "reentrega": False, "inferencia": inferencia}

    def resumo(self, execucao, meta):
        contagens = dict(self.db.execute(
            "SELECT status, COUNT(*) FROM bronze GROUP BY status").fetchall())
        classes = dict(self.db.execute(
            "SELECT classe, COUNT(*) FROM gold GROUP BY classe").fetchall())
        media_t, media_u = self.db.execute(
            "SELECT AVG(temperatura_c), AVG(umidade_pct) FROM silver").fetchone()
        return {
            "aluno_id": ALUNO_ID, "device_id": DEVICE_ID, "execucao": execucao,
            "total_recebidos": self.contar("bronze"),
            "eventos_validos": self.contar("silver"),
            "eventos_duplicados": contagens.get("DUPLICADO", 0),
            "eventos_invalidos": contagens.get("INVALIDO", 0),
            "eventos_normais": classes.get("NORMAL", 0),
            "anomalias_detectadas": classes.get("ANOMALIA", 0),
            "temperatura_media_c": round(media_t, 2) if media_t is not None else None,
            "umidade_media_pct": round(media_u, 2) if media_u is not None else None,
            "camadas": {nome: self.contar(nome) for nome in ("bronze", "silver", "gold")},
            "modelo": meta["modelo"], "amostras_treinamento": meta["amostras_treinamento"],
            "gerado_em": agora(),
        }

    def anomalias(self, execucao):
        linhas = self.db.execute("""
            SELECT s.event_id, s.device_id, s.timestamp, s.temperatura_c, s.umidade_pct,
                   g.classe, g.score, g.modelo
            FROM silver s JOIN gold g USING(event_id)
            WHERE g.classe = 'ANOMALIA' ORDER BY s.timestamp, s.event_id
        """).fetchall()
        return {"aluno_id": ALUNO_ID, "device_id": DEVICE_ID, "execucao": execucao,
                "total": len(linhas), "anomalias": [dict(linha) for linha in linhas]}

    def fechar(self):
        self.db.close()
