# Decisões e revisões

Registro do que vale hoje, por quê, e do que ainda está em aberto. Serve de base para o relatório, que precisa
justificar a arquitetura. Mudou uma decisão? Registre aqui: risque a linha antiga (`~~…~~`), anote "(trocado em
AAAA-MM-DD)" e acrescente a nova com o porquê.

## Linha do tempo

| Quando | Marco | Decisão marcante |
|---|---|---|
| nov/26 | tarefa python sql (POO + SQL, depois Flask) | esquema relacional de 9 tabelas do domínio ILPI, DAOs com SQL explícito, API Flask com blueprints, gerador Faker |
| 2026-12-03 | início deste repositório | estrutura e documentação no padrão do projeto integrativo; uv no host; PostgreSQL em contêiner; abordagem proposta (D1–D9) |
| 2026-12-08 | melhorias, na `main` | as melhorias levantadas na integração com o projeto: detalhe em JSONB, reconhecimento e atendimento com auditoria, dia local, estado dos dispositivos, retenção, lote, chaves por dispositivo, expurgo da fila, painel, TLS opcional; relatório (5 páginas), PDF e ZIPs refeitos |
| 2026-12-07 | testes com o Postman | coleção do Postman com as asserções do contrato, rodada pelo Postman CLI contra a API no ar |
| 2026-12-04 | Fase 6 | scripts auxiliares em Python, README final com exemplos verificados, relatório em LaTeX (4 páginas) com o MER gerado dos DDLs, reprodução limpa a partir de um clone |
| 2026-12-04 | Fase 5 | chaves por papel com 403, matriz de testes gerada das rotas, conferências de segurança automáticas, limite de corpo |
| 2026-12-04 | Fase 4 | API completa: CRUD do cadastro, consultas, transferência, resolução de alertas por cuidador, relatórios; cadastro inicial com a segunda ILPI e cuidadores |
| 2026-12-03 | Fase 3 | dois controladores com simulação completa (Faker), alertas com upsert, espera exponencial; a API deduz o idoso do alerta |
| 2026-12-03 | Fase 2 | caminho ponta a ponta no Compose: controlador (SQLite) → HTTPie → API Flask com chave → PostgreSQL, resistente à API fora do ar |
| 2026-12-03 | decisões D1–D9 e Fase 1 | abordagem decidida; contrato da API, MER e DDLs dos dois bancos, testados no SQLite e num PostgreSQL 17 em contêiner |

## Decisões vigentes

