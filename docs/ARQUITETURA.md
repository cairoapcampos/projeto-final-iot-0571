# Arquitetura proposta e justificativas

```mermaid
flowchart TD
 subgraph CS["Google Cloud Shell — ambiente de laboratório temporário"]
   SIM["Simulador IoT sensor-0571"] --> MQ["RabbitMQ — fila telemetria"]
   MQ --> C["Consumidor: validação e idempotência"]
   C --> B["Bronze — mensagens brutas"]
   C --> S["Silver — eventos únicos válidos"]
   C --> DLQ["DLQ — evento inválido"]
   S --> I["Inferência Isolation Forest"]
   T["500 amostras sintéticas / Batch"] --> M["Modelo treinado"]
   M --> I
   I --> G["Gold — inferências e resumo"]
   B -. "transação SQLite" .-> S
   G --> J["Snapshots JSON"]
   J --> A["Flask local / Compose"]
 end
 subgraph CD["Versionamento e publicação"]
   J --> GH["GitHub — fontes e snapshots"]
   GH --> CI["GitHub Actions — testes"]
   CI --> REG["GHCR — imagem versionada"]
   REG --> R["Render Free — API HTTPS"]
   R --> U["Consulta do resumo e anomalias"]
 end
```

## Decisões

- **Modelo de serviço**: Cloud Shell é um ambiente gerenciado de
  desenvolvimento; Render é PaaS de contêiner, reduzindo administração de
  infraestrutura. GitHub Actions fornece CI gerenciada e GHCR armazena imagens.
  A aplicação roda em Docker; não se contrata VM permanente.
- **Deploy**: Compose integra serviços em rede privada durante a execução.
  A imagem da aplicação usa Python slim, cache de dependências, usuário não
  root e tag explícita. CI barra releases quebradas. Após o merge, uma tag
  libera a imagem com os dados reais processados. Deploy manual no Render a
  partir da tag; não afirmar deploy automático.
- **Mensageria e streaming**: RabbitMQ desacopla produtor e consumidor. O
  produtor pede confirmação de publicação e as mensagens são persistentes.
  O consumidor processa uma mensagem por vez, valida, persiste em transação
  e só então envia ACK. Duplicatas são rastreadas por event_id único e
  inválidos ficam isolados em DLQ via REJECT sem reentrada.
- **Armazenamento**: SQLite usa transações e restrições de unicidade sem
  servidor separado. Serve para a pequena execução acadêmica. Bronze,
  Silver e Gold são tabelas lógicas do mesmo banco persistido em volume
  Docker, não um data lake distribuído. Bronze retém a entrada bruta;
  Silver normaliza UUID, fuso horário e números e rejeita falta de campo
  ou faixas impossíveis; Gold associa classe e score de anomalia.
- **Batch**: treinamento prévio com 500 amostras sintéticas, geração do
  modelo versionado; consolidação/exportação do resumo após consumir os
  eventos. **Streaming**: validação, deduplicação e classificação
  individual sob demanda, consumindo a fila. É uma execução finita
  simulada da lógica de streaming, não um serviço sempre ativo.
- **IA**: Isolation Forest aprende padrões das duas variáveis e identifica
  observações incomuns sem rótulos; treinamento com seed fixa e dados
  simulados, separados das leituras do cenário. Score negativo representa
  anomalia; quantidade decorre da inferência. Não é previsão de atraso,
  laudo agrícola nem medida comprovada de acurácia no mundo real.
- **API stateless**: validação independente, resultados externos ao estado
  do processo, GET com JSON e 400 para requisições inválidas. O deploy
  público incorpora os dois snapshots reais à imagem somente leitura.
  É consistente entre réplicas da mesma versão, mas novas leituras exigem
  novo processamento, snapshot, tag e publicação.
- **Segurança e privacidade**: usuário não root, broker não exposto, senha
  aleatória apenas em variável local, sem arquivos .env ou chaves, dados
  sintéticos, log bruto revisado antes da entrega. Não exponha configurações
  expandidas do Compose ou inspeções com variáveis de ambiente.
- **Custo**: meta R$ 0,00/mês para o protótipo, condicionada às franquias
  gratuitas disponíveis de Cloud Shell, GitHub (repositório público,
  Actions e pacote público) e Render Free. Não ativar qualquer recurso
  cobrado. Render pode entrar em repouso e demorar a responder, e o
  ambiente de laboratório não tem disponibilidade 24/7. Confirmar o
  plano gratuito na criação e não avançar se for exigido pagamento.
  Não representa o custo de uma implantação de produção.

## Consistência

A entrega AMQP é pelo menos uma vez; banco e broker não formam uma única
transação distribuída. O índice único de event_id impede que novas entregas
vinculadas ao mesmo evento gerem nova linha Silver/Gold. A identidade
message_id também evita duplicação da entrada Bronze em redelivery de
uma mesma mensagem física. A resposta de confirmação ao broker ocorre
depois do commit. Não há garantia de exatamente uma vez em todo o sistema.

## Evolução futura (não implementada)

Para ingestão contínua, hospedar broker/consumidor de forma durável, banco
gerenciado e armazenamento de objetos; automatizar publicação e renovar
o treinamento a partir de dados autorizados; acrescentar alertas,
monitoramento, retenção e controle de acesso. Isso pode gerar custos e
não faz parte desta entrega de demonstração.
