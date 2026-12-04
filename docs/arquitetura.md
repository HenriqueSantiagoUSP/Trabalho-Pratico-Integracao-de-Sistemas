# Arquitetura

Como o sistema se organiza: componentes, contêineres, interfaces, protocolos e fluxo de dados. O contrato da API
(rotas e payloads) fica em [`api.md`](api.md) e o esquema dos bancos em [`banco.md`](banco.md). A fase atual está em
[`estado.md`](estado.md).

> **Situação:** *testado* ponta a ponta no Compose (Fases 2 e 3, 2026-12-03). Dois controladores simulam portas,
> presença, temperatura e alertas, guardam tudo no SQLite e enviam com o HTTPie; a API confere a chave e grava no
> PostgreSQL. Com a API derrubada e religada, nada se perde nem se duplica. Desde a Fase 4 (2026-12-04), todas as
> rotas de [`api.md`](api.md) estão testadas: consultas, cadastro, resolução de alertas e relatórios.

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
| controlador → api | HTTP/1.1 sobre TCP, na rede do Compose | `http://api:5000` | cabeçalho `X-API-Key`, chave do papel controlador (só envia) | JSON |
| host → api (demonstração, consultas) | HTTP/1.1 | `http://127.0.0.1:5000` | cabeçalho `X-API-Key`, chave de administração ou de consulta | JSON |
| api → db | protocolo do PostgreSQL sobre TCP | `db:5432` | usuário e senha do `.env` | SQL parametrizado |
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

   O Faker sorteia tudo e gera os detalhes (força do impacto, tensão da bateria…). Num banco novo, o controlador
   primeiro gera `HISTORICO_HORAS` (1 h no Compose) de **histórico fictício** com a mesma simulação, em passos de 1 min.
2. **Guardar** (`banco_local.py`). Leituras e alertas do passo entram no SQLite numa transação, como `pendente`:
   - cada leitura ganha um **UUID** (`id_origem`);
   - cada alerta tem o id do hub (`<pulseira>-<n>` ou `<tipo>-<instante>`);
   - um alerta que muda de estado volta a `pendente`.

   A partir daqui o dado sobrevive a uma queda da API ou do próprio contêiner: o arquivo está em volume.
3. **Enviar** (`envio.py`). Até 50 pendentes por rodada, **primeiro os alertas**, cada um com o HTTPie como
   subprocesso, sem shell:
   ```
   http --ignore-stdin --check-status --timeout=5 --print=hb POST http://api:5000/leituras X-API-Key:<chave> id_origem=<uuid> site=… quarto=… tipo=temperatura lugar=quarto ocorrido_em=… valor:=23.5
   http --ignore-stdin --check-status --timeout=5 --print=hb POST http://api:5000/alertas X-API-Key:<chave> id_origem=a1b2c3-7 site=… quarto=… tipo=queda estado=ativo inicio=… id_pulseira=a1b2c3 "detalhe=impacto de 3,2 g"
   ```
4. **Decidir pelo resultado:** o código de saída do HTTPie (com `--check-status`) e a linha de status da resposta
   (`--print=hb`).

   | Saída | Significa | O que o controlador faz |
   |---|---|---|
   | 0 | 2xx | marca como `enviada` (data e código) |
   | 4 | 4xx | 401/403: chave errada, um erro de configuração e não do dado; mantém pendente. Outros 4xx (400, 404, 409): marca como **`rejeitada`**, com a mensagem `{"erro"}` guardada, e não reenvia |
   | 5, 2, 1 | 5xx, tempo esgotado, erro de rede | mantém pendente |

   Na primeira falha, a rodada para. O envio inteiro **espera** 10, 20, 40… até 300 s antes de tentar de novo: a falha
   é da API, não do item, então a espera vale para todos e a ordem se mantém. O primeiro envio que funciona zera a
   espera.
5. **Deduplicar no servidor.** A leitura tem `id_origem` único no PostgreSQL, e o alerta é único por
   (`quarto`, `id_origem`). O reenvio de algo já gravado (confirmação perdida) devolve 200 sem duplicar, e o alerta
   reenviado com outro estado é atualizado (upsert).

## Ordem de subida

`db` (healthcheck `pg_isready`) → `api` (healthcheck `GET /saude`) → `controlador-101` e `controlador-102`, com
`depends_on` condicionado à saúde. Mesmo assim, os controladores toleram a API fora do ar (passo 4), porque ela pode
cair depois de subir.

## Ligação com o projeto integrativo

| Projeto integrativo | Este trabalho |
|---|---|
| hub do quarto: ESP32-S3 com firmware em C | controlador simulado: Python em contêiner |
| MQTT → Mosquitto, tópicos `idoso/<site>/<quarto>/<assunto>` | HTTP REST → API Flask, com `site` e `quarto` no payload |
| outbox do cliente MQTT no hub | outbox no SQLite do controlador |
| InfluxDB + Grafana para séries; PostgreSQL planejado como "banco relacional da central" | PostgreSQL: esta API é um protótipo desse banco |
| sensores MC-38 (porta), HC-SR501 (presença), LM35DZ (temperatura); estados `aberta`/`fechada`, `detectada`/`livre`; tipos de alerta do `protocolo.md` | os mesmos valores |
