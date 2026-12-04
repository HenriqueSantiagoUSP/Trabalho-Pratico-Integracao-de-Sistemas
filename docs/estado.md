# Estado do trabalho

**O único lugar que diz em que etapa estamos.** O plano está em [`roadmap.md`](roadmap.md) e o que falta em
[`pendencias.md`](pendencias.md); aqui fica o que já foi feito e **como foi verificado**. Atualize ao fim de cada
tarefa, com uma entrada no diário (a mais nova no topo).

Níveis de verificação usados abaixo:

| Nível | Significa |
|---|---|
| **testes no PC** | pytest pelo uv no host, sem Docker: lógica pura, validação, montagem do comando HTTPie com processo falso |
| **integração** | pytest no host contra um PostgreSQL em contêiner na `127.0.0.1:5433` (o do Compose ou um descartável) |
| **ponta a ponta** | `docker compose up --build`: controlador → HTTPie → API → PostgreSQL, conferido por consulta |
| **reprodução limpa** | clone novo, `.env` preenchido a partir do `.env-example`, volumes apagados, só os passos do README |

## Etapa atual

**Fase 1 concluída (2026-12-03):** abordagem decidida (D1–D9), contrato da API ([`api.md`](api.md)), MER dos dois
bancos ([`banco.md`](banco.md)), DDLs em `sql/` testados e esqueleto uv com os `requirements.txt` das duas
aplicações. Ainda não há código de aplicação.

