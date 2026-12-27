"""Batch: modelo não supervisionado treinado somente em dados sintéticos."""
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest

from pipeline.config import ALUNO_ID, MODEL_VERSION, run_id, run_path

SEED = 571
AMOSTRAS = 500


def treinar(destino: Path):
    destino.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    # Referência experimental de condições usuais, não limite agronômico validado.
    matriz = np.column_stack((rng.normal(25, 2, AMOSTRAS), rng.normal(65, 5, AMOSTRAS)))
    np.savetxt(destino / "treino_sintetico.csv", matriz, delimiter=",",
               header="temperatura_c,umidade_pct", comments="")
    modelo = IsolationForest(n_estimators=100, contamination=0.05,
                             random_state=SEED, n_jobs=1)
    modelo.fit(matriz)
    joblib.dump(modelo, destino / "modelo.joblib")
    meta = {
        "aluno_id": ALUNO_ID, "modelo": MODEL_VERSION,
        "algoritmo": "IsolationForest", "semente": SEED,
        "amostras_treinamento": AMOSTRAS,
        "atributos": ["temperatura_c", "umidade_pct"],
        "contaminacao": 0.05, "origem": "sintetica",
        "execucao": run_id(),
    }
    (destino / "treinamento.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return modelo, meta


def main():
    modelo, meta = treinar(run_path())
    print("[BATCH] TREINAMENTO CONCLUIDO", flush=True)
    print(json.dumps(meta, indent=2), flush=True)
    print("[BATCH] Modelo gravado no volume persistente", flush=True)


if __name__ == "__main__":
    main()
