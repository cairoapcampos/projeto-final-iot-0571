# Roteiro de execução — AgroSensors Cloud | aluno-0571

O pacote é um projeto **novo**, separado dos laboratórios anteriores. Não
substitua nem apague a API antiga. Execute os passos abaixo na ordem.
As saídas serão produzidas pelo seu ambiente, não fornecidas prontas.

## 1. Cloud Shell: importar o código

1. Baixe o ZIP e abra o Google Cloud Shell.
2. No menu do Cloud Shell, escolha Upload e envie o ZIP para a Home.
3. Execute, em um terminal:

```bash
cd ~
ls -l projeto-final-iot-0571.zip
unzip projeto-final-iot-0571.zip
cd projeto-final-iot-0571
ls -la
docker --version
docker compose version
```

Caso já exista uma pasta com esse nome, **não sobrescreva** sua versão:
examine-a e use outro diretório para extrair. Se o Cloud Shell recusar
Docker, não contrate uma VM; procure outra sessão e relate o erro.

## 2. Executar o pipeline e verificar a API local

Mantenha este terminal durante o laboratório e não execute comandos com
`set -x`. A credencial temporária é gerada sem ser exibida. Não crie
`.env` nem use `docker inspect` ou `docker compose config` sem
`--quiet`, pois a configuração expandida pode incluir senhas.

```bash
source scripts/ambiente.sh
bash scripts/executar_pipeline.sh
```

O script executa e grava comando, data UTC e saída sem edição, em
`evidencias/$RUN_ID/`. Ele:

1. Valida Compose e constrói `agrosensors-cloud:0571-v1.0.0`.
2. Inicia o RabbitMQ em rede privada.
3. Treina a IA em Batch.
4. Envia sete mensagens e comprova o estado da fila.
5. Consome, deduplica e isola a inválida, gravando as três camadas.
6. Confirma a fila vazia e uma mensagem em DLQ.
7. Sobe a API, coleta history, whoami, UID, curl 200 e 400.
8. Materializa os dois JSONs reais em `snapshot/`.

O endereço `127.0.0.1:8081` é do Cloud Shell: o próprio terminal acessa
a API do contêiner via porta mapeada. Não use esse endereço no navegador
do seu computador. Nesta etapa **um só terminal é suficiente** porque
o servidor fica em segundo plano com Docker Compose.

Confira:

```bash
ls -lh "$EVID_DIR"
cat snapshot/resumo_0571.json
cat snapshot/anomalias_0571.json
python3 scripts/verificar_snapshot.py
```

O cenário prevê 7 recebidos, 5 válidos, 1 duplicado, 1 inválido. O total
de anomalias vem da execução do modelo. Se ocorrer erro, pare e analise
a mensagem antes de repetir ou avançar. Não modifique resultados para que
passem na validação.

**Nova execução:** permanecendo no mesmo terminal, use novamente
`source scripts/ambiente.sh`; isso troca a identidade da execução e
cria uma pasta de evidências nova, mas conserva a senha temporária.
A sessão é temporária. Se você perder a variável de senha e o broker
persistir, não reinicialize ou apague volumes por conta própria;
primeiro faça download do que produziu e peça orientação. Não use
`docker system prune` nem apague contêineres de outras atividades.

## 3. Criar repositório público e enviar o código

No GitHub, crie um repositório público vazio `projeto-final-iot-0571`,
sem inicializar README/gitignore/licença (eles podem conflitar com
a cópia local). O owner usado neste roteiro é `cairoapcampos`, com
base no repositório do Lab 1. Se for diferente, ajuste a URL e o label
do Dockerfile antes de criar o commit.

No Cloud Shell:

```bash
gh auth status
# Se nao estiver autenticado: gh auth login
gh auth setup-git
git init -b main
git add .
git status --short
git diff --cached --stat
```

Verifique se só foram incluídos os fontes, configurações, documentação
e os dois snapshots simulados, sem .env, banco SQLite, modelo, arquivos
de evidência nem segredos.

```bash
git commit -m "Projeto final AgroSensors Cloud - aluno-0571"
git remote add origin https://github.com/cairoapcampos/projeto-final-iot-0571.git
git push -u origin main
```

Se o GitHub bloquear o envio por permissão de workflow, execute
`gh auth refresh -h github.com -s workflow` e refaça o push.
Não compartilhe código de login, token ou senha. Se pedir identidade
de commit, use o endereço no-reply do seu GitHub, sem expor e-mail
pessoal nos logs entregues. A atividade usa apenas 0571 como identificador.

## 4. CI: criar a barreira e demonstrar falha e correção

Abra a aba Actions do repositório e aguarde a execução inicial verde.
Em Settings > Branches / Rulesets, adicione proteção à branch main:
exigir pull request e o status check `validar-projeto-0571`
(não exigir aprovação de outra pessoa se você trabalha sozinho).
Se disponível, não permita bypass da proteção. Assim a CI não é
apenas informativa: uma falha impede o merge.

No Cloud Shell:

```bash
git switch -c demonstracao-ci-0571
nano tests/test_api.py
```

No teste `test_health_endpoint`, mude apenas o primeiro
`assert resposta.status_code == 200` para `== 201`.
Salve, faça push e abra um PR para main:

```bash
git add tests/test_api.py
git commit -m "Demonstra falha intencional na CI - 0571"
git push -u origin demonstracao-ci-0571
gh pr create --base main --head demonstracao-ci-0571 --title "Validacao da barreira CI 0571" --body "Demonstracao controlada de falha e correcao."
```

No Actions, aguarde status vermelho e registre o PR bloqueado com
data/hora, branch e nome do check (screenshot se possível). O push e
a abertura de PR podem acionar runs diferentes: selecione a falha que
corresponde ao commit da demonstração, preferencialmente ao PR.

