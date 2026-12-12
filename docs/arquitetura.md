# Arquitetura

Como o sistema se organiza: componentes, contêineres, interfaces, protocolos e fluxo de dados. O contrato da API
(rotas e payloads) fica em [`api.md`](api.md) e o esquema dos bancos em [`banco.md`](banco.md). A fase atual está em
[`estado.md`](estado.md).

> **Situação:** *testado* ponta a ponta no Compose (Fases 2 e 3, 2026-12-03). Dois controladores simulam portas,
> presença, temperatura e alertas, guardam tudo no SQLite e enviam com o HTTPie; a API confere a chave e grava no
> PostgreSQL. Com a API derrubada e religada, nada se perde nem se duplica. Desde a Fase 4 (2026-12-04), todas as
> rotas de [`api.md`](api.md) estão testadas: consultas, cadastro, resolução de alertas e relatórios. Desde
> 2026-12-08, também testados ponta a ponta, com e sem TLS: o painel de leitura (quinto contêiner), o estado do hub
> e da pulseira, o envio em lote, o reconhecimento e o atendimento com auditoria, as chaves por dispositivo e o
> expurgo da fila. Desde 2026-12-12, também o contêiner `expurgo` (o sexto: retenção agendada das leituras) e o
> 429 depois de chaves erradas demais. A figura do relatório é exportada do diagrama abaixo.

## Visão geral

```mermaid
flowchart TB
    usuario(["usuário<br/>(HTTPie, Postman, navegador)"])
    subgraph compose["Docker Compose: rede interna, serviços acessados pelo nome"]
        subgraph c101["contêiner controlador-101"]
            direction TB
            sim1["simulação do hub<br/>(Faker)"] --> sq1[("SQLite<br/>(volume próprio)")] --> env1["envio dos pendentes<br/>(HTTPie)"]
        end
        subgraph c102["contêiner controlador-102"]
            direction TB
            sim2["simulação do hub<br/>(Faker)"] --> sq2[("SQLite<br/>(volume próprio)")] --> env2["envio dos pendentes<br/>(HTTPie)"]
        end
        subgraph capi["contêiner api"]
            api["API REST: Flask + gunicorn<br/>X-API-Key com papéis"]
        end
        subgraph cpainel["contêiner painel"]
            painel["painel de leitura<br/>Flask, chave de consulta"]
        end
        subgraph cexp["contêiner expurgo"]
            expurgo["flask expurgar<br/>a cada 24 h (padrão)"]
        end
        subgraph cdb["contêiner db"]
            pg[("PostgreSQL 17<br/>(volume próprio)")]
        end
    end
    env1 -- "HTTP/JSON, api:5000<br/>alertas, estados, lote de leituras" --> capi
    env2 -- "HTTP/JSON, api:5000" --> capi
    cpainel -- "HTTP/JSON, api:5000<br/>só GET" --> capi
    usuario -- "HTTP/JSON<br/>127.0.0.1:5000" --> capi
    usuario -- "navegador<br/>127.0.0.1:5002" --> cpainel
    capi -- "TCP 5432<br/>(psycopg 3)" --> cdb
    cexp -- "TCP 5432<br/>DELETE das leituras antigas" --> cdb
```

