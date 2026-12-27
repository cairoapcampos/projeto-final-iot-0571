#!/usr/bin/env bash
set +x
set -euo pipefail
[[ $# == 1 ]] || { echo "Uso: bash scripts/verificar_publicacao.sh https://SEU-SERVICO.onrender.com"; exit 1; }
url="${1%/}"
[[ "$url" =~ ^https://[a-zA-Z0-9-]+\.onrender\.com$ ]] || { echo "Use a URL HTTPS base do servico Render, sem token ou caminho."; exit 1; }
python3 scripts/verificar_snapshot.py
RUN_ID="$(python3 -c 'import json; print(json.load(open("snapshot/resumo_0571.json"))["execucao"])')"
[[ "$RUN_ID" =~ ^[A-Za-z0-9_-]+$ ]] || exit 1
EVID_DIR="$PWD/evidencias/$RUN_ID"
mkdir -p "$EVID_DIR"
registrar() {
    local arquivo="$1"; shift
    {
        printf '\nData UTC: %s\nIdentificacao: aluno-0571 | Execucao: %s\n' "$(date -u +%FT%TZ)" "$RUN_ID"
        printf '$'; printf ' %q' "$@"; printf '\n'
        "$@"
    } 2>&1 | tee "$EVID_DIR/$arquivo"
}
registrar 25_publicado_health.txt curl -v --fail-with-body --max-time 180 "$url/health"
registrar 26_publicado_resumo.txt curl -v --fail-with-body --max-time 180 "$url/iot/0571/resumo"
registrar 27_publicado_anomalias.txt curl -v --fail-with-body --max-time 180 "$url/iot/0571/anomalias"
curl -fsS --max-time 180 "$url/iot/0571/resumo" -o "$EVID_DIR/resumo_publicado.json"
curl -fsS --max-time 180 "$url/iot/0571/anomalias" -o "$EVID_DIR/anomalias_publicadas.json"
registrar 28_comparacao_publicacao.txt python3 - "$EVID_DIR" <<'PY'
import json
import sys
from pathlib import Path
p = Path(sys.argv[1])
for local, publicado in [("resumo_0571.json", "resumo_publicado.json"), ("anomalias_0571.json", "anomalias_publicadas.json")]:
    a = json.loads((Path("snapshot") / local).read_text())
    b = json.loads((p / publicado).read_text())
    assert a == b, f"Resultado publicado nao coincide: {local}"
    print(f"OK: {local} coincide integralmente com {publicado} | execucao={a['execucao']}")
PY
printf '%s\n%s\n' "$url/iot/0571/resumo" "$url/health" | tee "$EVID_DIR/29_urls_publicadas.txt"
