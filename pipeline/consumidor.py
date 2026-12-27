"""Consumo AMQP: confirmações manuais depois de persistência local."""
import json
import time

import joblib
from pipeline.armazenamento import Repositorio, agora, gravar_json
from pipeline.config import filas, run_id, run_path
from pipeline.mensageria import conectar

TOTAL_ESPERADO = 7


def main():
    destino = run_path()
    # Carregar exclusivamente o modelo gerado localmente pelo treinamento.
    modelo = joblib.load(destino / "modelo.joblib")
    meta = json.loads((destino / "treinamento.json").read_text(encoding="utf-8"))
    if meta["execucao"] != run_id():
        raise RuntimeError("Treinamento nao corresponde a esta execucao")
    repo = Repositorio(destino / "pipeline.sqlite3")
    fila, dlq = filas()
    try:
        conexao, canal = conectar()
        try:
            prazo = time.monotonic() + 90
            while time.monotonic() < prazo:
                metodo, propriedades, corpo = canal.basic_get(queue=fila, auto_ack=False)
                if metodo is None:
                    # Drena também reentregas pendentes caso o último commit já exista.
                    if repo.contar("bronze") >= TOTAL_ESPERADO:
                        break
                    time.sleep(0.5)
                    continue

                r = repo.processar(propriedades.message_id, corpo, modelo)
                print(f"[{agora()}] [PROCESSAMENTO] {r['status']} "
                      f"event_id={r['event_id']} message_id={r['message_id']} "
                      f"validos_antes={r['antes']} validos_depois={r['depois']} "
                      f"reentrega={r['reentrega']} motivo={r['motivo'] or '-'}", flush=True)

                if r["inferencia"] is not None:
                    print(f"[GOLD/IA] event_id={r['event_id']} "
                          f"{json.dumps(r['inferencia'])}", flush=True)

                if r["status"] == "INVALIDO":
                    canal.basic_reject(delivery_tag=metodo.delivery_tag, requeue=False)
                    print(f"[DLQ] REJECT apos commit: fila_destino={dlq}", flush=True)
                else:
                    canal.basic_ack(delivery_tag=metodo.delivery_tag)
                    print(f"[ACK] apos commit: event_id={r['event_id']}", flush=True)
        finally:
            conexao.close()

        resumo = repo.resumo(run_id(), meta)
        anomalias = repo.anomalias(run_id())
        if (resumo["total_recebidos"], resumo["eventos_validos"],
            resumo["eventos_duplicados"], resumo["eventos_invalidos"]) != (7, 5, 1, 1):
            print(json.dumps(resumo, indent=2), flush=True)
            raise SystemExit("Execucao incompleta ou cenario diferente de 7/5/1/1.")
        if resumo["eventos_normais"] + resumo["anomalias_detectadas"] != 5:
            raise RuntimeError("Inconsistencia na camada Gold")
        gravar_json(destino / "resumo_0571.json", resumo)
        gravar_json(destino / "anomalias_0571.json", anomalias)
        print("[GOLD] RESUMO FINAL REAL")
        print(json.dumps(resumo, indent=2), flush=True)
        print("[GOLD] ANOMALIAS")
        print(json.dumps(anomalias, indent=2), flush=True)
    finally:
        repo.fechar()


if __name__ == "__main__":
    main()
