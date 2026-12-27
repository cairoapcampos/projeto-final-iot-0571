#!/usr/bin/env bash
# Use: source scripts/ambiente.sh, a partir da raiz do projeto.
set +x
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "Execute: source scripts/ambiente.sh"
    exit 1
fi
if [[ ! -f docker-compose.yml || ! -f pipeline/simulador_iot.py ]]; then
    echo "Entre na pasta projeto-final-iot-0571 antes de iniciar."
    return 1
fi
export RUN_ID="0571-$(date -u +%Y%m%dT%H%M%SZ)-$(python3 -c 'import secrets; print(secrets.token_hex(3))')"
# Reutiliza a credencial apenas nesta sessão, pois ela corresponde ao volume do broker.
if [[ -z "${RABBITMQ_PASSWORD:-}" ]]; then
    export RABBITMQ_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
fi
export EVID_DIR="$PWD/evidencias/$RUN_ID"
mkdir -p "$EVID_DIR"
printf 'Identificacao: aluno-0571\nExecucao: %s\nDiretorio de evidencias: %s\n' "$RUN_ID" "$EVID_DIR"
