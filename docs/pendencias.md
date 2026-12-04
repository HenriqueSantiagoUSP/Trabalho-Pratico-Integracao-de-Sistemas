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

## Revisão do grupo

- [ ] **Revisar o contrato**: [`api.md`](api.md) e [`banco.md`](banco.md). As rotas de ingestão de leituras já estão
  implementadas; ajustes nas demais entram antes da Fase 4.

## Fase 3 — Controlador completo (sáb 05/12)

- [ ] **Simulação completa** (`hub/simulacao.py`):
  - portas (`aberta`/`fechada`) e presença (`detectada`/`livre`) em pares de eventos, como o simulador da central
    do projeto;
  - alertas ocasionais (queda pela pulseira, temperatura fora da faixa, saída noturna…), encerrados depois
    (resolvido ou cancelado);
  - Faker onde couber (ex.: `id_pulseira`, detalhes); semente opcional para reproduzir.
- [ ] **Alertas no controlador**: tabela `alerta` do SQLite com outbox; volta a `pendente` a cada mudança de
  estado; envio por `POST /alertas` (precisa da rota da API: adiantar a parte de ingestão de alertas da Fase 4).
- [ ] **Backoff entre tentativas**: `proxima_tentativa_em` crescendo a cada falha (hoje tenta de novo a cada rodada).
- [ ] **Segundo controlador** no Compose (`quarto102`), mesma imagem, volume próprio (D9).
- [ ] **Testes no PC** da simulação, dos alertas e do backoff.
- [ ] **Critério de pronto:** ponta a ponta com a API derrubada e religada, a contagem no PostgreSQL bate com as
  linhas enviadas, sem duplicata, para leituras **e** alertas dos dois controladores.

## Fases 4 a 7

Itens detalhados ao começar cada fase; o escopo está em [`roadmap.md`](roadmap.md).

- [ ] **Fase 4** (dom 06/12): API completa (porte dos DAOs e das rotas da tarefa, `POST /alertas`, consultas,
  resolução, relatórios, cadastro completo com Faker, testes de integração).
- [ ] **Fase 5** (seg 07/12): segurança (matriz de testes da API Key, conferência de segredos; papéis e 403 só se
  sobrar tempo).
- [ ] **Fase 6** (seg 07/12 a ter 08/12): README final com exemplos HTTPie, scripts auxiliares na raiz, relatório
  em LaTeX; definir como exportar os diagramas Mermaid para o PDF (não há Node na máquina); reprodução limpa a partir
  de um clone novo.
- [ ] **Fase 7** (ter 08/12 a qua 09/12): GitHub, PDF com o nome padrão, ZIPs.

## Futuro (sem data)

- Envio em lote; chave por dispositivo com revogação; painel de leitura.
- Levar este esquema para a central do projeto integrativo ("banco relacional da central", pendência de lá).

## Concluído

- [x] **2026-12-03 — Fase 2: esqueleto ponta a ponta no Compose.**
  - API (`api/servidor/`): chave de API, `GET /saude`, `GET /`, `POST /leituras` (idempotente),
    `GET /leituras/<id>`, `flask popular`. Controlador (`controlador/hub/`): SQLite, envio com HTTPie, laço com
    temperatura simulada. Dockerfiles, `docker-compose.yml`, `.env-example`, runbook do Compose.
  - Verificado:
    - testes no PC: 73;
    - integração: 101 no total;
    - ponta a ponta com os volumes apagados: subida em 20 s, leituras no PostgreSQL com `User-Agent: HTTPie/3.2.4`;
      401 sem chave e com chave errada pelo HTTPie do host;
    - API parada por 25 s e religada: 12 leituras enviadas no SQLite = 12 no PostgreSQL, sem duplicata.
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
