# Arquitetura

Como o sistema se organiza: componentes, contêineres, interfaces, protocolos e fluxo de dados. O contrato da API
(rotas e payloads) fica em [`api.md`](api.md) e o esquema dos bancos em [`banco.md`](banco.md). A fase atual está em
[`estado.md`](estado.md).

> **Situação:** o caminho das leituras está *testado* ponta a ponta no Compose (Fase 2, 2026-12-03): controlador →
> HTTPie → API com chave → PostgreSQL, com a API derrubada e religada no meio. Ainda *decididos, não implementados*:
> a simulação completa (portas, presença, alertas), o backoff entre tentativas, o segundo controlador e as rotas de
> consulta e cadastro ([`api.md`](api.md) tem a situação de cada rota).

## Visão geral

```
                              rede do Docker Compose
  ┌──────────────────────────────┐                      ┌──────────────────────────────┐                ┌───────────────────────┐
  │ controlador  (hub simulado)  │   HTTP/JSON          │ api  (Flask + gunicorn)      │  protocolo do  │ db  (PostgreSQL)      │
  │                              │   HTTPie em          │                              │  PostgreSQL    │                       │
  │  gerador (Faker + simulação) │   subprocesso        │  before_request: X-API-Key   │  (TCP 5432)    │  esquema: sql/        │
  │        │                     │ ──────────────────►  │  rotas → validação → DAO     │ ─────────────► │  ILPI, quartos,       │
  │        ▼                     │   POST /leituras     │        → pool psycopg 3      │                │  sensores, eventos,   │
  │  SQLite /data (outbox)       │   POST /alertas      │                              │                │  alertas, ...         │
  │        │                     │   X-API-Key: …       │  GET /saude (público)        │                │                       │
  │        ▼                     │                      │  GET consultas e relatórios  │                │                       │
  │  envio: pendentes → HTTPie   │                      │                              │                │                       │
  └──────────────────────────────┘                      └──────────────────────────────┘                └───────────────────────┘
     volume: dados do controlador                          host: 127.0.0.1:5000                            host: 127.0.0.1:5433
                                                                       ▲                                   volume: dados do banco
                                                                       │ HTTPie no host (consultas, demonstração)
```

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
| Banco da aplicação | `db` | `postgres:17-alpine` (imagem oficial) | persistência relacional; estrutura criada por `sql/` no primeiro start (`/docker-entrypoint-initdb.d`) | volume próprio |

## Interfaces e protocolos

| De → para | Protocolo | Endereço | Autenticação | Formato |
|---|---|---|---|---|
| controlador → api | HTTP/1.1 sobre TCP, na rede do Compose | `http://api:5000` | cabeçalho `X-API-Key` | JSON |
| host → api (demonstração, consultas) | HTTP/1.1 | `http://127.0.0.1:5000` | cabeçalho `X-API-Key` | JSON |
| api → db | protocolo do PostgreSQL sobre TCP | `db:5432` | usuário e senha do `.env` | SQL parametrizado |
| host → db (testes de integração) | protocolo do PostgreSQL | `127.0.0.1:5433` | usuário e senha do `.env` | SQL |
| controlador → SQLite | arquivo local, biblioteca `sqlite3` | `/data/…` no volume | — | SQL parametrizado |

`GET /saude` é a única rota sem chave: serve ao `healthcheck` do Compose e não devolve dados.

## Fluxo do controlador: armazenamento local e transmissão

1. **Gerar.** A cada intervalo, o gerador simula o hub do quarto:
   - temperatura em random walk, como `projeto/interface/simulador.py`;
   - portas (`aberta`/`fechada`) e presença (`detectada`/`livre`) em pares de eventos;
   - alertas ocasionais.

   Cada linha nasce com um **UUID** e sem data de envio.
2. **Guardar.** `INSERT` no SQLite, numa transação. A partir daqui a leitura sobrevive a uma queda da API ou do
   próprio contêiner (o arquivo está em volume).
3. **Enviar.** O envio seleciona os pendentes em ordem de criação e, para cada um, executa o HTTPie como
   subprocesso, sem shell:
   ```
   http --ignore-stdin --check-status --timeout=5 POST http://api:5000/leituras X-API-Key:<chave> id_origem=<uuid> site=… quarto=… tipo=temperatura lugar=quarto valor:=23.5 ocorrido_em=…
   ```
4. **Decidir pelo código de saída** do HTTPie (com `--check-status`):

   | Saída | Significa | O que o controlador faz |
   |---|---|---|
   | 0 | 2xx | marca a linha como enviada (data e código) |
   | 4 | 4xx | 401/403: chave errada, um erro de configuração e não do dado; mantém pendente, registra e espera. Outros 4xx (400, 404, 409): marca como **rejeitada**, com a resposta guardada, e não reenvia |
   | 5, 2, 1 | 5xx, timeout, erro de rede | conta a tentativa e reenvia depois, com backoff |

5. **Deduplicar no servidor.** O UUID tem `UNIQUE` no PostgreSQL: o reenvio de algo já gravado (confirmação perdida)
   devolve sucesso sem criar outra linha.

## Ordem de subida

`db` (healthcheck `pg_isready`) → `api` (healthcheck `GET /saude`) → `controlador`, com `depends_on` condicionado à
saúde. Mesmo assim, o controlador tolera a API fora do ar (passo 4), porque ela pode cair depois de subir.

## Ligação com o projeto integrativo

| Projeto integrativo | Este trabalho |
|---|---|
| hub do quarto: ESP32-S3 com firmware em C | controlador simulado: Python em contêiner |
| MQTT → Mosquitto, tópicos `idoso/<site>/<quarto>/<assunto>` | HTTP REST → API Flask, com `site` e `quarto` no payload |
| outbox do cliente MQTT no hub | outbox no SQLite do controlador |
| InfluxDB + Grafana para séries; PostgreSQL planejado como "banco relacional da central" | PostgreSQL: esta API é um protótipo desse banco |
| sensores MC-38 (porta), HC-SR501 (presença), LM35DZ (temperatura); estados `aberta`/`fechada`, `detectada`/`livre`; tipos de alerta do `protocolo.md` | os mesmos valores |
