# Pendências

**A lista única do que falta fazer.** Atualizada ao fim de toda tarefa:
- o que foi feito vai para [Concluído](#concluído), marcado, com a data e como foi verificado;
- o que surgiu entra na seção certa.

O plano por fases está em [`roadmap.md`](roadmap.md), e a fase atual e o diário em [`estado.md`](estado.md).

Um item só sai daqui quando o critério dele foi cumprido. Se ele pede ponta a ponta, o pytest não basta.

## Entregas da disciplina

Pedidos e nomes de arquivo em [`relatorio/README.md`](../relatorio/README.md); rastreabilidade em
[`requisitos.md`](requisitos.md).

- [ ] **Confirmar o prazo** da entrega no e-Disciplinas e registrá-lo em `relatorio/README.md`.
- [ ] **Confirmar a equipe, os NUSPs e a ordem** deles no nome do PDF, e a turma (`Piloto_A`).
  - Atenção ao NUSP do Dimitri: a tarefa python sql foi entregue com `1682224`, e o projeto integrativo o corrigiu
    para `16862224`.
- [ ] **Criar o repositório no GitHub** (Henrique Santiago cria) e configurar o `remote`. Antes do primeiro push, rodar a
  conferência de segredos de [`desenvolvimento.md`](desenvolvimento.md#git).
- [ ] **Relatório PDF** de até 5 páginas (Fase 6).
- [ ] **ZIP individual** de cada integrante, com o `.env` preenchido e o PDF (Fase 7).

## Decisões a discutir (antes da Fase 1)

Opções e recomendação de cada uma em [`decisoes.md`](decisoes.md#em-aberto).

- [ ] **D1** Escopo do domínio no PostgreSQL (9 tabelas × núcleo da ingestão).
- [ ] **D2** Acesso ao PostgreSQL (DAO + psycopg 3 × Flask-SQLAlchemy).
- [ ] **D3** Autenticação (uma chave × chave por papel × chave por controlador com matriz de permissões).
- [ ] **D4** Como o controlador identifica o sensor (chave natural × id do servidor).
- [ ] **D5** Envio (uma requisição por leitura × lote).
- [ ] **D6** Servidor WSGI (gunicorn × `flask run`).
- [ ] **D7** Cadastro inicial (`flask seed` com Faker × SQL de carga).
- [ ] **D8** Formato do relatório (LaTeX × Markdown) e dos diagramas (Mermaid × draw.io).
- [ ] **D9** Número de controladores no Compose (1 × 2).

## Fase 1 — Contrato e modelo de dados

- [ ] **`docs/api.md`**: rotas, payloads, códigos de status, autenticação, exemplos HTTPie.
- [ ] **`docs/banco.md`**: MER do PostgreSQL e do SQLite, tipos e restrições.
- [ ] **`sql/`**: DDL do PostgreSQL (porte das 9 tabelas, `alerta.tipo` corrigido, colunas de ingestão) e DDL do
  SQLite do controlador. Pronto: rodam limpos duas vezes seguidas num banco vazio.
- [ ] **Esqueleto uv**: `pyproject.toml` (workspace com `api/` e `controlador/`), `.python-version` = 3.12, grupo
  `dev` (pytest, httpie, ruff), `uv.lock`, exportação dos `requirements.txt` documentada em `desenvolvimento.md`.

## Fase 2 — Esqueleto ponta a ponta

- [ ] **`docker-compose.yml`** com `db`, `api` e `controlador`, healthchecks, `depends_on` por saúde, volumes,
  portas em `127.0.0.1`; **`.env-example`** com os valores em branco.
- [ ] **API**: `GET /saude`, `POST /leituras` com API Key em `before_request`, gravação no PostgreSQL.
- [ ] **Controlador**: uma leitura do SQLite enviada com HTTPie e marcada como enviada.
- [ ] **Runbook do Compose** em `desenvolvimento.md` (subir, parar, logs, apagar volumes).

## Fases 3 a 7

Itens detalhados ao começar cada fase; o escopo está em [`roadmap.md`](roadmap.md).

- [ ] **Fase 3**: controlador completo (gerador, outbox, retry com backoff, idempotência, alertas, testes).
- [ ] **Fase 4**: API completa (porte dos DAOs e das rotas, consultas, cadastro inicial, testes de integração).
- [ ] **Fase 5**: segurança (API Key conforme D3, matriz de testes 401/403/2xx, conferência de segredos).
- [ ] **Fase 6**: README final com exemplos HTTPie, scripts auxiliares na raiz, relatório.
- [ ] **Fase 7**: GitHub, PDF com o nome padrão, ZIPs.

## Futuro (sem data)

- Envio em lote; chave por dispositivo com revogação; painel de leitura.
- Levar este esquema para a central do projeto integrativo ("banco relacional da central", pendência de lá).

## Concluído

- [x] **2026-12-03 — Fase 0: estrutura do repositório e documentação.**
  - Git (`main`, identidade noreply), `.gitignore`, `.gitattributes`, `README.md`, `docs/`, índices
    de `relatorio/` e `aulas/`; `enunciado.pdf` levado para `relatorio/`.
  - Verificado: links relativos entre os `.md` conferidos por script; LF no índice do git; slides fora do git e
    índice dentro (`git check-ignore`).
