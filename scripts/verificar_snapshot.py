"""Gate de release: exige dois artefatos coerentes da execução real."""
import json
from pathlib import Path


def main():
    p = Path(__file__).resolve().parents[1] / "snapshot"
    resumo = json.loads((p / "resumo_0571.json").read_text())
    anomalias = json.loads((p / "anomalias_0571.json").read_text())
    assert resumo["aluno_id"] == anomalias["aluno_id"] == "aluno-0571"
    assert resumo["device_id"] == anomalias["device_id"] == "sensor-0571"
    assert resumo["execucao"] == anomalias["execucao"]
    assert tuple(resumo[k] for k in ("total_recebidos", "eventos_validos",
                                    "eventos_duplicados", "eventos_invalidos")) == (7, 5, 1, 1)
    assert resumo["camadas"] == {"bronze": 7, "silver": 5, "gold": 5}
    assert resumo["eventos_normais"] + resumo["anomalias_detectadas"] == 5
    assert resumo["anomalias_detectadas"] == anomalias["total"] == len(anomalias["anomalias"])
    assert resumo["amostras_treinamento"] == 500
    assert all(e["classe"] == "ANOMALIA" for e in anomalias["anomalias"])
    print("Snapshots coerentes da execucao:", resumo["execucao"])


if __name__ == "__main__":
    main()
