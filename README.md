# AgroSensors Cloud — projeto final 0571

Protótipo acadêmico ponta a ponta para monitoramento de temperatura e umidade
simuladas e detecção de anomalias por IA. Não envolve pessoas, sensores reais,
credenciais publicadas nem serviços pagos obrigatórios.

**Comece por [GUIA_EXECUCAO.md](GUIA_EXECUCAO.md).**
Arquitetura: [docs/ARQUITETURA.md](docs/ARQUITETURA.md).
Checklist de avaliação: [docs/RUBRICA.md](docs/RUBRICA.md).

## Organização

| Componente | Função |
|---|---|
| `pipeline/simulador_iot.py` | Cinco eventos distintos, uma duplicata e um inválido |
| `pipeline/consumidor.py` | Consumo AMQP e confirmação manual |
| `pipeline/armazenamento.py` | Transação SQLite, unicidade e camadas Bronze/Silver/Gold |
| `ia/treinamento.py` | Treinamento batch, 500 observações sintéticas |
| `ia/inferencia.py` | Inferência de anomalias por evento com Isolation Forest |
| `api/app.py` | API Flask stateless |
| `tests/` | Testes API, processamento e IA |
| `Dockerfile`, `docker-compose.yml` | Imagem sem root e integração em contêineres |
| `.github/workflows/ci.yml` | Testes, validação Compose e release para GHCR |
| `snapshot/` | Dois JSONs produzidos pela execução real; inicialmente ausentes |
| `scripts/` | Execução, validação e coleta de evidências reais |

## Contrato REST

| Método | Rota | Resultado |
|---|---|---|
| GET | `/health` | 200, status e aluno_id |
| POST | `/iot/eventos/validar` | 200 se válido; 400 se inválido; 413 se exceder limite |
| GET | `/iot/0571/resumo` | 200 com resumo; 503 se sem resultado |
| GET | `/iot/0571/anomalias` | 200 com anomalias; 503 se sem resultado |

A rota de validação **não** envia mensagens nem altera dados. O simulador é o
produtor de mensagens. Não há sessão de usuário, contadores em memória ou dados
pessoais. Os resultados vêm de arquivos persistidos.

## Resultado previsto pela configuração do cenário

São sete publicações, das quais cinco eventos únicos válidos, uma duplicata
e um inválido. Bronze registra sete entregas distintas (identidade física);
Silver registra cinco eventos deduplicados; Gold registra cinco inferências.
A fila principal deve terminar vazia e a DLQ deve conter um evento inválido.
O número de anomalias é determinado pelo modelo na execução; não é fixado
por uma regra escrita no resumo.

## Execução rápida no Google Cloud Shell

```bash
source scripts/ambiente.sh
bash scripts/executar_pipeline.sh
```

O guia detalha GitHub Actions, branches, registry, Render e evidências.
A API local fica em `http://127.0.0.1:8081` no **próprio Cloud Shell**;
ela ainda não é um serviço público. A URL pública virá do Render.

## Limites do protótipo

A hospedagem pública é do **resultado materializado de uma execução real**
e não de um broker ou pipeline continuamente disponível na internet.
O processamento e o armazenamento acontecem no Cloud Shell com Compose;
a mesma definição de imagem é publicada com os JSONs resultantes.
A arquitetura representa um protótipo híbrido de execução temporária e
publicação em nuvem. Não afirmar que há coleta contínua, armazenamento
distribuído, processamento exatamente uma vez ponta a ponta ou modelo
validado para uso agrícola real. Não inclua saídas simuladas como evidências.

## Licença de uso acadêmico

Código de demonstração para estudo, revisão e adaptação pelo aluno.

## Proteção da branch principal

A branch main exige Pull Request e aprovação dos testes automatizados pelo check validar-projeto-0571 antes do merge.