**Entrega: quarta, 2026-12-09** (calendário em [`roadmap.md`](roadmap.md#calendário-até-a-entrega)).

**Próximo passo:** Fase 2 (sex 04/12), o esqueleto ponta a ponta: Compose com os três serviços, API com `/saude` e
`POST /leituras` protegidos pela chave, controlador enviando uma leitura com HTTPie. Em paralelo, o grupo revisa o
contrato ([`pendencias.md`](pendencias.md)).

## Situação por fase

| Fase | O quê | Situação | Verificado por |
|---|---|---|---|
| 0 | Estrutura do repositório e documentação | feito | conferência de links, fim de linha e arquivos ignorados (diário de 2026-12-03) |
| 1 | Contrato (`api.md`), MER (`banco.md`), DDLs em `sql/`, esqueleto uv | feito; falta a revisão do contrato pelo grupo | testes no PC (22) e integração (19) dos DDLs; erros plantados; diário de 2026-12-03 |
| 2 | Esqueleto ponta a ponta (Compose com 3 serviços, `/saude`, `POST /leituras`, API Key, uma leitura enviada) | não iniciada | — |
| 3 | Controlador completo (gerador, outbox, retry, idempotência, alertas) | não iniciada | — |
| 4 | API completa (porte da tarefa, consultas, cadastro inicial, testes) | não iniciada | — |
| 5 | Segurança e controle de acesso | não iniciada | — |
| 6 | Documentação de entrega (README final, scripts, relatório) | não iniciada | — |
| 7 | Entrega (GitHub, PDF, ZIPs) | não iniciada | — |

## Diário

### 2026-12-03 — Decisões D1–D9 e Fase 1 (contrato, MER, DDLs, esqueleto uv)

- **Objetivo:** fechar a abordagem e escrever o contrato e o modelo de dados antes do código.
- **Decidido:**
  - D1–D9 com as recomendações da Fase 0 ([`decisoes.md`](decisoes.md#abordagem-2026-12-03));
  - D8: relatório em LaTeX e diagramas em Mermaid;
  - prazo de entrega: quarta, 2026-12-09; NUSP do Dimitri: 16862224.
- **Feito:**
  - [`api.md`](api.md): convenções, autenticação, ingestão idempotente (`POST /leituras`, `POST /alertas` com
    upsert), consultas, CRUD do porte da tarefa, relatórios;
  - [`banco.md`](banco.md): MER dos dois bancos em Mermaid, restrições, correspondência SQLite → PostgreSQL;
  - `sql/api_postgres.sql`: porte das 9 tabelas, com `gadget` → `pulseira`, `evento_sensor` → `leitura`,
    `id_mqtt` → `id_origem`, `alerta.tipo` corrigido e colunas de ingestão;
  - `sql/controlador_sqlite.sql`: `hub`, `sensor`, `leitura` e `alerta` com colunas de envio (outbox);
  - `pyproject.toml` com um grupo por aplicação, `uv.lock` (Python 3.12.16), `api/requirements.txt` e
    `controlador/requirements.txt` exportados;
  - `tests/test_sql_sqlite.py` e `tests/test_sql_postgres.py`;
  - [`roadmap.md`](roadmap.md) com o calendário até a entrega e a ordem de corte; decisões da Fase 1 em
    [`decisoes.md`](decisoes.md#modelo-de-dados-e-contrato-fase-1-2026-12-03).
- **Verificado:**
  - testes no PC: `uv run pytest`, 22 testes do SQLite passando (os 19 do PostgreSQL pulados sem banco);
  - integração: com um `postgres:17-alpine` descartável na 5433, os 41 testes passam;
  - o DDL montado em `/docker-entrypoint-initdb.d` criou as 9 tabelas na primeira subida, e rodou de novo pelo `psql`
    sem erro (só avisos "already exists");
  - erros plantados: sem o `CHECK` de formato do instante no SQLite, 5 testes falham; com `REAL` no lugar de
    `DOUBLE PRECISION`, o teste da média falha (`23.399999618530273 == 23.4`). O primeiro teste de `REAL`
    comparava só o valor lido, que o psycopg devolve certo; foi trocado pela média, onde o erro aparece;
  - os dois diagramas Mermaid passam no parser do Mermaid 11 (página local no navegador) e renderizam;
  - `uv run http --offline` monta o corpo de `POST /leituras` igual ao contrato;
  - `ruff check` limpo.
- **Não verificado:** a revisão do contrato pelo grupo.

### 2026-12-03 — Estrutura do repositório e documentação

- **Objetivo:**
  - organizar o repositório no padrão do projeto integrativo, com documentação de acompanhamento;
  - iniciar o git;
  - aproveitar o projeto integrativo, a tarefa python sql e os slides;
  - propor a abordagem para o grupo discutir.

  Pergunta do grupo: uv na máquina ou em contêiner? Preferência: PostgreSQL em contêiner.
- **Decidido:**
  - uv no host, com os contêineres instalando pelo `requirements.txt` gerado do `uv.lock`; Python 3.12;
  - PostgreSQL em contêiner, publicado na 5433 do host, porque o PostgreSQL 18 local ocupa a 5432;
  - commits com o e-mail noreply do GitHub;
  - slides fora do git, com índice versionado; enunciado versionado em `relatorio/`.
- **Feito:**
  - análise do projeto integrativo (padrão de documentação e de commits), da tarefa python sql (esquema, código
    reaproveitável, plano de migração) e dos 17 slides (padrões de Flask, API Key, DAO e Docker);
  - `git init` (branch `main`, identidade local noreply, `core.autocrlf=false`);
  - `.gitignore` e `.gitattributes`;
  - `README.md`, `docs/` (estado, pendências, roadmap, decisões, requisitos, arquitetura, desenvolvimento);
  - índices de `relatorio/` e `aulas/`;
  - `enunciado.pdf` levado da raiz para `relatorio/`. Ele estava aberto em outro programa e não pôde ser movido;
    foi copiado (cópia conferida com `cmp`) e o da raiz foi apagado quando o programa o liberou.
- **Verificado:**
  - os links relativos entre os `.md` apontam para arquivos que existem (script);
  - `git ls-files --eol` mostra LF no índice;
  - `git check-ignore` confirma os slides fora do git e o índice dentro.