| Tema | Vale hoje | Detalhe |
|---|---|---|
| Domínio | monitoramento de idosos em ILPI, o mesmo do projeto integrativo; o controlador simulado faz o papel do hub do quarto | [`arquitetura.md`](arquitetura.md) |
| Base de código | reaproveitar a tarefa python sql (esquema, entidades, DAOs, API, gerador) | [Herdado da tarefa](#herdado-da-tarefa-python-sql) |
| Abordagem | D1–D9: 9 tabelas; DAO + psycopg 3; chave por papel com 403; chave natural do sensor; uma requisição por leitura; gunicorn; `flask popular`; LaTeX + Mermaid; 2 controladores | [Abordagem](#abordagem-2026-12-03) |
| Melhorias de 2026-12-08 | ~~numa branch à parte, com o merge depois~~ (trocado em 2026-12-08): na `main`, com o relatório, o PDF e os ZIPs refeitos | [Melhorias](#melhorias-2026-12-08) |
| Contrato e esquema | [`api.md`](api.md); PostgreSQL 17 com 13 tabelas e SQLite com 5, desde as melhorias de 2026-12-08 ([`banco.md`](banco.md)) | [Modelo de dados e contrato](#modelo-de-dados-e-contrato-fase-1-2026-12-03) |
| Python | 3.12 no host (uv ou pip) e nos contêineres (`python:3.12-slim`) | [Ambiente](#ambiente-de-desenvolvimento-2026-12-03) |
| Dependências | uv no host (`pyproject.toml` + `uv.lock`), ou pip com o `requirements-dev.txt`; `requirements.txt` de cada aplicação e `requirements-dev.txt` gerados do `uv.lock` | [Ambiente](#ambiente-de-desenvolvimento-2026-12-03) |
| PostgreSQL | em contêiner; publicado no host em `127.0.0.1:5433` | [`desenvolvimento.md`](desenvolvimento.md#ambiente) |
| Portas | API em `127.0.0.1:5000` | [`desenvolvimento.md`](desenvolvimento.md#ambiente) |
| Git | branch `main`; commits em pt-BR terminando em "Verificado: …"; e-mail noreply | [`desenvolvimento.md`](desenvolvimento.md#git) |
| Documentação | o mesmo conjunto do projeto: estado, pendências, decisões, requisitos, arquitetura, desenvolvimento; contrato em `api.md`, esquema em `banco.md` | [`desenvolvimento.md`](desenvolvimento.md#como-trabalhamos) |
| Material da disciplina | slides e o índice deles fora do git (desde 2026-12-04); enunciado versionado em `relatorio/` | [Repositório](#repositório-e-documentação-2026-12-03) |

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
| pip como alternativa ao uv no host (2026-12-12): `requirements-dev.txt` na raiz, o grupo `dev` exportado do `uv.lock` | quem já usa pip monta o mesmo ambiente sem instalar o uv; as versões continuam com uma fonte só (o lock), e `tests/test_dependencias.py` confere, sem precisar do uv, que nenhum `requirements` saiu dela. O `pip install --group` (pip 25.1+) leria o `pyproject.toml`, mas sem as versões fixadas do lock |

## Repositório e documentação (2026-12-03)

| Decisão | Por quê |
|---|---|
| Mesmo padrão de documentação do projeto integrativo (estado, pendências, decisões em `docs/`) | qualquer integrante retoma o trabalho pelos arquivos, sem depender de memória |
| Regras de trabalho, git e ambiente num documento versionado ([`desenvolvimento.md`](desenvolvimento.md)) | valem para todo o grupo e ficam junto do código |
| `api.md` e `banco.md` só na Fase 1 | escritos depois de fechar D1–D5, o contrato não muda logo em seguida |
| `requisitos.md` com a rastreabilidade do enunciado | os critérios de avaliação (§5) viram uma lista verificável antes da entrega |
| Identidade git local com o e-mail noreply do GitHub | o projeto precisou reescrever o histórico para tirar o e-mail pessoal (2026-11-23); aqui já começa certo |
| ~~Slides fora do git, índice (`aulas/README.md`) versionado~~ (trocado em 2026-12-04) | os slides são material dos professores (mesma decisão do projeto, 2026-11-16); o índice é nosso e orienta o grupo |
| Pasta `aulas/` inteira fora do git, índice incluído (2026-12-04) | o grupo preferiu não publicar a pasta no GitHub; os slides de cada tema estão citados em [`desenvolvimento.md`](desenvolvimento.md#como-trabalhamos) e nas decisões. O índice antigo continua no histórico do git |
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
| ~~Entidades POO (`Entidade`, `Pessoa`, `Idoso`, …) com validação, `to_dict()` e auxiliares de data em UTC~~ | `classes.py` | ~~`api/`, sem mudança de interface~~ (trocado em 2026-12-03: os DAOs devolvem dicionários; ver [Fase 2](#esqueleto-ponta-a-ponta-fase-2-2026-12-03)) |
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
| Sem `STRICT`; `CHECK … GLOB` → `id_pulseira ~ '^[0-9a-f]{6}$'`; `CURRENT_TIMESTAMP` → `now()` | sintaxe do PostgreSQL; o índice parcial único e as regras de `ON DELETE` passam sem mudança |
| `tipo` e `estado` com `CHECK`, não `ENUM` (o plano do grupo citava `ENUM` ou tabela de domínio) | ver [Modelo de dados e contrato](#modelo-de-dados-e-contrato-fase-1-2026-12-03) |
| `alerta.tipo` corrigido: `vestivel_offline` → `pulseira_offline`, e entra `ajuda` | o `protocolo.md` do projeto mudou em 2026-11-17 e a tarefa ficou desatualizada |
| Placeholders `?`/`:nome` → `%s`/`%(nome)s`; `julianday(…)` → `EXTRACT(EPOCH FROM …)`; `date(x)` → `x::date`; `sqlite_master` → `to_regclass(…)` | dialeto e driver |
| Singleton `sqlite3` por thread → pool do psycopg 3 com `dict_row`; transações com `with conn.transaction():` | no psycopg 3, `with conn:` **fecha** a conexão ao sair, em vez de só delimitar a transação (armadilha ao portar `transferir` e `inserir_varios`) |
| `sqlite3.IntegrityError` lido pelo prefixo da mensagem → exceções do psycopg por SQLSTATE: 23505 (único) e 23503 (FK) → 409; 23514 (check) e 23502 (not null) → 400 | mapeamento estável, sem depender do texto da mensagem |
| `peewee`, `python-dotenv` e `watchdog` não vêm | estavam no `pyproject.toml` da tarefa sem uso |

### O que dá para melhorar no porte

- `_da_linha` de cada DAO carrega os objetos relacionados com uma consulta por relação (N+1): listar alertas faz
  várias consultas por alerta. Nas listas, trocar por JOIN.
- O README da tarefa dizia "Python 3.10 ou superior" e o `pyproject.toml` exigia 3.15; aqui a versão é uma só (3.12).

## Abordagem (2026-12-03)

Decidida pelo grupo em 2026-12-03, a partir das opções levantadas na Fase 0. O que é opcional fica para o fim.

| # | Decisão | Escolha | Por quê |
|---|---|---|---|
| D1 | Escopo do domínio no PostgreSQL | as 9 tabelas da tarefa, com a ingestão ponta a ponta antes do resto (Fase 2) | "bancos de dados" é critério de avaliação; o esquema já existe e só precisa do porte |
| D2 | Acesso ao PostgreSQL | DAO + SQL explícito com psycopg 3, sem ORM | padrão das aulas 6.1 e 8.1 ("sem SQLAlchemy"); reaproveita os DAOs da tarefa; a aula 12.1 usa SQLAlchemy só para trocar SQLite por PostgreSQL |
| D3 | Autenticação | uma `API_KEY` no cabeçalho `X-API-Key` (Fase 2); na Fase 5, chave por papel (administração, controlador, consulta) com 403 | o enunciado exige só a chave; a aula 11.1 (slides 32–33) mostra chave por sensor e matriz de permissões, que valorizam o critério "uso da chave" |
| D4 | Identificação do sensor pelo controlador | chave natural `site` + `quarto` + `tipo` + `lugar` | o controlador não precisa conhecer ids do servidor; é o endereçamento dos tópicos MQTT do projeto (`idoso/<site>/<quarto>/…`) |
| D5 | Envio | uma requisição HTTPie por leitura ou alerta; lote fica para o futuro | mais simples de implementar, testar e demonstrar; o volume de um quarto é pequeno |
| D6 | Servidor WSGI | gunicorn no contêiner da API | a aula 12.1 apresenta o gunicorn como servidor de aplicação; `flask run` é de desenvolvimento |
| D7 | Cadastro inicial | comando `flask popular` idempotente (o nome era `flask seed` até a Fase 2), com Faker (semente 42) na Fase 4, porte do `gerador_dados.py`; `sql/` só com a estrutura | reaproveita o gerador; dados coerentes entre si; o enunciado pede em `sql/` só a criação da estrutura |
| D8 | Relatório e diagramas | relatório em LaTeX (MiKTeX, como no projeto); MER e arquitetura em Mermaid nos `docs/` | formato que o grupo já usa; Mermaid é texto versionado e renderiza no GitHub. Como exportar as figuras para o PDF (não há Node na máquina) fica para a Fase 6 |
| D9 | Controladores no Compose | 2 (dois quartos, mesma imagem, variáveis diferentes) | mostra a API atendendo vários dispositivos; custa só um serviço a mais |

## Modelo de dados e contrato (Fase 1, 2026-12-03)

Decisões tomadas ao escrever [`api.md`](api.md), [`banco.md`](banco.md) e os DDLs de `sql/`.

| Decisão | Por quê |
|---|---|
| Tabelas renomeadas no porte: `gadget` → `pulseira` (`id_pulseira`), `evento_sensor` → `leitura` (`id_leitura`), `alerta.id_mqtt` → `alerta.id_origem` | nomes do domínio iguais às rotas (`/pulseiras`, `/leituras`) e ao MER do relatório; aqui não há MQTT |
| `tipo` e `estado` com `CHECK`, não `ENUM` | mesma sintaxe no SQLite e no PostgreSQL; o DDL pode rodar de novo (`CREATE TYPE` não tem `IF NOT EXISTS`); mudar a lista é trocar uma restrição |
| Leitura com **exatamente um** de `estado` e `valor` (a tarefa exigia pelo menos um) | temperatura tem valor; porta e presença têm estado; os dois juntos são erro |
| `leitura.valor` em `DOUBLE PRECISION`, não `REAL` | com `REAL`, a média do relatório de temperatura (calculada em double) dá `23.399999618530273` em vez de `23.4`; confirmado com um erro plantado no teste |
| `leitura.id_origem UUID UNIQUE`, com `DEFAULT gen_random_uuid()`, e `recebido_em` | o UUID vem do controlador e deduplica reenvios; o default serve ao cadastro inicial; `recebido_em` mostra a latência do envio |
| `alerta` ganha `detalhe`, `recebido_em` e `atualizado_em`; `UNIQUE (id_quarto, id_origem)` | o `detalhe` vem do protocolo do projeto; o alerta é atualizado pelo hub (upsert) e pelo atendimento |
| `site`, `codigo` e `lugar` só com `[a-z0-9_]` | são chaves naturais usadas pelo controlador; evita "Butantã" × "butanta" |
| Instantes no JSON em ISO 8601 com fuso (`2026-12-03T20:15:00Z`); a tarefa usava `AAAA-MM-DD HH:MM:SS` | fuso explícito; é o formato padrão de APIs; o SQLite do controlador guarda o mesmo texto |
| `POST /leituras` e `POST /alertas` idempotentes: o reenvio devolve **200** sem duplicar | entrega pelo menos uma vez (o controlador reenvia até ter confirmação) sem duplicata no servidor |
| Sensor, quarto ou pulseira não cadastrados no corpo → **400** | o erro está no corpo, não na URL; mesma regra do `referencia()` da tarefa |
| `POST /alertas` faz upsert; o `PUT /alertas` da tarefa sai | o hub informa o alerta e depois o encerramento; o cuidador encerra por `/alertas/<id>/resolucao` |
| DDLs com `IF NOT EXISTS`; o do PostgreSQL numa transação | podem rodar de novo sem erro; uma falha no meio não deixa o banco pela metade |
| Arquivos `sql/api_postgres.sql` e `sql/controlador_sqlite.sql` | um por banco, como pede o enunciado; o nome diz de quem é o banco |
| PostgreSQL 17 (`postgres:17-alpine`) | versão estável com suporte longo; a imagem 18 mudou o caminho do volume de dados, uma armadilha a evitar |
| SQLite do controlador com `hub` (uma linha), `sensor`, `leitura` e `alerta`, com colunas de envio (outbox) | os dados a transmitir ficam inteiros no SQLite, como pede o enunciado; o envio é retomável |
| uv com **um projeto** e um grupo de dependências por aplicação (`api`, `controlador`, `dev`), não um workspace | cada grupo vira o `requirements.txt` da pasta (`uv export --only-group`); mais simples que um workspace com pacotes |
| Testes com pytest: DDL do SQLite em memória; DDL do PostgreSQL contra um banco real indicado por `TESTE_DATABASE_URL` (pulado sem ela), num schema temporário | o teste de integração não toca nos dados do banco e roda igual contra o PostgreSQL do Compose |

## Esqueleto ponta a ponta (Fase 2, 2026-12-03)

Decisões tomadas ao escrever `api/`, `controlador/`, os Dockerfiles e o `docker-compose.yml`.

| Decisão | Por quê |
|---|---|
| Na API, os DAOs devolvem dicionários (`dict_row`) montados com JOIN, em vez das entidades POO da tarefa | as respostas precisam de campos de várias tabelas (`site`, `quarto`, `tipo`, `lugar`); evita o N+1 do `_da_linha`; a validação fica em `validacao.py`; o enunciado não pede POO |
| Pacotes `api/servidor` e `controlador/hub` | nomes em português, sem repetir o nome da pasta; o gunicorn sobe `servidor:criar_app()` e o controlador roda com `python -m hub` |
| Conexão por parâmetros `POSTGRES_*` (`make_conninfo`), não por URL | a senha pode ter qualquer caractere; as mesmas variáveis do `.env` servem ao contêiner `db` |
| Pool do psycopg por worker, aberto sem esperar o banco, com `check_connection` | a API sobe antes do banco ficar pronto e se recupera sozinha se ele reiniciar; enquanto isso, as rotas respondem 503 |
| Instantes no JSON sem fração de segundo | o formato do contrato e do SQLite do controlador |
| Cadastro inicial como `flask popular`, rodado pelo `CMD` do Dockerfile antes do gunicorn | nome em português, como o `popular.py` da tarefa; idempotente, pode rodar em toda subida, e a API nunca atende sem o cadastro |
| gunicorn com 2 workers e log de acesso no stdout | `docker compose logs api` mostra cada `POST /leituras` com o `User-Agent: HTTPie/3.2.4`: o uso do HTTPie fica visível |
| DDL do SQLite montado no contêiner do controlador (`./sql` → `/app/sql`), não copiado para a imagem | uma fonte só para o esquema, como o `db` faz com o DDL do PostgreSQL; o contexto de build de cada imagem continua sendo só a pasta dela |
| Imagens rodam com um usuário sem privilégio (`app`) | boa prática; o `/data` do controlador é criado com dono `app` para o volume herdar |
| SIGTERM tratado no controlador | no contêiner o processo é o PID 1, que ignora o SIGTERM sem tratador: o `docker stop` levaria 10 s (agora, 0,4 s) |
| HTTPie com `--check-status` e `--print=hb`; o resultado vem do código de saída e da linha de status | dá o código HTTP exato e a mensagem `{"erro"}`, que ficam no SQLite (`status_http`, `ultimo_erro`) |
| 401/403 mantêm a leitura pendente e param a rodada; 5xx e falha de rede também; os outros 4xx rejeitam | chave errada é erro de configuração, não do dado: corrigido o `.env`, tudo é enviado |
| 429 (2026-12-12) mantém pendente e aciona a espera, como o 5xx; no lote, o 429 não faz as leituras irem uma por uma | o 429 não diz nada do dado: o IP do controlador está bloqueado por chaves erradas (dele ou de outro cliente no mesmo IP, como hubs atrás do mesmo roteador). Tratado como "outro 4xx", o item virava `rejeitada` e nunca chegava ao PostgreSQL |
| A chave vai na linha de comando do HTTPie; o log a esconde (`X-API-Key:***`) | o HTTPie não lê cabeçalho de variável de ambiente; dentro do contêiner, só o próprio processo vê os argumentos |
| Banco local de um quarto recusa outro `SITE`/`QUARTO` | as pendentes seriam enviadas com o quarto errado |
| Sem chave, rota inexistente responde 401, não 404 | a autenticação vem antes do roteamento: quem não tem a chave não descobre quais rotas existem |
| `.env-example` só com os nomes, sem comentários | "apenas os nomes das variáveis" (enunciado §3) |
| Fixtures de teste em vez de `from conftest import …` | com `--import-mode=importlib`, o `conftest` não é importável pelo nome |

## Controlador completo (Fase 3, 2026-12-03)

Decisões tomadas ao escrever a simulação, os alertas e a espera do controlador, e a ingestão de alertas na API.

| Decisão | Por quê |
|---|---|
| O Faker sorteia tudo na simulação (tempos, tipos, desfechos) e gera os detalhes dos alertas; semente fixa por controlador no Compose | o enunciado sugere o Faker para popular o SQLite com dados fictícios; com semente, o comportamento é reprodutível e testável |
| Num banco local novo, `HISTORICO_HORAS` (1 h no Compose) de histórico fictício, com a mesma simulação em passos de 1 min | o SQLite já nasce com dados; o envio do histórico mostra o outbox sendo esvaziado aos poucos |
| Portas e presença geram leitura só quando mudam, com o instante da mudança; temperatura, uma por rodada | como o hub do projeto (estado por mudança); a temperatura contínua dá a série do relatório |
| Alerta de temperatura com histerese (abre em 25,5 °C, resolve em 25,0 °C); os outros sorteados (6 por hora), um de cada tipo por vez | o de temperatura segue o dado simulado; os sorteados exercitam todos os tipos do protocolo |
| Queda e ajuda: 30% cancelados pelo residente ("estou bem"); o resto fica ativo para o cuidador (rota de resolução, Fase 4) | é o fluxo do projeto: o hub não decide que alguém foi atendido |
| `id_origem` dos alertas: `<pulseira>-<n>` para queda e ajuda, com `n` continuando depois de reiniciar (contado no SQLite); `<tipo>-<instante>` para os outros | formato do protocolo do projeto; a contagem persistida evita colidir com o `UNIQUE` do SQLite |
| Alertas no SQLite com upsert: a mudança de estado volta o alerta a `pendente` | o outbox leva a mudança à API, que faz o upsert pelo (quarto, `id_origem`) |
| Alertas enviados antes das leituras; no máximo `LIMITE_POR_RODADA` (50) itens por rodada | o alerta é o dado urgente; o limite evita que um acúmulo grande pare a simulação |
| Espera exponencial do envio inteiro (10, 20, 40… até 300 s), não por linha; `proxima_tentativa_em` registra na linha quando será a nova tentativa | a falha é da API: a linha seguinte falharia igual; a ordem dos envios se mantém |
| Cadastro inicial com 3 idosos e pulseiras de MAC fixo (`a1b2c3` e `b2c3d4` no quarto101, `d4e5f6` no quarto102); nomes e datas pelo Faker (semente 42) | cada controlador precisa saber a pulseira do seu quarto, e a API recusa pulseira não cadastrada |
| Faker também no grupo `api` | para os nomes e as datas do cadastro inicial |
| `popular()` usa um cursor de tuplas | no contêiner a conexão vem do pool com `dict_row`, e nos testes não: o mesmo código serve aos dois |
| `POST /alertas`: o mesmo estado devolve 200 sem mudar nada, mesmo com outro `fim` (vale o já gravado) | o contrato não dizia; o primeiro encerramento é o que vale |
| O idoso do alerta é deduzido na API: o dono da pulseira; senão, o único ocupante do quarto | "processar" os dados recebidos (enunciado §2): o hub não sabe quem é o residente |
| Dois serviços de controlador no Compose com uma âncora YAML (`x-controlador`, `x-ambiente-controlador`) | a mesma imagem e a configuração comum num lugar só |
| O `.env-example` lista também as variáveis opcionais, em branco (valem os padrões) | documenta todas as variáveis que o sistema lê |

## API completa (Fase 4, 2026-12-04)

Decisões tomadas no porte das rotas e dos DAOs da tarefa para o psycopg 3.

| Decisão | Por quê |
|---|---|
| CRUD simples numa classe base (`TabelaDAO`) que monta o SQL com `psycopg.sql`, a partir dos nomes fixos de cada subclasse; consultas específicas com SQL por extenso | seis tabelas com o mesmo CRUD; os identificadores são escapados e nenhum vem da requisição (lista de permitidos, aula 6.1); os valores continuam como parâmetros |
| Id do corpo que aponta para um registro inexistente → 400 (conferido antes); violação de chave estrangeira no DELETE → 409 | o erro de referência está no corpo (regra da tarefa); o 409 do DELETE é "registro em uso" |
| Vaga conferida com o quarto travado (`SELECT … FOR UPDATE`) na admissão e na transferência | duas admissões simultâneas não lotam o quarto |
| `PUT /quartos` não aceita capacidade menor que o número de ocupantes (409) | regra nova: a tarefa permitia deixar um quarto com mais gente que a capacidade |
| Transferência com o campo `data` (a tarefa usava `dia`) e recusa data anterior à entrada no quarto atual (400) | nome igual ao do contrato; a data inválida daria um erro genérico do `CHECK` |
| Busca de idoso por parte do nome, sem diferenciar maiúsculas (`ILIKE`); a tarefa buscava o nome exato | é o que se espera de um filtro de busca |
| Resolução por cuidador de outra ILPI → 409 (a tarefa dava 400) | o corpo é válido; o conflito é com o estado do alerta, como diz o contrato |
| Filtros opcionais das listas no próprio SQL (`%(x)s IS NULL OR coluna = %(x)s`) | uma consulta só, parametrizada, sem montar texto conforme os filtros |
| Ocupantes do alerta pela data UTC do início | as datas do histórico seguem o calendário UTC, como os instantes |
| Cadastro inicial com a segunda ILPI (Residencial Vila Sônia, quartos 201 e 202, três residentes) e três cuidadores por ILPI (Faker) | dados para consultas, relatórios e para testar "cuidador de outra ILPI" |
| As tentativas do cadastro idempotente consomem números das sequências (a Vila Sônia ganhou o id 4 num banco que já existia) | é como o `ON CONFLICT DO NOTHING` funciona no PostgreSQL; os ids não precisam ser contínuos |

## Segurança (Fase 5, 2026-12-04)

| Decisão | Por quê |
|---|---|
| Chave por papel (D3, opção de papéis): `API_KEY` = administração (tudo), `API_KEY_CONTROLADOR` = só `POST /leituras` e `POST /alertas`, `API_KEY_CONSULTA` = só `GET`; fora do papel, 403 | a matriz de permissões da aula 11.1 (slides 32–33): processo automático não usa a chave de administrador; o painel só lê |
| Chave por papel, e não por controlador com hash no banco | os dois controladores fazem a mesma coisa; uma chave por dispositivo, com revogação, fica como evolução |
| As duas chaves novas são opcionais; os controladores usam a de controlador e, sem ela, a de administração (`${API_KEY_CONTROLADOR:-${API_KEY}}` no Compose) | um `.env` com só a `API_KEY` continua funcionando (reprodutibilidade) |
| Chaves iguais entre papéis impedem a partida; chave curta (< 16) só gera aviso | chave repetida tornaria o papel ambíguo; recusar chave curta poderia impedir quem só quer reproduzir |
| A chave recebida é comparada com todas as configuradas, sem parar na primeira | o tempo de resposta não revela com qual papel ela começa a coincidir |
| Matriz de testes gerada da lista de rotas da própria aplicação (`url_map`) | uma rota nova entra na verificação sem ninguém lembrar dela; a lista de rotas públicas também é conferida |
| Conferências automáticas do repositório em `tests/test_seguranca.py` (SQL só com parâmetros, por análise do código; `.env-example`; portas; contêineres sem root; `.env` fora do git) | o que a Fase 5 conferiu continua conferido a cada `pytest` |
| Corpo de até 64 KiB (`MAX_CONTENT_LENGTH`, 413) | o maior corpo esperado tem algumas centenas de bytes; evita abuso de memória |
| Limite de tentativas com chave errada (2026-12-11): `LIMITE_FALHAS_CHAVE` (20 no Compose) respostas 401 por minuto, por IP; depois, 429 com `Retry-After`, também para a chave certa, até a janela passar | a chave é a única autenticação, e sem limite dava para tentar chaves sem parar. Bloquear também a chave certa impede usar o 429 como resposta de "errou". Feito à mão em `autenticacao.py` (janela deslizante num `deque`), sem biblioteca nova. A contagem fica na memória de cada worker (o limite efetivo é até o dobro, com dois); com vários processos de verdade, ela iria para um armazenamento compartilhado (Redis). Desligado por padrão fora do Compose, porque os testes erram a chave centenas de vezes de propósito |
| Erros plantados em cada conferência (rota pública a mais, consulta podendo tudo, chave aceita por prefixo, SQL montado por f-string/format/%/+) | prova que os testes pegam o defeito que dizem pegar. O de prefixo **não** foi pego de primeira: a matriz passou a tentar pedaços da chave e a conferir o `compare_digest` |

## Entrega (Fase 6, 2026-12-04)

| Decisão | Por quê |
|---|---|
| Scripts auxiliares em Python, só com a biblioteca padrão (`subir.py`, `demonstrar.py`, `conferir.py`), em vez de `.sh` e `.ps1` | um arquivo por tarefa que roda em Windows, Linux e macOS; o curso é de Python |
| `demonstrar.py` usa o HTTPie de dentro do contêiner do controlador | quem reproduz só precisa de Docker e Python, sem instalar o HTTPie |
| `subir.py` cria o `.env` com valores aleatórios quando ele falta, e usa `docker compose up --wait` | um clone novo sobe com um comando; com o `.env` da entrega, ele é usado como está |
| `conferir.py` exige que tudo o que o controlador enviou esteja no PostgreSQL, mas aceita a mais o que veio de outros clientes e trata pendentes como informação | a demonstração e o HTTPie manual gravam direto na API; com os controladores rodando, sempre pode haver uma leitura esperando a próxima rodada. Um erro plantado (leitura apagada no PostgreSQL) foi pego |
| Diagrama de arquitetura de cima para baixo, com rótulos curtos | na largura da página, a versão da esquerda para a direita deixava o texto com uns 4 pt |
| MER do relatório em TikZ, gerado dos DDLs (`relatorio/gerar_mer.py`), na notação da aula 4.2 | o MER do Mermaid, com 9 tabelas, ficaria com texto de uns 4 pt na página; o TikZ usa a fonte do documento e não diverge do esquema. O Mermaid continua em `banco.md` para o GitHub |
| A figura da arquitetura é exportada pelo navegador (`relatorio/exportar_figura.py`), com rótulos em texto SVG | não há Node na máquina para o exportador oficial do Mermaid; rótulos em HTML fariam o navegador bloquear a conversão para PNG |
| O relatório tem o link e a equipe em macros no topo (`\repositorio`, `\equipe`) | o repositório no GitHub e a ordem dos NUSPs ainda não estão definidos |

## Testes com o Postman (2026-12-07)

| Decisão | Por quê |
|---|---|
| Coleção do Postman (formato v2.1) em `postman/`, além do pytest e do HTTPie | testa a API no ar, de fora, como um cliente qualquer; o grupo pode importá-la no aplicativo e explorar as rotas. O HTTPie continua sendo o que o controlador usa (exigência do enunciado) |
| Asserções tiradas de [`api.md`](api.md), não do código | um teste que repete a implementação aprova o defeito dela |
| A coleção cria uma ILPI própria (`site` = `pm_<tempo>`) e a apaga no fim | roda contra o banco da demonstração sem depender de ids nem deixar sobras |
| Os testes de 403 mandam corpo vazio | se a matriz de papéis quebrar, o teste falha sem gravar nada. No erro plantado (chave de administração no lugar da do controlador), um POST com corpo válido chegou a criar uma ILPI |
| `testar_postman.py` lê as chaves do `.env` e passa `--no-report-events` | as chaves não ficam em arquivo nem na saída; a execução não sai da máquina |
| O ambiente versionado (`postman/ilpi.postman_environment.json`) tem as chaves em branco | o mesmo princípio do `.env-example` |
| Sem teste novo no pytest | o relatório entregue cita a contagem do pytest (189); a coleção é uma verificação à parte, de ponta a ponta |
| A coleção entra na seção Verificação do relatório (PDF e ZIPs refeitos em 2026-12-07) | mostra um teste do contrato feito de fora da aplicação; o relatório continua com 4 páginas |
| Sem o Postman CLI, o `testar_postman.py` roda a coleção no Newman, num contêiner da imagem oficial `postman/newman` (2026-12-09) | quem reproduz quase nunca tem o Postman CLI; o resto do projeto só pede Docker e Python (o `demonstrar.py` usa o HTTPie que já está no contêiner do controlador). O Newman roda o mesmo arquivo v2.1, na rede do Compose, e dá o mesmo resultado. Com o Postman CLI instalado, ele continua sendo o usado (o relatório o cita) |

## Melhorias (2026-12-08)

Levantadas ao ligar este banco à central do projeto integrativo ([`pendencias.md`](pendencias.md)), feitas primeiro
numa branch à parte (`melhorias`) e depois trazidas para a `main`.

| Decisão | Por quê |
|---|---|
| ~~Tudo numa branch à parte; a `main`, o relatório e os ZIPs ficam como entregues~~ (trocado em 2026-12-08) | o relatório descrevia o sistema entregue (MER gerado dos DDLs, 189 testes, rotas); mudar a `main` sem refazê-lo deixaria relatório e repositório divergentes |
| Na `main`, com o relatório refeito (decisão do grupo, 2026-12-08) | o código atende a todos os requisitos do enunciado; com o relatório atualizado (MER com as 13 tabelas, figura com o painel, rotas, fluxo do controlador e verificação), repositório e PDF voltam a coincidir. Merge por fast-forward. Quem já tiver entregue um ZIP anterior reenvia |
| Relatório em 5 páginas: a tabela de rotas pode quebrar entre páginas (`xltabular`) e os MERs ficam na seção deles (`[H]`, o do SQLite antes do do PostgreSQL) | com 22 linhas, a tabela não cabia no fim de uma página e transbordava; e, como ela ocupava a página seguinte inteira, os MERs flutuavam para depois da Verificação |
| `alerta.detalhe` em `JSONB`, aceitando objeto ou texto | o hub do projeto manda um objeto (`{"a2", "prob"}` na queda); em `JSONB` a P(queda) é consultável direto. O texto continua aceito, para clientes antigos |
| Estado `reconhecido` só pela API; o hub continua com ativo, resolvido e cancelado | é o protocolo do projeto: o hub não sabe de cuidador. Reenviar `ativo` de um alerta reconhecido não muda nada |
| O atendimento à parte do estado (`atendido_em`, `id_cuidador`) | antes, "resolvido" misturava "a condição acabou" (hub) e "um cuidador atendeu"; se o hub encerrasse antes, a resolução do cuidador dava 409 e o atendimento sumia do relatório. Agora o cuidador registra o atendimento sem mudar o estado nem o fim do hub |
| Auditoria numa tabela própria (`alerta_evento`), com origem hub ou cuidador | o alerta guarda só o estado atual; a sequência (aberto, reconhecido, resolvido, atendido) e quem fez cada passo ficam nos eventos, ordenados pelo instante em que aconteceram |
| Reconhecimento e atendimento pela chave de administração, como a resolução | um papel "cuidador" pediria autenticação de pessoas (fora do escopo, aula 11.1 usa HTTP Basic para isso); fica anotado em Futuro |
| O dia do histórico e dos ocupantes no fuso da ILPI (`FUSO_HORARIO`, padrão `America/Sao_Paulo`) | entre 21h e 24h em São Paulo, o dia UTC já é o seguinte: uma transferência às 22h ficava com a data de amanhã. Os instantes continuam em UTC. `tzdata` nas dependências, porque o Windows não tem a base de fusos |
| Estado do hub e da pulseira: só o último, por `POST /estados/hub` e `/estados/pulseira` | é o que o painel e a central precisam; as séries ficam no InfluxDB do projeto. Um estado mais antigo que o gravado (reenvio fora de ordem) é ignorado |
| Envio em lote das leituras (`POST /leituras/lote`), um savepoint por leitura | uma requisição por rodada em vez de dezenas; cada leitura tem o próprio resultado, e uma recusada não desfaz as outras. Lote recusado por inteiro (ex.: 413) vai uma por uma, para nenhuma leitura ser rejeitada pelo erro do lote |
| Chave por dispositivo no banco, como SHA-256, com o prefixo `disp_` | a chave de alta entropia não precisa de sal; o banco só reconhece, não guarda. O prefixo evita ir ao banco por qualquer chave errada (e mantém os testes de 401 sem banco). A do controlador fica presa a um quarto: um hub vazado não envia dados de outros quartos |
| Revogar sem apagar (`revogada_em`) | a lista continua mostrando que a chave existiu e quando deixou de valer |
| Retenção das leituras pela API (`flask expurgar`, `RETENCAO_LEITURAS_DIAS`, 90 dias no Compose), na partida | o banco não cresce sem fim; rodar na partida dispensa um agendador. Vazia, não apaga nada |
| Retenção também agendada (2026-12-11): contêiner `expurgo`, com a imagem da API, roda o mesmo `flask expurgar` a cada `INTERVALO_EXPURGO_HORAS` (24 no Compose) | só na partida, uma API que fica meses no ar nunca apagava nada. Um contêiner à parte mantém uma responsabilidade por contêiner e reaproveita o comando e a imagem, sem cron nem biblioteca nova; `init: true` faz o `docker stop` encerrar o laço na hora |
| Expurgo da fila do controlador uma vez por hora (`RETENCAO_FILA_DIAS`, 7 dias), com a numeração dos alertas em `hub.seq_alertas` | o SQLite guardava o enviado para sempre. Contar as linhas para numerar os alertas repetiria números já enviados depois do expurgo |
| Esquema conferido na partida (API e controlador) | o initdb só roda com o volume vazio: num volume antigo, a API e o controlador param com uma mensagem clara (recriar o volume) em vez de falhar no meio |
| Painel de leitura como quinto contêiner (Flask), cliente da API com a chave de consulta | é o "painel de leitura" para o qual o papel de consulta foi pensado; não fala com o banco (um banco por serviço). Sem login: publicado só em `127.0.0.1` |
| TLS opcional, por um arquivo de Compose à parte e uma autoridade local | a API não sai da máquina; quando sair, o mesmo código fala HTTPS. O certificado é conferido pelos clientes (HTTPie `--verify`, painel, Postman `--ssl-extra-ca-certs`). Os certificados ficam em `certs/`, fora do git |
| Pilha de teste da branch com outro nome de projeto (`COMPOSE_PROJECT_NAME=ilpi-melhorias`) | a verificação não tocou nos volumes da `main` |
