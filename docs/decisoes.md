# Decisões e revisões

Registro do que vale hoje, por quê, e do que ainda está em aberto. Serve de base para o relatório, que precisa
justificar a arquitetura. Mudou uma decisão? Registre aqui: risque a linha antiga (`~~…~~`), anote "(trocado em
AAAA-MM-DD)" e acrescente a nova com o porquê.

## Linha do tempo

| Quando | Marco | Decisão marcante |
|---|---|---|
| nov/26 | tarefa python sql (POO + SQL, depois Flask) | esquema relacional de 9 tabelas do domínio ILPI, DAOs com SQL explícito, API Flask com blueprints, gerador Faker |
| 2026-12-03 | início deste repositório | estrutura e documentação no padrão do projeto integrativo; uv no host; PostgreSQL em contêiner; abordagem proposta (D1–D9 em aberto) |

## Decisões vigentes

| Tema | Vale hoje | Detalhe |
|---|---|---|
| Domínio | monitoramento de idosos em ILPI, o mesmo do projeto integrativo; o controlador simulado faz o papel do hub do quarto | [`arquitetura.md`](arquitetura.md) |
| Base de código | reaproveitar a tarefa python sql (esquema, entidades, DAOs, API, gerador) | [Herdado da tarefa](#herdado-da-tarefa-python-sql) |
| Python | 3.12 no host (uv) e nos contêineres (`python:3.12-slim`) | [Ambiente](#ambiente-de-desenvolvimento-2026-12-03) |
| Dependências | uv no host (`pyproject.toml` + `uv.lock`); `requirements.txt` de cada aplicação gerado do `uv.lock` | [Ambiente](#ambiente-de-desenvolvimento-2026-12-03) |
| PostgreSQL | em contêiner; publicado no host em `127.0.0.1:5433` | [`desenvolvimento.md`](desenvolvimento.md#ambiente) |
| Portas | API em `127.0.0.1:5000` | [`desenvolvimento.md`](desenvolvimento.md#ambiente) |
| Git | branch `main`; commits em pt-BR terminando em "Verificado: …"; e-mail noreply | [`desenvolvimento.md`](desenvolvimento.md#git) |
| Documentação | o mesmo conjunto do projeto: estado, pendências, roadmap, decisões, requisitos, arquitetura; contrato em `api.md` (Fase 1) | [`desenvolvimento.md`](desenvolvimento.md#como-trabalhamos) |
| Material da disciplina | slides fora do git, com índice versionado; enunciado versionado em `relatorio/` | [Repositório](#repositório-e-documentação-2026-12-03) |

## Ambiente de desenvolvimento (2026-12-03)

Pergunta do grupo: o uv deve rodar na máquina ou em contêiner? Preferência: PostgreSQL em contêiner (a máquina de
desenvolvimento tem um PostgreSQL instalado, que não será usado).

| Decisão | Por quê |
|---|---|
| uv no host, não em contêiner | o ciclo editar → testar fica rápido no Windows; o único estado externo (PostgreSQL) já está em contêiner; um dev container só traria complexidade |
| Os contêineres instalam por `pip install -r requirements.txt` | o enunciado exige `requirements.txt` em cada aplicação, e o slide (aula 12.1) usa esse padrão; a imagem não precisa do uv |
| `requirements.txt` gerado do `uv.lock` (`uv export`) | versões fixadas e iguais às do host, com uma única fonte (`pyproject.toml` + lock) |
| Python 3.12 | é o do slide (`python:3.12-slim`) e o do Dockerfile do notificador do projeto; o 3.15 global da máquina pode não ter wheels de dependências binárias (psycopg), como aconteceu com o PyTorch no projeto |
| PostgreSQL do Compose na **5433** do host | o serviço `postgresql-x64-18` da máquina já escuta em `0.0.0.0:5432`; na 5432 a publicação falharia ou, pior, os testes conectariam no banco errado |
| API na **5000** do host | a 8080 do slide está ocupada nesta máquina |
| Portas publicadas só em `127.0.0.1` | a API e o banco não ficam expostos na rede local; segue o slide (`127.0.0.1:8080:5000`) |
| HTTPie no host pelo grupo `dev` do uv | não há HTTPie instalado; `uv run http` usa a mesma versão do contêiner |

## Repositório e documentação (2026-12-03)

| Decisão | Por quê |
|---|---|
| Mesmo padrão de documentação do projeto integrativo (estado, pendências, decisões, roadmap em `docs/`) | qualquer integrante retoma o trabalho pelos arquivos, sem depender de memória |
| Regras de trabalho, git e ambiente num documento versionado ([`desenvolvimento.md`](desenvolvimento.md)) | valem para todo o grupo e ficam junto do código |
| `api.md` e `banco.md` só na Fase 1 | escritos depois de fechar D1–D5, o contrato não muda logo em seguida |
| `requisitos.md` com a rastreabilidade do enunciado | os critérios de avaliação (§5) viram uma lista verificável antes da entrega |
| Identidade git local com o e-mail noreply do GitHub | o projeto precisou reescrever o histórico para tirar o e-mail pessoal (2026-11-23); aqui já começa certo |
| Slides fora do git, índice (`aulas/README.md`) versionado | os slides são material dos professores (mesma decisão do projeto, 2026-11-16); o índice é nosso e orienta o grupo |
| Enunciado versionado em `relatorio/` | como os enunciados em `projeto/relatorios/` |
| `.env-example` com hífen e valores em branco | nome e formato exatos do enunciado (§3); o `.env.example` com placeholders do projeto não serve aqui |
| Branch única `main` | trabalho pequeno, de um grupo de três; o projeto também trabalha numa branch só |

## Herdado da tarefa python sql

A tarefa python sql (entrega anterior desta disciplina) implementou o domínio do projeto integrativo em POO + SQLite e
depois uma API Flask sobre ele. O README dela já trazia o plano de migração para PostgreSQL ("No PostgreSQL, as
mesmas ideias viram…"). Arquivos apagados no último commit de lá: `git show 99b5c05:<arquivo>`.

### O que se reaproveita

| Peça | Na tarefa (`src/tarefa_python_sql/`) | Uso aqui |
|---|---|---|
| Entidades POO (`Entidade`, `Pessoa`, `Idoso`, `Cuidador`, `ILPI`, `Quarto`, `Sensor`, `EventoSensor`, `Gadget`, `HistoricoQuarto`, `Alerta`) com validação, `to_dict()` e auxiliares de data em UTC | `classes.py` | `api/`, sem mudança de interface (não dependem do banco) |
| Validação de requisições (`ErroRequisicao`, `ler_json`, `campo`, `campo_data`, `campo_instante`, `referencia`, `buscar_ou_404`) | `api/validacao.py` | `api/`, sem mudança |
| Rotas em blueprints (`local`, `pessoas`, `vinculos`, `relatorios`), `criar_app()`, erros `{"erro": …}`, 201 com `Location` | `api/rotas_*.py`, `api/__init__.py` | `api/`; só o tratamento de erros de integridade muda |
| DAOs com SQL explícito e parametrizado, incluindo os de relatório (JOIN, GROUP BY) | `classesDAO.py` | `api/`, portados para psycopg 3 |
| Gerador Faker (`pt_BR`, semente 42): ILPIs, quartos, sensores, idosos, pulseiras, eventos, alertas | `gerador_dados.py` | cadastro inicial (D7) e lógica de simulação do controlador |
| Conexão SQLite por thread (`BancoSQLite`) e DDL de sensor e evento | `Singleton.py`, `SQLs.py` | `controlador/` (SQLite local) |
| ~65 cenários de teste manual com HTTPie | `TESTES.md` (só no histórico) | exemplos do README e casos dos testes automáticos |

### O que muda no porte para PostgreSQL

| Decisão | Por quê |
|---|---|
| `INTEGER PRIMARY KEY` → `GENERATED ALWAYS AS IDENTITY`, mantendo `INSERT … RETURNING` | plano do próprio grupo (README da tarefa, "Decisões do esquema") |
| Datas em `TEXT` com `CHECK (col IS date(col))` → `DATE` e `TIMESTAMPTZ` (UTC) | tipos nativos; o psycopg devolve `date`/`datetime` e os conversores do DAO deixam de ser necessários |
| Sem `STRICT`; `CHECK … GLOB` → `id_gadget ~ '^[0-9a-f]{6}$'`; `CURRENT_TIMESTAMP` → `now()` | sintaxe do PostgreSQL; o índice parcial único e as regras de `ON DELETE` passam sem mudança |
| `tipo` e `estado`: `CHECK` ou `ENUM`; decidir na Fase 1 | o plano do grupo citava `ENUM` ou tabela de domínio |
| `alerta.tipo` corrigido: `vestivel_offline` → `pulseira_offline`, e entra `ajuda` | o `protocolo.md` do projeto mudou em 2026-11-17 e a tarefa ficou desatualizada |
| Placeholders `?`/`:nome` → `%s`/`%(nome)s`; `julianday(…)` → `EXTRACT(EPOCH FROM …)`; `date(x)` → `x::date`; `sqlite_master` → `to_regclass(…)` | dialeto e driver |
| Singleton `sqlite3` por thread → pool do psycopg 3 com `dict_row`; transações com `with conn.transaction():` | no psycopg 3, `with conn:` **fecha** a conexão ao sair, em vez de só delimitar a transação (armadilha ao portar `transferir` e `inserir_varios`) |
| `sqlite3.IntegrityError` lido pelo prefixo da mensagem → exceções do psycopg por SQLSTATE: 23505 (único) e 23503 (FK) → 409; 23514 (check) e 23502 (not null) → 400 | mapeamento estável, sem depender do texto da mensagem |
| `peewee`, `python-dotenv` e `watchdog` não vêm | estavam no `pyproject.toml` da tarefa sem uso |

### O que dá para melhorar no porte

- `_da_linha` de cada DAO carrega os objetos relacionados com uma consulta por relação (N+1): listar alertas faz
  várias consultas por alerta. Nas listas, trocar por JOIN.
- O README da tarefa dizia "Python 3.10 ou superior" e o `pyproject.toml` exigia 3.15; aqui a versão é uma só (3.12).

## Em aberto

Decisões a fechar com o grupo **antes da Fase 1** (lista em [`pendencias.md`](pendencias.md)). Cada uma vem com a
recomendação; ao decidir, mova a linha para "Decisões vigentes" e para a seção do tema, com a data.

| # | Decisão | Opções | Recomendação | Por quê |
|---|---|---|---|---|
| D1 | Escopo do domínio no PostgreSQL | (a) as 9 tabelas da tarefa; (b) só o núcleo da ingestão (ILPI, quarto, sensor, evento, alerta) | (a), mas com a ingestão ponta a ponta antes do resto (Fase 2) | "bancos de dados" é critério de avaliação; o esquema já existe e só precisa do porte |
| D2 | Acesso ao PostgreSQL | (a) DAO + SQL explícito com psycopg 3; (b) Flask-SQLAlchemy | (a) | é o padrão das aulas 6.1 e 8.1 ("sem SQLAlchemy") e reaproveita os DAOs da tarefa; a aula 12.1 usa SQLAlchemy só para trocar SQLite por PostgreSQL |
| D3 | Autenticação e controle de acesso | (a) uma `API_KEY` para tudo; (b) uma chave por papel (controlador envia; consulta lê; admin cadastra); (c) chave por controlador guardada como hash no banco + matriz de permissões | (a) na Fase 2; (b) ou (c) na Fase 5, se der tempo | o enunciado exige só a chave; a aula 11.1 (slides 32–33) mostra chave por sensor e matriz de permissões, o que valoriza o critério "uso da chave" |
| D4 | Como o controlador identifica o sensor | (a) chave natural `site` + `quarto` + `tipo` + `lugar`; (b) `id_sensor` do servidor | (a) | o controlador não precisa conhecer IDs do servidor; é o mesmo endereçamento dos tópicos MQTT do projeto (`idoso/<site>/<quarto>/…`) |
| D5 | Envio | (a) uma requisição HTTPie por leitura; (b) lote (array JSON) | (a); lote no futuro | mais simples de implementar, de testar e de demonstrar no README; o volume de um quarto é pequeno |
| D6 | Servidor WSGI no contêiner | (a) gunicorn; (b) `flask run` | (a) | a aula 12.1 apresenta o gunicorn como servidor de aplicação; o `flask run` é só de desenvolvimento |
| D7 | Cadastro inicial (ILPIs, quartos, sensores, idosos, pulseiras) | (a) comando `flask seed` idempotente com Faker (porte do `gerador_dados.py`); (b) `INSERT`s num SQL de carga | (a); `sql/` fica só com a estrutura, como pede o enunciado | reaproveita o gerador; dados coerentes entre si (quartos com capacidade, uma pulseira por idoso) |
| D8 | Relatório e diagramas | relatório: (a) LaTeX, como no projeto; (b) Markdown → PDF. Diagramas: (a) Mermaid; (b) draw.io | a combinar com o grupo | o relatório tem só 5 páginas; Mermaid renderiza no GitHub e fica versionado como texto; o MER da tarefa está em draw.io |
| D9 | Quantos controladores no Compose | (a) 1; (b) 2 (dois quartos, mesma imagem, variáveis diferentes) | (b), se não custar caro | mostra que a API atende vários dispositivos e, com D3 (c), chaves distintas por dispositivo |
