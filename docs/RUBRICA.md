# Checklist do projeto final

Preencher somente após as execuções reais.

| Critério | Peso | Evidência prevista |
|---|---:|---|
| API REST e versionamento | 15 | curl local 200/400, repo público, contrato e PR |
| CI/CD | 10 | logs de duas execuções do mesmo workflow, falha depois sucesso, PR bloqueado/liberado |
| Contêiner e registry | 15 | Dockerfile, Compose, build, history, whoami, UID, tag GHCR, release |
| Pipeline IoT | 20 | logs de publicação, contagem antes/depois, dedup, ACK pós-commit, DLQ |
| Publicação e API | 15 | curl do endpoint Render, JSON e comparação com snapshot |
| Arquitetura e justificativas | 15 | diagrama, PaaS, deploy, dados, batch/streaming, IA, custo e limites |
| Evidências e autenticidade | 10 | aluno-0571, horário, identificador único, logs reais e sem segredos |

## Entrega Moodle

- Link do repo público, link do endpoint de resumo e eventualmente link de health.
- Um único PDF com descrição, diagrama, justificativas e evidências brutas.
- Conferir acesso anônimo ao repositório, package e endpoint antes de enviar.
- Não usar matrícula inteira nem telefone. O enunciado usa "matrícula" e a
  tabela menciona "telefone/celular"; confirmar a divergência no fórum caso
  a docência não tenha definido o identificador. Neste projeto usa-se apenas
  0571, o identificador adotado nos laboratórios anteriores.
- Nenhuma credencial ou dado pessoal real, inclusive no histórico.
- Não rotular teste unitário com mock como execução real do RabbitMQ.