Volumes: `dados_controlador_101`, `dados_controlador_102` e `dados_postgres`. Portas no host, só em `127.0.0.1`: a API
em 5000, o painel em 5002 e o PostgreSQL em 5433 (para os testes de integração). Os controladores não publicam
porta: só falam com a API, pela rede interna. Os controladores usam a chave do papel controlador; o painel, a de
consulta; o usuário, a de administração ou a de consulta ([`api.md`](api.md#autenticação)). Com o
`docker-compose.tls.yml`, as setas para a API passam a ser HTTPS ([TLS](#tls-opcional)).

### Princípios

1. **Cliente-servidor em três camadas** (aulas 4.1 e 7.1): o controlador é o cliente, a API concentra as regras e o
   PostgreSQL guarda os dados.
2. **Um banco por serviço** (aula 7.1, onde o banco compartilhado é "não recomendado"): o SQLite é só do
   controlador e o PostgreSQL é só da API. Nenhum serviço lê o banco do outro; tudo passa pela API.
3. **Contrato explícito:** [`api.md`](api.md) é a fonte única das rotas e dos payloads.
4. **Camadas na API** (aula 8.1): rotas (HTTP/JSON) → validação → DAO (SQL) → conexão.
5. **Entrega pelo menos uma vez, com servidor idempotente:** o controlador reenvia até ter confirmação, e o servidor
   reconhece o que já recebeu, para não duplicar.

## Componentes

| Componente | Contêiner | Imagem | Responsabilidade | Dados |
|---|---|---|---|---|
| Controlador simulado | `controlador` (dois, um por quarto: D9) | construída de `controlador/` (`python:3.12-slim` + HTTPie) | simular o hub do quarto: gerar leituras e alertas, guardar no SQLite, enviar os pendentes com HTTPie | SQLite em volume próprio |
| API | `api` | construída de `api/` (`python:3.12-slim` + gunicorn) | autenticar (API Key), validar, gravar e consultar | nenhum (sem estado) |
| Painel de leitura | `painel` | construída de `painel/` (`python:3.12-slim` + gunicorn) | uma página com os alertas em aberto, o estado dos hubs e das pulseiras, a temperatura e os últimos alertas; cliente da API com a chave de consulta | nenhum |
| Expurgo agendado | `expurgo` | a mesma da API (`api/`), com outro comando | a cada `INTERVALO_EXPURGO_HORAS` (24 no Compose), roda `flask expurgar`: apaga as leituras mais antigas que `RETENCAO_LEITURAS_DIAS` | nenhum |
| Banco da aplicação | `db` | `postgres:17-alpine` (imagem oficial) | persistência relacional; estrutura criada por `sql/` no primeiro start (`/docker-entrypoint-initdb.d`) | volume próprio |

## Interfaces e protocolos

| De → para | Protocolo | Endereço | Autenticação | Formato |
|---|---|---|---|---|
| controlador → api | HTTP/1.1 sobre TCP, na rede do Compose | `http://api:5000` | cabeçalho `X-API-Key`, chave do papel controlador (só envia) | JSON |
| host → api (demonstração, consultas) | HTTP/1.1 | `http://127.0.0.1:5000` | cabeçalho `X-API-Key`, chave de administração ou de consulta | JSON |
| painel → api | HTTP/1.1, na rede do Compose | `http://api:5000` | cabeçalho `X-API-Key`, chave de consulta (só GET) | JSON |
| host → painel | HTTP/1.1 (navegador) | `http://127.0.0.1:5002` | nenhuma (só na própria máquina) | HTML |
| api → db | protocolo do PostgreSQL sobre TCP | `db:5432` | usuário e senha do `.env` | SQL parametrizado |
| expurgo → db | protocolo do PostgreSQL sobre TCP | `db:5432` | usuário e senha do `.env` | SQL parametrizado |
| host → db (testes de integração) | protocolo do PostgreSQL | `127.0.0.1:5433` | usuário e senha do `.env` | SQL |
| controlador → SQLite | arquivo local, biblioteca `sqlite3` | `/data/…` no volume | — | SQL parametrizado |

`GET /saude` é a única rota sem chave: serve ao `healthcheck` do Compose e não devolve dados.

## Fluxo do controlador: armazenamento local e transmissão

Cada controlador é o hub de um quarto (`controlador-101` e `controlador-102` no Compose). Código em
`controlador/hub/`.

1. **Gerar** (`simulacao.py`). A cada rodada (`INTERVALO`, 10 s), um passo da simulação do quarto:
   - **temperatura**: uma leitura por rodada, em passeio aleatório (19 a 26 °C), como `simulador.py` da central do
     projeto;
   - **portas** (`aberta`/`fechada`) e **presença** (`detectada`/`livre`): uma leitura a cada mudança de estado, com
     o instante da mudança;
   - **alertas**:
     - de temperatura, com histerese: abre em 25,5 °C e resolve em 25,0 °C;
     - sorteados, cerca de 6 por hora: queda, ajuda, banheiro prolongado, inatividade, saída noturna, bateria baixa,
       pulseira offline;
     - desfecho de queda e ajuda: 30% são cancelados pelo residente ("estou bem"); o resto fica ativo para um
       cuidador atender pela API;
     - os demais são resolvidos pelo próprio hub em 1 a 5 min.

   - **estado dos dispositivos**: o hub informa que está online ao começar; a pulseira manda um resumo a cada 5 min
     (bateria, sinal, atividade), fica offline durante um alerta `pulseira_offline` e volta com um resumo novo.

   O Faker sorteia tudo e gera os detalhes de cada alerta, como objeto no formato do protocolo do projeto (queda:
   `{"a2": 7.88, "prob": 0.97}`). Num banco novo, o controlador primeiro gera `HISTORICO_HORAS` (1 h no Compose) de
   **histórico fictício** com a mesma simulação, em passos de 1 min.
2. **Guardar** (`banco_local.py`). Leituras e alertas do passo entram no SQLite numa transação, como `pendente`:
   - cada leitura ganha um **UUID** (`id_origem`);
   - cada alerta tem o id do hub (`<pulseira>-<n>` ou `<tipo>-<instante>`);
   - um alerta que muda de estado volta a `pendente`;
   - do estado dos dispositivos só o mais recente importa: um novo tira da fila os pendentes mais antigos;
   - a numeração dos alertas fica em `hub.seq_alertas`, que o expurgo (passo 6) não apaga.

   A partir daqui o dado sobrevive a uma queda da API ou do próprio contêiner: o arquivo está em volume.
3. **Enviar** (`envio.py`). Até 50 pendentes por rodada: **primeiro os alertas**, depois os estados dos
   dispositivos, um por requisição, e por fim as leituras, **todas numa requisição** (`POST /leituras/lote`;
   `ENVIO_EM_LOTE=0` volta a uma por requisição). Sempre com o HTTPie como subprocesso, sem shell:
   ```
   http --ignore-stdin --check-status --timeout=5 --print=hb POST http://api:5000/alertas X-API-Key:<chave> id_origem=a1b2c3-7 site=… quarto=… tipo=queda estado=ativo inicio=… id_pulseira=a1b2c3 'detalhe:={"a2": 7.88, "prob": 0.97}'
   http --ignore-stdin --check-status --timeout=5 --print=hb POST http://api:5000/estados/pulseira X-API-Key:<chave> id_pulseira=a1b2c3 bateria_mv:=3900 rssi:=-61 atividade:=0.12 estado=online ocorrido_em=…
   http --ignore-stdin --check-status --timeout=5 --print=hb POST http://api:5000/leituras/lote X-API-Key:<chave> 'leituras:=[{"id_origem": "<uuid>", "site": "butanta", …, "valor": 23.5}, …]'
   ```
   Com TLS, cada comando leva também `--verify=<certificado da autoridade>` e o endereço `https://api:5000`.
4. **Decidir pelo resultado:** o código de saída do HTTPie (com `--check-status`) e a linha de status da resposta
   (`--print=hb`).

   | Saída | Significa | O que o controlador faz |
   |---|---|---|
   | 0 | 2xx | marca como `enviada` (data e código) |
   | 4 | 4xx | 401/403: chave errada, um erro de configuração e não do dado; mantém pendente. 429: muitas chaves erradas vindas do mesmo IP, a API pede para esperar; mantém pendente, como no 5xx. Outros 4xx (400, 404, 409): marca como **`rejeitada`**, com a mensagem `{"erro"}` guardada, e não reenvia |
   | 5, 2, 1 | 5xx, tempo esgotado, erro de rede | mantém pendente |

   Na primeira falha, a rodada para. O envio inteiro **espera** 10, 20, 40… até 300 s antes de tentar de novo: a falha
   é da API, não do item, então a espera vale para todos e a ordem se mantém. O primeiro envio que funciona zera a
   espera.

   No **lote**, a resposta 200 traz o resultado de cada leitura, e cada uma é anotada com o seu (2xx enviada, 4xx
   rejeitada, 429 ou sem resultado continua pendente). Se o lote inteiro for recusado por um 4xx que não é da chave (por
   exemplo, corpo grande demais), as leituras vão uma por uma, para nenhuma ser rejeitada pelo erro do lote. API
   fora do ar: todas continuam pendentes, com a espera.
5. **Deduplicar no servidor.** A leitura tem `id_origem` único no PostgreSQL, e o alerta é único por
   (`quarto`, `id_origem`). O reenvio de algo já gravado (confirmação perdida) devolve 200 sem duplicar, e o alerta
   reenviado com outro estado é atualizado (upsert).
6. **Expurgar a fila** (`banco_local.expurgar`). Uma vez por hora sai do SQLite o que já foi resolvido há mais de
   `RETENCAO_FILA_DIAS` (7 no Compose): leituras e estados enviados ou rejeitados, alertas encerrados (um alerta
   ativo fica, porque o encerramento atualiza a mesma linha). O PostgreSQL guarda tudo, com a própria retenção
   (`RETENCAO_LEITURAS_DIAS`, 90 no Compose, aplicada pela API na partida e, depois, pelo contêiner `expurgo` a
   cada `INTERVALO_EXPURGO_HORAS`).

## Ordem de subida

`db` (healthcheck `pg_isready`) → `api` (healthcheck `GET /saude`, por `verificar_saude.py`) → `controlador-101`,
`controlador-102`, `painel` e `expurgo`, com `depends_on` condicionado à saúde. Mesmo assim, os controladores toleram a API fora
do ar (passo 4), porque ela pode cair depois de subir; o painel mostra "A API não respondeu" e tenta de novo na
próxima atualização.

## TLS (opcional)

Para quando a API sair da máquina. `python gerar_certificados.py` cria em `certs/` (fora do git) uma autoridade
certificadora local e o certificado da API, assinado por ela, válido para `api`, `localhost` e `127.0.0.1`.
`python subir.py --tls` sobe com o `docker-compose.tls.yml`, que:
- passa o certificado ao gunicorn da API (`TLS_CERTIFICADO`, `TLS_CHAVE`), que então só fala HTTPS;
- dá aos controladores e ao painel o endereço `https://api:5000` e o certificado da autoridade (`API_CA`), com o qual
  eles conferem o da API (o HTTPie com `--verify`, o painel com `ssl.create_default_context`).

No host: `uv run http --verify=certs/ca.pem https://127.0.0.1:5000/saude` (no ambiente do pip, sem o `uv run`) e `python testar_postman.py --tls`. Um
cliente sem a autoridade local é recusado (`CERTIFICATE_VERIFY_FAILED`), e HTTP puro não conecta.

## Ligação com o projeto integrativo

| Projeto integrativo | Este trabalho |
|---|---|
| hub do quarto: ESP32-S3 com firmware em C | controlador simulado: Python em contêiner |
| MQTT → Mosquitto, tópicos `idoso/<site>/<quarto>/<assunto>` | HTTP REST → API Flask, com `site` e `quarto` no payload |
| outbox do cliente MQTT no hub | outbox no SQLite do controlador |
| InfluxDB + Grafana para séries; PostgreSQL planejado como "banco relacional da central" | PostgreSQL: esta API é um protótipo desse banco |
| sensores MC-38 (porta), HC-SR501 (presença), LM35DZ (temperatura); estados `aberta`/`fechada`, `detectada`/`livre`; tipos de alerta do `protocolo.md` | os mesmos valores |
| `detalhe` do alerta como objeto (`{"a2", "prob"}` na queda…) | o mesmo objeto, guardado em `JSONB` |
| tópicos `status` (hub) e `pulseira/<id>` (bateria, sinal, atividade), séries no InfluxDB | `POST /estados/hub` e `/estados/pulseira`; o PostgreSQL guarda só o último estado |
| painel do Grafana | painel de leitura em Flask, cliente da API com a chave de consulta |
