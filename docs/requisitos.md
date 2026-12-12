# Requisitos

Rastreabilidade do enunciado ([`relatorio/enunciado.pdf`](../relatorio/enunciado.pdf)): cada exigência vira um
requisito com **como verificar** e **situação**. Antes de fechar uma fase ou preparar a entrega, confira esta lista;
na entrega, todos os RE têm de estar *atendidos*. O que falta está em [`pendencias.md`](pendencias.md).

Situação: *pendente*, *parcial*, *atendido (data; como foi verificado)*, *em aberto* (depende de decisão).

## Requisitos do enunciado (RE)

| ID | Requisito | Origem | Como verificar | Situação |
|---|---|---|---|---|
| RE01 | Controlador simulado: os dados a transmitir ficam num banco **SQLite** | §2 | DDL em `sql/`; `sqlite3` no volume do controlador mostra as linhas geradas | atendido (2026-12-03): o controlador grava as leituras em `/data/controlador.db` antes de enviar; conferido no contêiner (ponta a ponta) |
| RE02 | Um script Python lê o SQLite e usa **obrigatoriamente o HTTPie** para as requisições à API | §2 | o envio chama o executável `http`; logs do controlador mostram as chamadas; teste no PC com processo falso | atendido (2026-12-03): `hub/envio.py`; log de acesso da API com `User-Agent: HTTPie/3.2.4` (ponta a ponta) |
| RE03 | *(opcional)* Faker em script Python popula o SQLite com dados fictícios | §2 | gerador com Faker; contagem de linhas depois da geração | atendido (2026-12-03): `hub/simulacao.py` sorteia com o Faker, e um banco novo nasce com 1 h de histórico fictício (cerca de 100 leituras por controlador) |
| RE04 | API REST em **Python com Flask** recebe, processa e armazena os dados enviados pelo controlador | §2 | ponta a ponta: a leitura enviada aparece no PostgreSQL | atendido (2026-12-03, ponta a ponta): leituras e alertas; a API ainda deduz o idoso do alerta. Desde 2026-12-04 a API também consulta, cadastra, resolve alertas e gera relatórios |
| RE05 | Banco da aplicação relacional, preferencialmente **PostgreSQL** | §2 | serviço `db` com PostgreSQL; DDL em `sql/` | atendido (2026-12-03): serviço `db` (`postgres:17-alpine`) com o DDL de `sql/` (ponta a ponta) |
| RE06 | O SQLite é usado **localmente no contêiner do controlador** | §2 | o arquivo fica num volume só do controlador; nenhum outro serviço o acessa | atendido (2026-12-03): volumes `dados_controlador_101` e `dados_controlador_102`, um em cada controlador |
| RE07 | **Docker Compose** com no mínimo três contêineres: controlador, API e banco | §2 | `docker compose ps` mostra os serviços rodando e saudáveis | atendido (2026-12-03): 4 contêineres, `db` e `api` saudáveis, `controlador-101` e `controlador-102` rodando (ponta a ponta). Desde 2026-12-08, 5 (mais o `painel`), os cinco saudáveis numa reprodução limpa; desde 2026-12-12, 6 (mais o `expurgo`) |
| RE08 | **API Key obrigatória** nas requisições à API REST | §2 | sem chave ou com chave errada → 401; com a chave → 2xx (testes no PC e HTTPie) | atendido (2026-12-03): testes no PC e HTTPie do host contra o Compose. Desde 2026-12-04, a matriz de testes cobre todas as rotas, tirada da própria aplicação, inclusive com pedaços da chave |
| RE09 | *(a critério do grupo)* autenticação por usuário e controle de acesso | §2 | chave por papel: administração, controlador (só envia) e consulta (só lê), com 403 fora do papel (decisão D3) | atendido (2026-12-04): matriz de permissões testada em todas as rotas (testes no PC e integração) e pelo HTTPie do host |
| RE10 | Um **único repositório GitHub** | §3 | URL do repositório no relatório | atendido (2026-12-04): https://github.com/HenriqueSantiagoUSP/Trabalho-Pratico-Integracao-de-Sistemas |
| RE11 | Uma **subpasta por aplicação** com código-fonte, `Dockerfile`, `requirements.txt` e demais configurações e dependências | §3 | `api/` e `controlador/` com os três itens; cada imagem é construída só com o conteúdo da própria pasta | atendido (2026-12-03): `build: ./api` e `build: ./controlador` |
| RE12 | Uma **subpasta de SQLs**, com um arquivo de criação da estrutura de **cada banco** utilizado | §3 | `sql/` com um arquivo para o PostgreSQL e um para o SQLite; ambos rodam limpos num banco vazio | atendido (2026-12-03): `sql/api_postgres.sql` e `sql/controlador_sqlite.sql`, testados duas vezes seguidas (testes no PC e integração) |
| RE13 | Na raiz: `docker-compose.yml`, `README.md`, `.env-example` e scripts auxiliares de execução | §3 | `git ls-files` na raiz | atendido (2026-12-04): `docker-compose.yml`, `README.md`, `.env-example` e os scripts `subir.py`, `demonstrar.py` e `conferir.py`; desde 2026-12-07/08, também `testar_postman.py`, `gerar_certificados.py` e o `docker-compose.tls.yml` opcional |
| RE14 | `README.md` descreve o sistema, as tecnologias e como reproduzir a execução, com **exemplos de requisições HTTPie** | §3 | reprodução limpa seguindo só o README; cada exemplo HTTPie roda e dá o resultado descrito | atendido (2026-12-04): cada exemplo rodado contra o Compose; clone novo com `subir.py`, `demonstrar.py` (16 passos) e `conferir.py`. De novo em 2026-12-08, com as melhorias: clone novo da `main`, `subir.py --do-zero`, `demonstrar.py` com 25 de 25 passos, `conferir.py` e `testar_postman.py` (306 de 306) |
| RE15 | `.env-example` contém **apenas os nomes** das variáveis, com valores em branco (ex.: `API_KEY=`) | §3 | toda linha não comentada termina em `=` | atendido (2026-12-03): `API_KEY=`, `POSTGRES_DB=`, `POSTGRES_USER=`, `POSTGRES_PASSWORD=` |
| RE16 | **Sem `.env` e sem credenciais reais** no GitHub | §3 | conferência de segredos de [`desenvolvimento.md`](desenvolvimento.md#git) antes de todo push | atendido (2026-12-04): os valores do `.env` procurados em todas as revisões antes do push, sem nenhuma ocorrência |
| RE17 | ZIP **individual** `Nome_Completo_Do_Aluno.zip` com o `.env` preenchido e o relatório PDF | §4 | conferência antes do envio | pronto (2026-12-04): os três em `entrega/` (fora do git), refeitos em 2026-12-12 com o nome completo de cada um (`Dimitri_de_Moura_Garcia.zip`); falta cada integrante enviar o seu |
| RE18 | Relatório PDF com **no máximo cinco páginas** | §4 | `pdfinfo` (Git Bash) | atendido (2026-12-04): 4 páginas no PDF final; 5 páginas no refeito em 2026-12-08 (com as melhorias) e no de 2026-12-12 (expurgo e 429) |
| RE19 | Relatório: link para o repositório GitHub e descrição do sistema | §4 | leitura do PDF | atendido (2026-12-04): o link na primeira página |
| RE20 | Relatório: **MER** dos bancos utilizados (PostgreSQL e SQLite) | §4 | coincide com `sql/` e [`banco.md`](banco.md) | atendido (2026-12-04): MER dos dois bancos no relatório, gerado dos DDLs; refeito em 2026-12-08 com as 13 tabelas do PostgreSQL e as 5 do SQLite |
| RE21 | Relatório: **diagrama de arquitetura** com aplicações, contêineres, bancos, interfaces e protocolos de comunicação | §4 | coincide com [`arquitetura.md`](arquitetura.md) e com o `docker-compose.yml` | atendido (2026-12-04): figura exportada do Mermaid de `arquitetura.md`; exportada de novo em 2026-12-08, com o painel, e a tabela de interfaces com o painel e o TLS; de novo em 2026-12-12, com o `expurgo` na figura e na tabela |
| RE22 | Relatório: **endpoints** (métodos HTTP, finalidades, autenticação) e o **fluxo de armazenamento local e transmissão** do controlador | §4 | coincide com [`api.md`](api.md) e com o código do controlador | atendido (2026-12-04): seções 4 e 5 do relatório; refeitas em 2026-12-08 com as rotas novas, as chaves por dispositivo e o fluxo com estados, lote e expurgo; em 2026-12-12, o 429 na autenticação e a retenção agendada no fluxo |
| RE23 | O **mesmo PDF** (nome e conteúdo) em todos os ZIPs, com o nome `Trabalho_Pratico_Fundamentos_Piloto_A_NUSP1_NUSP2_NUSP3.pdf` e os NUSPs na mesma ordem | §4 | hash do PDF igual entre os integrantes; nome conferido ([`relatorio/README.md`](../relatorio/README.md)) | atendido (2026-12-04): `relatorio/Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf`, o mesmo arquivo nos três ZIPs (conferido byte a byte) |

## Não funcionais (RNF)

| ID | Requisito | Meta | Como medir | Situação |
|---|---|---|---|---|
| RNF01 | **Reprodutibilidade**: clone limpo + `.env` preenchido a partir do `.env-example` + um comando sobem tudo | nenhum passo fora do README | reprodução limpa numa pasta nova, com os volumes apagados | atendido (2026-12-04): clone novo, sem `.env`, projeto Compose próprio; `subir.py`, `demonstrar.py` e `conferir.py` sem nenhum passo extra; de novo em 2026-12-08, com as melhorias (clone novo da `main`, `.env` da entrega, projeto Compose próprio) |
| RNF02 | **Ordem de subida**: a API só atende com o banco pronto; o controlador começa a enviar com a API pronta | subida do zero sem erro, 3 vezes seguidas | `healthcheck` + `depends_on` por saúde; logs | atendido (2026-12-04): três subidas do zero, nas Fases 2, 3 e 4, sem erro |
| RNF03 | **Entrega confiável**: nenhuma leitura perdida ou duplicada se a API cair e voltar | linhas no PostgreSQL = linhas marcadas como enviadas no SQLite | derrubar a API, deixar o controlador gerar, religar, comparar as contagens | atendido (2026-12-03): API parada 40 s e religada; SQLite × PostgreSQL conferidos item por item nos dois quartos (leituras por `id_origem`; alertas com estado e fim); de novo em 2026-12-08, com o envio em lote: API parada 40 s e religada, pendentes zerados em ~10 s, `conferir.py` "tudo confere" |
| RNF04 | **Segurança**: SQL sempre parametrizado; chave comparada com `compare_digest`; chave e senhas só por variável de ambiente; portas publicadas só em `127.0.0.1` | nenhuma ocorrência fora do padrão | revisão de código, testes de autenticação, `docker compose ps` | atendido (2026-12-04): `tests/test_seguranca.py` (SQL só com parâmetros, portas em 127.0.0.1, `.env` fora do git, contêineres sem root), injeção de SQL testada pela API, nenhuma chave nos logs |
| RNF05 | **Erros padronizados**: corpo `{"erro": "..."}` com o código HTTP correto (400, 401, 403, 404, 409) | todas as rotas | testes | atendido (2026-12-04): testes de integração de cada rota conferem o corpo `{"erro"}` e o código; o 403 só existirá se a Fase 5 criar papéis |
| RNF06 | **Documentação** coerente: README, [`api.md`](api.md) e o código descrevem as mesmas rotas | nenhuma divergência | conferência na Fase 6 | atendido (2026-12-04): exemplos do README rodados; matriz de rotas tirada da aplicação |

## Critérios de avaliação (enunciado §5)

| Critério | Onde se atende |
|---|---|
| Integração | RE04, RE07, RNF02, RNF03 |
| Arquitetura | RE21, [`arquitetura.md`](arquitetura.md) |
| Bancos de dados | RE05, RE06, RE12, RE20 |
| API REST | RE04, RE22, RNF05, [`api.md`](api.md) |
| Uso da chave de API | RE08, RNF04 |
| Simulação do controlador | RE01, RE02, RE03, RE06, RNF03 |
| Conteinerização | RE07, RE11 |
| Documentação | RE13, RE14, RE15, RE19–RE22, RNF06 |
| Reprodutibilidade | RE14, RE15, RNF01 |
