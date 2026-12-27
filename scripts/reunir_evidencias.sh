#!/usr/bin/env bash
set -euo pipefail
RUN_ID="$(python3 -c 'import json; print(json.load(open("snapshot/resumo_0571.json"))["execucao"])')"
[[ "$RUN_ID" =~ ^[A-Za-z0-9_-]+$ ]] || exit 1
dir="$PWD/evidencias/$RUN_ID"
dest="$dir/EVIDENCIAS_COMPLETAS_0571.txt"
# Não altera nenhuma saída original. Insere apenas separadores externos.
for f in 00_ambiente 01_build 02_broker 03_broker_pronto 04_treinamento_batch 05_ingestao 06_filas_antes 07_processamento 08_filas_depois 09_api_compose 10_compose_ps 11_docker_history 12_whoami 13_uid_processo 14_curl_health_200 15_curl_validacao_200 16_curl_validacao_400 17_curl_resumo_local 18_curl_anomalias_local 19_validacao_snapshot ci_falha_0571 ci_sucesso_0571 ci_registry_0571 25_publicado_health 26_publicado_resumo 27_publicado_anomalias 28_comparacao_publicacao 29_urls_publicadas; do
    [[ -s "$dir/$f.txt" ]] || { echo "Evidencia ausente ou vazia: $f.txt"; exit 1; }
done
{
    printf 'AGROSENSORS CLOUD | aluno-0571 | %s\n' "$RUN_ID"
    for f in "$dir"/[0-9][0-9]_*.txt "$dir"/ci_falha_0571.txt "$dir"/ci_sucesso_0571.txt "$dir"/ci_registry_0571.txt; do
        [[ -f "$f" ]] || continue
        printf '\n========== %s ==========\n' "$(basename "$f")"
        cat "$f"
        printf '\n'
    done
} > "$dest"
echo "Arquivo reunido: $dest"
