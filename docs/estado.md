# Estado do trabalho

**O único lugar que diz em que etapa estamos.** O plano está em [`roadmap.md`](roadmap.md) e o que falta em
[`pendencias.md`](pendencias.md); aqui fica o que já foi feito e **como foi verificado**. Atualize ao fim de cada
tarefa, com uma entrada no diário (a mais nova no topo).

Níveis de verificação usados abaixo:

| Nível | Significa |
|---|---|
| **testes no PC** | pytest pelo uv no host, sem Docker: lógica pura, validação, montagem do comando HTTPie com processo falso |
| **integração** | pytest no host contra o PostgreSQL do Compose (`127.0.0.1:5433`) |
| **ponta a ponta** | `docker compose up --build`: controlador → HTTPie → API → PostgreSQL, conferido por consulta |
| **reprodução limpa** | clone novo, `.env` preenchido a partir do `.env-example`, volumes apagados, só os passos do README |

## Etapa atual

**Fase 0 concluída (2026-12-03):** repositório com git e a documentação de acompanhamento no padrão do
projeto integrativo. Ainda não há código.

**Próximo passo:** discutir com o grupo as decisões D1–D9 ([`decisoes.md`](decisoes.md#em-aberto)) e começar a
Fase 1 (contrato da API, MER, DDLs e esqueleto uv). O prazo de entrega ainda não foi confirmado
([`pendencias.md`](pendencias.md)).

## Situação por fase

| Fase | O quê | Situação | Verificado por |
|---|---|---|---|
| 0 | Estrutura do repositório e documentação | feito | conferência de links, fim de linha e arquivos ignorados (diário de 2026-12-03) |
| 1 | Contrato (`api.md`), MER (`banco.md`), DDLs em `sql/`, esqueleto uv | não iniciada; espera D1–D5 e D7 | — |
| 2 | Esqueleto ponta a ponta (Compose com 3 serviços, `/saude`, `POST /leituras`, API Key, uma leitura enviada) | não iniciada | — |
| 3 | Controlador completo (gerador, outbox, retry, idempotência, alertas) | não iniciada | — |
| 4 | API completa (porte da tarefa, consultas, cadastro inicial, testes) | não iniciada | — |
| 5 | Segurança e controle de acesso | não iniciada | — |
| 6 | Documentação de entrega (README final, scripts, relatório) | não iniciada | — |
| 7 | Entrega (GitHub, PDF, ZIPs) | não iniciada | — |

## Diário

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
