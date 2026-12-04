# Pendências

**A lista única do que falta fazer.** Atualizada ao fim de toda tarefa:
- o que foi feito vai para [Concluído](#concluído), marcado, com a data e como foi verificado;
- o que surgiu entra na seção certa.

O plano por fases e o calendário estão em [`roadmap.md`](roadmap.md), e a fase atual e o diário em
[`estado.md`](estado.md).

Um item só sai daqui quando o critério dele foi cumprido. Se ele pede ponta a ponta, o pytest não basta.

**Entrega: quarta, 2026-12-09.**

## Entregas da disciplina

Pedidos e nomes de arquivo em [`relatorio/README.md`](../relatorio/README.md); rastreabilidade em
[`requisitos.md`](requisitos.md).

- [ ] **Definir a ordem dos NUSPs** no nome do PDF (a mesma nas três submissões).
- [ ] **Criar o repositório no GitHub** (Henrique Santiago cria) e configurar o `remote`. Antes do primeiro push,
  rodar a conferência de segredos de [`desenvolvimento.md`](desenvolvimento.md#git).
- [ ] **Relatório PDF** em LaTeX, de até 5 páginas (Fase 6).
- [ ] **ZIP individual** de cada integrante, com o `.env` preenchido e o PDF (Fase 7).

## Fase 1 — Contrato e modelo de dados

- [ ] **Revisão do contrato pelo grupo**: [`api.md`](api.md) e [`banco.md`](banco.md). Ajustes entram antes da
  Fase 2 implementar as rotas de ingestão.

## Fase 2 — Esqueleto ponta a ponta (sex 04/12)

- [ ] **`docker-compose.yml`** com `db` (`postgres:17-alpine`, `sql/api_postgres.sql` em
  `/docker-entrypoint-initdb.d`), `api` e um `controlador`; healthchecks (`pg_isready`, `GET /saude`);
  `depends_on` por saúde; volumes nomeados; portas em `127.0.0.1` (API 5000, banco 5433); **`.env-example`** com
  os valores em branco.
- [ ] **API** (`api/`): Dockerfile (`python:3.12-slim`, gunicorn); `criar_app()`; API Key em `before_request` com
  `compare_digest` (não sobe sem `API_KEY`); `GET /saude`; `POST /leituras` (idempotente); pool do psycopg;
  `flask seed` com o cadastro mínimo (ILPI, quartos e sensores dos controladores).
- [ ] **Controlador** (`controlador/`): Dockerfile; cria o SQLite pelo DDL; grava uma leitura; envia com HTTPie
  (`subprocess`, sem shell) e a marca como enviada.
- [ ] **Testes**: API Key (sem chave, chave errada, chave certa) e `POST /leituras` (201, 200 no reenvio, 400).
- [ ] **Runbook do Compose** em [`desenvolvimento.md`](desenvolvimento.md#docker-compose) (subir, parar, logs,
  apagar volumes, conferir os dados).

## Fases 3 a 7

Itens detalhados ao começar cada fase; o escopo está em [`roadmap.md`](roadmap.md).

- [ ] **Fase 3** (sáb 05/12): controlador completo (gerador, outbox, retry com backoff, alertas com upsert, segundo
  controlador, testes).
- [ ] **Fase 4** (dom 06/12): API completa (porte dos DAOs e das rotas, `POST /alertas`, consultas, resolução,
  relatórios, cadastro completo, testes de integração).
- [ ] **Fase 5** (seg 07/12): segurança (matriz de testes da API Key, conferência de segredos; papéis e 403 só se
  sobrar tempo).
- [ ] **Fase 6** (seg 07/12 a ter 08/12): README final com exemplos HTTPie, scripts auxiliares na raiz, relatório
  em LaTeX; definir como exportar os diagramas Mermaid para o PDF (não há Node na máquina).
- [ ] **Fase 7** (ter 08/12 a qua 09/12): GitHub, PDF com o nome padrão, ZIPs.

## Futuro (sem data)

- Envio em lote; chave por dispositivo com revogação; painel de leitura.
- Levar este esquema para a central do projeto integrativo ("banco relacional da central", pendência de lá).

## Concluído

- [x] **2026-12-03 — Fase 1: contrato, MER, DDLs e esqueleto uv.**
  - [`api.md`](api.md) (rotas, payloads, códigos, autenticação, exemplos HTTPie), [`banco.md`](banco.md) (MER em
    Mermaid dos dois bancos), `sql/api_postgres.sql`, `sql/controlador_sqlite.sql`, `pyproject.toml`, `uv.lock`,
    `.python-version`, `api/requirements.txt`, `controlador/requirements.txt`, testes dos DDLs em `tests/`.
  - Verificado:
    - testes no PC: 22 testes do DDL do SQLite;
    - integração: 19 testes do DDL do PostgreSQL num `postgres:17-alpine` descartável na 5433, todos passando;
    - o DDL do PostgreSQL rodou pelo `/docker-entrypoint-initdb.d` (9 tabelas criadas) e de novo pelo `psql`, sem
      erro;
    - erros plantados pegos pelos testes (sem o formato de instante no SQLite: 5 falhas; `REAL` no lugar de
      `DOUBLE PRECISION`: 1 falha);
    - os dois diagramas Mermaid passam no parser do Mermaid 11 e renderizam (9 e 4 entidades);
    - o HTTPie do host monta o corpo de `POST /leituras` igual ao contrato (`--offline`);
    - `ruff check` limpo.
- [x] **2026-12-03 — Decisões D1–D9** fechadas, com as recomendações
  ([`decisoes.md`](decisoes.md#abordagem-2026-12-03)); prazo (2026-12-09) e NUSP do Dimitri (16862224)
  confirmados.
- [x] **2026-12-03 — Fase 0: estrutura do repositório e documentação.**
  - Git (`main`, identidade noreply), `.gitignore`, `.gitattributes`, `README.md`, `docs/`, índices
    de `relatorio/` e `aulas/`; `enunciado.pdf` levado para `relatorio/`.
  - Verificado: links relativos entre os `.md` conferidos por script; LF no índice do git; slides fora do git e
    índice dentro (`git check-ignore`).