```bash
gh run list --workflow ci.yml --branch demonstracao-ci-0571 --limit 10
```

Copie o ID da execução correspondente (substitua ID_DA_FALHA):

```bash
gh run view ID_DA_FALHA --log > "$EVID_DIR/ci_falha_0571.txt"
```

Agora corrija 201 para 200 no mesmo teste, sem mudar a API.

```bash
nano tests/test_api.py
git add tests/test_api.py
git commit -m "Corrige teste de health - 0571"
git push
gh run list --workflow ci.yml --branch demonstracao-ci-0571 --limit 10
```

Aguarde a execução verde do commit corrigido; registre a tela do PR
liberado e salve o log com o ID correto:

```bash
gh run view ID_DO_SUCESSO --log > "$EVID_DIR/ci_sucesso_0571.txt"
```

Faça o merge do PR pelo GitHub depois dos checks verdes. Se a proteção
estiver impedindo o merge apesar dos testes verdes, examine os checks
exigidos; não desative a barreira para forçar o merge.

```bash
git switch main
git pull --ff-only origin main
git status
```

**Se a sessão anterior encerrou:** recupere, apenas para os logs, o
diretório de evidências sem gerar uma nova execução:

```bash
export RUN_ID="$(python3 -c 'import json; print(json.load(open("snapshot/resumo_0571.json"))["execucao"])')"
export EVID_DIR="$PWD/evidencias/$RUN_ID"
mkdir -p "$EVID_DIR"
```

## 5. Publicar imagem no GitHub Container Registry (GHCR)

Confirme os dois snapshots e tagueie o commit aprovado:

```bash
python3 scripts/verificar_snapshot.py
git tag -a v1.0.0 -m "Release AgroSensors 0571 v1.0.0"
git push origin v1.0.0
```

O workflow executará os testes novamente e apenas depois fará build
e push da imagem:

```text
ghcr.io/cairoapcampos/projeto-final-iot-0571:0571-v1.0.0
```

No GitHub, confira a execução da tag. Em Packages, abra o pacote e
ajuste para visibilidade **public**, caso tenha sido criado privado.
Não coloque token no Dockerfile, em URL ou em captura. A autenticação
do workflow é feita pelo GITHUB_TOKEN gerenciado pelo próprio GitHub.

```bash
gh run list --workflow ci.yml --limit 10
gh run view ID_DA_RELEASE --log > "$EVID_DIR/ci_registry_0571.txt"
```

Registre também uma captura do package com tag e digest/versão visíveis.
Use apenas tags novas para futuras execuções publicadas; não sobrescreva
uma tag de release.

## 6. Render: disponibilizar resultado público

No Render, crie um novo **Web Service** com a opção **Existing Image**
(a interface pode mudar). Use a imagem pública do GHCR:

```text
ghcr.io/cairoapcampos/projeto-final-iot-0571:0571-v1.0.0
```

- Nome sugerido: `agrosensors-cloud-0571`. O domínio exato depende da disponibilidade.
- Plano: **Free**. Não escolha instância paga, disco pago ou banco pago.
- Health check: `/health`, se o campo estiver disponível.
- Não configure credenciais, nem variáveis secretas, nem RabbitMQ no Render:
  os resultados já estão na imagem. A API usa a porta PORT do ambiente.

Aguarde o deploy. Abra as três rotas usando o domínio real do serviço:
`/health`, `/iot/0571/resumo` e `/iot/0571/anomalias`.

Se Render Free estiver indisponível, solicitar cobrança ou não conseguir
pull da imagem pública, pare e informe o erro. Não ative um plano pago.
A API publicada apresenta o resultado de uma execução real, não um
pipeline IoT permanentemente ativo. O plano gratuito pode entrar em repouso.

No Cloud Shell, substitua pelo domínio realmente atribuído:

```bash
bash scripts/verificar_publicacao.sh https://SEU-SERVICO.onrender.com
```

Esse script compara o JSON público com os snapshots reais, além de
registrar as saídas brutas do curl e data UTC.

## 7. Reunir evidências e preparar o PDF

```bash
bash scripts/reunir_evidencias.sh
ls -lh "$EVID_DIR/EVIDENCIAS_COMPLETAS_0571.txt"
```

Antes do download, revise os logs para identificar segredos e dados
pessoais; não envie arquivos com credenciais. Nunca "corrija" status
ou logs manualmente. Se houver segredo, revogue, investigue e
reexecute de modo seguro.

Use o menu Download do Cloud Shell para transferir
`evidencias/<RUN_ID>/EVIDENCIAS_COMPLETAS_0571.txt`.
Envie esse TXT, os links reais e, se houver, capturas de CI/PR/registry
para que possamos produzir o relatório PDF. A evidência bruta fica
como apêndice, não é substituída por uma descrição.

Estrutura do PDF:
1. Objetivo e cenário da solução.
2. Diagrama e fluxo da arquitetura.
3. Justificativas técnicas e estimativa de custo.
4. Implementação, testes, segurança e limites.
5. Resultados efetivamente obtidos e links.
6. Apêndice com evidências integrais na ordem de execução.

## 8. Encerrar os recursos de laboratório após concluir

Somente após exportar os resultados e salvar as evidências:

```bash
docker compose stop
```

Os volumes são mantidos. Não remova o endpoint Render nem o repositório
até a avaliação da docência. Confirme novamente em janela anônima o
repo e o endpoint público antes de enviar.

No Moodle, cole o link do repo e a URL do endpoint de resumo; anexe
um PDF com evidências reais e o diagrama. Não utilize matrícula inteira
nem dados pessoais reais.
