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
- [ ] **Relatório PDF**: pronto em 4 páginas ([`relatorio/Trabalho_Pratico_...pdf`](../relatorio/Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf)); faltam o link do
  GitHub e a ordem dos NUSPs (Fase 7).
- [ ] **ZIP individual** de cada integrante, com o `.env` preenchido e o PDF (Fase 7).

## Revisão do grupo

- [ ] **Revisar o contrato** ([`api.md`](api.md)) e o modelo ([`banco.md`](banco.md)): tudo já está implementado e
  testado; ajustes pedidos pelo grupo entram antes da Fase 6.
- [ ] **Preencher o `.env` da entrega** com as três chaves (`API_KEY`, `API_KEY_CONTROLADOR`, `API_KEY_CONSULTA`),
  diferentes entre si, e os dados do banco: é o arquivo que vai no ZIP de cada integrante.

## Fase 7 — Entrega (até qua 09/12)

Na ordem, depois das decisões do grupo acima:
- [ ] **Link no relatório**: preencher `\repositorio` no topo de `relatorio/relatorio.tex` (e a ordem em `\equipe`,
  se mudar), compilar e conferir que continua com até 5 páginas.
- [ ] **PDF com o nome padrão**: `Trabalho_Pratico_Fundamentos_Piloto_A_NUSP1_NUSP2_NUSP3.pdf`, na ordem definida.
- [ ] **Push**: antes, a conferência de segredos de [`desenvolvimento.md`](desenvolvimento.md#git); depois, conferir
  no GitHub que o README e a figura aparecem.
- [ ] **ZIP de cada integrante**: `Nome_Completo_Do_Aluno.zip` com o `.env` preenchido e o PDF (o mesmo nos três).
- [ ] **Reprodução a partir do GitHub**: clonar do GitHub e rodar `subir.py`, `demonstrar.py` e `conferir.py`.

## Futuro (sem data)

- Envio em lote; chave por dispositivo com revogação; painel de leitura.
- Levar este esquema para a central do projeto integrativo ("banco relacional da central", pendência de lá).

## Concluído

- [x] **2026-12-04 — Fase 6: documentação de entrega.**
  - Scripts auxiliares (`subir.py`, `demonstrar.py`, `conferir.py`), README final com exemplos HTTPie, relatório em
    LaTeX (4 páginas, MER gerado dos DDLs, figura exportada do Mermaid dos docs).
  - Verificado:
    - exemplos do README rodados contra o Compose;
    - demonstração com os 16 passos certos;
    - conferência com erro plantado pego;
    - reprodução limpa a partir de um clone novo.
- [x] **2026-12-04 — Fase 5: segurança.**
  - Chaves por papel com 403; matriz de testes em todas as rotas (tirada da aplicação); conferências automáticas
    (SQL só com parâmetros, `.env-example`, portas, contêineres sem root, `.env` fora do git); injeção de SQL testada;
    limite de corpo; 500 sem detalhes.
  - Verificado:
    - integração: 188 testes;
    - erros plantados pegos (o de prefixo, depois de reforçar a matriz);
    - matriz pelo HTTPie do host;
    - nenhum segredo nos logs.
- [x] **2026-12-04 — Fase 4: API completa.**
  - CRUD do cadastro, transferência com histórico, consultas com filtros, resolução de alertas por cuidador,
    ocupantes, relatórios; cadastro inicial com a segunda ILPI e os cuidadores.
  - Verificado:
    - integração: 167 testes, contra um PostgreSQL descartável e contra o do Compose;
    - ponta a ponta pelo HTTPie do host: resolução 200/409, transferência para quarto cheio 409, relatórios;
    - subida do zero com a conferência SQLite × PostgreSQL batendo.
- [x] **2026-12-03 — Fase 3: controlador completo.**
  - Simulação com o Faker (portas, presença, temperatura, alertas com desfecho), histórico fictício num banco novo,
    alertas no outbox com upsert, envio de alertas antes das leituras, espera exponencial, dois controladores no
    Compose. Na API, `POST /alertas` (upsert, idoso deduzido), `GET /alertas/<id>` e o cadastro de idosos e
    pulseiras.
  - Verificado:
    - testes no PC: 107;
    - integração: 145 no total;
    - ponta a ponta com os volumes apagados: 1 h de histórico enviada sem rejeição;
    - API parada por 40 s e religada: SQLite × PostgreSQL conferidos item por item nos dois quartos (leituras pelo
      `id_origem`, alertas com estado e fim), sem perda nem duplicata.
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
