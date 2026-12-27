# Verificação do pacote de código

Na preparação deste ZIP, os 16 testes automatizados passaram em Python 3.12
com as dependências fixadas do projeto. Os YAMLs foram lidos pelo PyYAML e
os scripts Bash passaram na verificação sintática.

O ambiente usado para preparar o pacote **não disponibiliza Docker**.
Não foram executados aqui build Docker, RabbitMQ real, deploy Render
ou GitHub Actions. Os testes empregam um canal AMQP simulado para verificar
a ordem commit/ACK/REJECT, além de SQLite temporário e testes
de API e IA. Não substituem a execução integrada no Cloud Shell.
Os JSONs públicos e as evidências não foram fabricados nem incluídos.
