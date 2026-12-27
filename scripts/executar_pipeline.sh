#!/usr/bin/env bash
set +x
set -euo pipefail
: "${RUN_ID:?Execute source scripts/ambiente.sh}"
: "${RABBITMQ_PASSWORD:?Execute source scripts/ambiente.sh}"
: "${EVID_DIR:?Execute source scripts/ambiente.sh}"
[[ -f docker-compose.yml ]] || { echo "Execute na raiz do projeto."; exit 1; }
[[ ! -e "$EVID_DIR/00_ambiente.txt" ]] || { echo "Ja existem evidencias desta execucao. Inicie outra com source scripts/ambiente.sh."; exit 1; }
mkdir -p "$EVID_DIR"
imagem=agrosensors-cloud:0571-v1.0.0
api=agrosensors-api-0571
url=http://127.0.0.1:8081
fila="telemetria-0571-$RUN_ID"
dlq="dlq-0571-$RUN_ID"

registrar() {
    local arquivo="$1"; shift
    {
        printf '\nData UTC: %s\nIdentificacao: aluno-0571 | Execucao: %s\n' "$(date -u +%FT%TZ)" "$RUN_ID"
        printf '$'; printf ' %q' "$@"; printf '\n'
        "$@"
    } 2>&1 | tee "$EVID_DIR/$arquivo"
}

{
    date -u +%FT%TZ
    printf 'aluno-0571 | %s | %s | %s\n' "$RUN_ID" "$imagem" "$api"
    docker --version
    docker compose version
    docker compose --profile tarefas config --quiet
    docker compose --profile tarefas config --services
    docker compose --profile tarefas config --images
} 2>&1 | tee "$EVID_DIR/00_ambiente.txt"

registrar 01_build.txt docker compose build api
registrar 02_broker.txt docker compose up -d --wait rabbitmq
registrar 03_broker_pronto.txt docker compose exec -T rabbitmq rabbitmqctl await_startup
registrar 04_treinamento_batch.txt docker compose run --rm --no-deps -T consumidor python -m ia.treinamento
registrar 05_ingestao.txt docker compose run --rm --no-deps -T simulador
registrar 06_filas_antes.txt docker compose exec -T rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged messages
awk -v q="$fila" '$1==q && $2==7 && $3==0 && $4==7 {ok=1} END {exit !ok}' "$EVID_DIR/06_filas_antes.txt"
registrar 07_processamento.txt docker compose run --rm --no-deps -T consumidor
registrar 08_filas_depois.txt docker compose exec -T rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged messages
awk -v f="$fila" -v d="$dlq" '$1==f && $4==0 {a=1} $1==d && $2==1 && $4==1 {b=1} END {exit !(a && b)}' "$EVID_DIR/08_filas_depois.txt"
registrar 09_api_compose.txt docker compose up -d --no-deps --force-recreate api
for i in $(seq 1 60); do
    if curl -fsS --max-time 3 "$url/health" >/dev/null 2>&1; then break; fi
    sleep 2
done
registrar 10_compose_ps.txt docker compose ps
registrar 11_docker_history.txt docker history --no-trunc "$imagem"
registrar 12_whoami.txt docker exec "$api" whoami
grep -qx appuser "$EVID_DIR/12_whoami.txt"
registrar 13_uid_processo.txt docker exec "$api" grep '^Uid:' /proc/1/status
# curl -v envia cabeçalhos e status para stderr, e o corpo para stdout.
registrar 14_curl_health_200.txt curl -v --max-time 20 -w '\nHTTP_CODE=%{http_code}\n' "$url/health"
grep -qx 'HTTP_CODE=200' "$EVID_DIR/14_curl_health_200.txt"
instante="$(date -u +%FT%TZ)"
evento="{\"event_id\":\"05710571-0571-4571-8571-057105710571\",\"device_id\":\"sensor-0571\",\"timestamp\":\"$instante\",\"temperatura_c\":25,\"umidade_pct\":65}"
invalido="{\"event_id\":\"05710571-0571-4571-8571-057105710571\",\"device_id\":\"sensor-0571\",\"timestamp\":\"$instante\",\"umidade_pct\":65}"
registrar 15_curl_validacao_200.txt curl -v --max-time 20 -w '\nHTTP_CODE=%{http_code}\n' -H 'Content-Type: application/json' -d "$evento" "$url/iot/eventos/validar"
grep -qx 'HTTP_CODE=200' "$EVID_DIR/15_curl_validacao_200.txt"
registrar 16_curl_validacao_400.txt curl -v --max-time 20 -w '\nHTTP_CODE=%{http_code}\n' -H 'Content-Type: application/json' -d "$invalido" "$url/iot/eventos/validar"
grep -qx 'HTTP_CODE=400' "$EVID_DIR/16_curl_validacao_400.txt"
registrar 17_curl_resumo_local.txt curl -v --fail-with-body --max-time 20 "$url/iot/0571/resumo"
registrar 18_curl_anomalias_local.txt curl -v --fail-with-body --max-time 20 "$url/iot/0571/anomalias"
# Extrai apenas os dois resultados derivados da execução (sem DB, senhas ou modelos).
docker compose exec -T api cat "/app/dados/$RUN_ID/resumo_0571.json" > snapshot/resumo_0571.json
docker compose exec -T api cat "/app/dados/$RUN_ID/anomalias_0571.json" > snapshot/anomalias_0571.json
registrar 19_validacao_snapshot.txt python3 scripts/verificar_snapshot.py
printf '\nExecucao completa. Evidencias: %s\n' "$EVID_DIR"
