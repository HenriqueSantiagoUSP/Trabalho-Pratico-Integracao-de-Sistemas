# Desenvolvimento

Como o grupo trabalha neste repositório: regras de documentação, git, ambiente e comandos. A fase atual está em
[`estado.md`](estado.md) e o que falta em [`pendencias.md`](pendencias.md).

## Como trabalhamos

- **Documentação nunca atrás do código.** Mudou algo em relação ao plano (arquitetura, contrato, esquema,
  requisitos)? Atualize na mesma tarefa todos os documentos afetados e registre a mudança e o porquê em
  [`decisoes.md`](decisoes.md).
- **Registro de etapa:** [`estado.md`](estado.md) é o único lugar que diz em que fase o trabalho está. Ao fim de cada
  tarefa, atualize a fase atual, o que foi feito e **como foi verificado** (níveis definidos lá: testes no PC,
  integração, ponta a ponta, reprodução limpa), com uma entrada datada no diário. Não declare "ponta a ponta" o que
  só passou no pytest.
- **Lista do que falta:** [`pendencias.md`](pendencias.md) é a única lista de pendências; não as repita em outro
  arquivo. Ao fim de toda tarefa:
  - marque como `[x]` o que ficou pronto e mova para "Concluído" (no topo), com a data e como foi verificado;
  - acrescente na seção certa o que surgiu;
  - ajuste os itens que mudaram de escopo.

  Um item só é concluído quando o critério dele foi cumprido.
- **Contrato e esquema:** `api.md` é a fonte única das rotas, payloads, códigos e autenticação; muda no mesmo commit
  que o código da API **e** do controlador. Os DDLs em `sql/` são a fonte única do esquema; `banco.md` os descreve e
  traz o MER. Se código e documento divergirem, aponte a divergência em vez de escolher um lado em silêncio.
- **Enunciado primeiro:** antes de fechar uma fase ou preparar a entrega, confira [`requisitos.md`](requisitos.md).
  Requisito do enunciado em conflito com `docs/` ou com o código: aponte o conflito antes de seguir.
- **Aulas:** antes de escrever rotas Flask, API Key, DAO/SQL, Dockerfile ou Compose, siga o padrão do slide da
  aula correspondente (8.1 Flask, 11.1 API Key, 6.1 e 8.1 DAO/SQL, 12.1 Docker e Compose). Os slides ficam só
  no disco de cada um. Onde o slide não cobre, decida e registre em [`decisoes.md`](decisoes.md).
- **Segredos:** nunca versione `.env`, senha, chave de API ou o ZIP da entrega. O `.env-example` tem **só os nomes**
  das variáveis, com valor em branco (`API_KEY=`), como exige o enunciado.
- **Testes:** lógica pura (validação, regras do controlador, montagem do comando HTTPie, mapeamento de erros) tem
  testes no PC. Ao mudá-la, rode os testes e acrescente casos.
- **Estilo:** código Python em português (identificadores, docstrings, mensagens), como na tarefa python sql e no
  projeto integrativo; PEP 8; SQL sempre parametrizado, nunca montado com f-string. Documentação em pt-BR.

## Git

- Branch única `main`.
- Mensagens em pt-BR: assunto `Área: o que mudou` (sem prefixos do tipo `feat:` e sem ponto final), corpo com o quê
  e o porquê, terminando com um parágrafo **"Verificado: …"**.
- Um commit por tarefa concluída e verificada: código, docs, `estado.md` e `pendencias.md` juntos.
- **Antes de todo push**, confira que nenhum `.env` entrou no histórico (a busca tem de voltar vazia):
  ```
  git log --all --name-only --format= | Select-String -Pattern '(^|/)\.env$'
  ```
- Arquivos de texto com fim de linha LF (`.gitattributes`). Ao editar por script, preserve-o (em Python,
  `open(..., newline="")`; `Path.write_text` grava CRLF no Windows). Confira com `git ls-files --eol`.

## Ambiente

Desenvolvimento no Windows 11 (PowerShell), com Docker Desktop (Compose v2+) e [uv](https://docs.astral.sh/uv/).
Não é preciso instalar Python, PostgreSQL nem HTTPie à parte: o uv baixa o Python 3.12 e as dependências, e o
PostgreSQL roda em contêiner. Sem o uv, o pip monta o mesmo ambiente, com o Python 3.12 instalado na máquina
([Com pip](#com-pip-sem-o-uv)).

| Serviço | Dentro da rede do Compose | No host |
|---|---|---|
| API | `http://api:5000` (com TLS, `https://`) | `http://127.0.0.1:5000` (com TLS, `https://`) |
| Painel de leitura | `http://painel:5000` | `http://127.0.0.1:5002` |
| PostgreSQL | `db:5432` | `127.0.0.1:5433` |

- **PostgreSQL na 5433 do host:** um PostgreSQL instalado na máquina ocupa a porta padrão 5432 (é o caso da máquina
  de desenvolvimento). Ao conectar do host (testes de integração, `psql`), use a 5433, senão a conexão vai para o
  banco local.
- **API na 5000 do host:** a 8080 usada no slide estava ocupada na máquina de desenvolvimento.
- **Painel na 5002 do host:** a 5001 fica livre para a cópia desta API que roda no Compose do projeto integrativo.
- Portas publicadas só em `127.0.0.1`: nada fica exposto na rede local.
- **HTTPie no host:** `uv run http …` (grupo `dev`) ou `http …`, no ambiente do pip. No contêiner do controlador ele
  vem do `requirements.txt`.
- **Postman CLI** (opcional): [instalação](https://learning.postman.com/docs/postman-cli/postman-cli-installation/). Não
  precisa de login para rodar a coleção do repositório. Sem ele, o `testar_postman.py` roda a coleção no Newman, num
  contêiner (`postman/newman:6-alpine`, baixada na primeira vez).
- **openssl** (opcional, só para `gerar_certificados.py`, o TLS): vem com o Git para Windows (rode pelo Git Bash), o
  macOS e as distribuições Linux.

## Python com uv

O uv gerencia o ambiente de desenvolvimento no host: `pyproject.toml` e `uv.lock` na raiz, `.venv` local (quem
preferir o pip tem o mesmo ambiente: [Com pip](#com-pip-sem-o-uv)). Os
contêineres **não** usam uv: instalam pelo `requirements.txt` de cada aplicação, gerado do `uv.lock`, para que as
versões sejam as mesmas do host. Python **3.12** nos dois lados (`.python-version` e `python:3.12-slim`).

As dependências ficam em grupos no `pyproject.toml`, um por aplicação: `api`, `controlador`, `painel` e `dev`
(pytest, ruff e os três anteriores; é o instalado por padrão).

```
uv sync                     # cria/atualiza o .venv (Python 3.12 baixado pelo uv) com o grupo dev
uv run pytest               # testes (os de integração são pulados sem TESTE_DATABASE_URL)
uv run ruff check .         # estilo (PEP 8 e afins)
uv run http --version       # HTTPie do host
```

**Mudou uma dependência?** Edite o grupo no `pyproject.toml` (ou `uv add --group api <pacote>`), rode `uv lock` e
regenere os três `requirements.txt`, que são o que os contêineres instalam. Commit de todos juntos:
```
uv export --only-group api --no-hashes --no-emit-project -o api/requirements.txt
uv export --only-group controlador --no-hashes --no-emit-project -o controlador/requirements.txt
uv export --only-group painel --no-hashes --no-emit-project -o painel/requirements.txt
uv export --only-group dev --no-hashes --no-emit-project -o requirements-dev.txt
```
`tests/test_dependencias.py` falha se algum `requirements` ficar com versões diferentes das do `uv.lock`.

### Com pip, sem o uv

O `requirements-dev.txt` da raiz é o grupo `dev` exportado do `uv.lock`: as mesmas versões do uv, para montar o
ambiente só com o pip, num ambiente virtual. Precisa do Python 3.12 (o dos contêineres; o `psycopg-binary` não tem
pacote pronto para versões mais novas).
```
py -3.12 -m venv .venv                 # Windows (Linux e macOS: python3.12 -m venv .venv)
.venv\Scripts\activate                 # Linux e macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                                 # testes (os de integração são pulados sem TESTE_DATABASE_URL)
ruff check .                           # estilo
http --version                         # HTTPie do host
```
Daí em diante, os comandos deste documento valem sem o `uv run` na frente. Para mudar uma dependência, o caminho
continua sendo o `pyproject.toml` e o `uv lock`, com os `requirements` regenerados (acima): editar só o
`requirements-dev.txt` faz o `tests/test_dependencias.py` falhar.

## Testes

| Onde | O quê | Como rodar |
|---|---|---|
| `tests/` | DDLs de `sql/` (o do SQLite em memória; o do PostgreSQL num schema temporário de um banco real), as conferências de segurança do repositório (SQL só com parâmetros, `.env-example`, portas, `.env` fora do git) e as versões dos `requirements` iguais às do `uv.lock` | `uv run pytest` (ou `pytest`, no ambiente do pip) |
| `api/tests/`, `controlador/tests/`, `painel/tests/` | testes de cada aplicação (a partir da Fase 2); o que as melhorias de 2026-12-08 acrescentaram à API está em `api/tests/test_melhorias.py` | `uv run pytest` |
| `postman/` | coleção do Postman: o contrato de [`api.md`](api.md) contra a API no ar (Compose), de fora, como um cliente; cria uma ILPI própria e a apaga no fim | `python testar_postman.py` (Postman CLI no host ou, sem ele, Newman em contêiner) |

Os testes de integração (PostgreSQL) só rodam com a variável `TESTE_DATABASE_URL`. Eles criam um schema próprio e o
apagam no fim, sem tocar no resto do banco. Para rodá-los sem o Compose, suba um PostgreSQL descartável na 5433
(PowerShell):
```
$senha = [guid]::NewGuid().ToString('N')
docker run -d --rm --name pg-teste -e POSTGRES_PASSWORD=$senha -p 127.0.0.1:5433:5432 postgres:17-alpine
$env:TESTE_DATABASE_URL = "postgresql://postgres:$senha@127.0.0.1:5433/postgres"
uv run pytest
docker stop pg-teste        # o --rm apaga o contêiner
```
Espere alguns segundos entre o `docker run` e o `pytest` (o PostgreSQL inicializa duas vezes na primeira subida).

Para conferir que um teste pega o defeito que diz pegar, **plante o erro** numa cópia (por exemplo, troque
`DOUBLE PRECISION` por `REAL` no DDL), veja o teste falhar e restaure o arquivo. Erro plantado em dados (uma
leitura apagada no PostgreSQL, por exemplo) também se desfaz no fim: senão a próxima conferência acusa a sobra.

**Coleção do Postman:** a fonte é `postman/ilpi.postman_collection.json` (formato v2.1). Para mudá-la, edite no
aplicativo do Postman e exporte por cima do arquivo, ou edite o JSON. As asserções saem de [`api.md`](api.md),
não do código. Ao exportar o ambiente, deixe as chaves em branco. O `testar_postman.py` usa o Postman CLI, se
estiver no PATH, com `--no-report-events`, para a execução não sair da máquina; senão (ou com `--newman`), roda o
Newman num contêiner descartável na rede da API (`docker compose ps -q api` → `docker inspect`), com `postman/` só
para leitura, contra `http://api:5000`. O `-i "pasta"` do Postman CLI vira `--folder "pasta"` no Newman.

## Docker Compose

**Scripts auxiliares da raiz** (Python 3.10+, só a biblioteca padrão): `python subir.py` (cria o `.env` com valores
aleatórios se ele faltar, sobe tudo com `--wait`; `--do-zero` apaga os volumes antes; `--tls` sobe com o
`docker-compose.tls.yml`), `python demonstrar.py` (roteiro da API com o HTTPie de dentro do contêiner
`controlador-101`, com o código esperado de cada passo; segue o TLS, se ligado) e `python conferir.py` (compara o
SQLite de cada controlador com o PostgreSQL, item por item). Fora do Compose, `python testar_postman.py` roda a
coleção do Postman contra a API no ar ([Testes](#testes); `--tls` com HTTPS) e `python gerar_certificados.py` cria os
certificados do TLS em `certs/` (fora do git).

**Primeira vez:** crie o `.env` a partir do `.env-example` e preencha os quatro obrigatórios: `API_KEY`,
`POSTGRES_DB`, `POSTGRES_USER` e `POSTGRES_PASSWORD`. Recomendado também: `API_KEY_CONTROLADOR` e `API_KEY_CONSULTA`
(papéis em [`api.md`](api.md#autenticação); diferentes entre si). Cada chave pode ser qualquer texto longo
(`uv run python -c "import secrets; print(secrets.token_urlsafe(32))"`). Use a mesma senha do `POSTGRES_PASSWORD`
desde a primeira subida: o PostgreSQL só a lê com o volume vazio.

As outras podem ficar em branco; aí valem os padrões:

| Variável | Padrão | O que é |
|---|---|---|
| `INTERVALO` | 10 | segundos entre rodadas de cada controlador |
| `HISTORICO_HORAS` | 1 | horas de histórico fictício gerado num banco local novo |
| `ALERTAS_POR_HORA` | 6 | média de alertas sorteados por controlador, além dos de temperatura |
| `LIMITE_POR_RODADA` | 50 | itens enviados por rodada, no máximo |
| `ENVIO_EM_LOTE` | 1 | 1: as leituras da rodada numa requisição só (`POST /leituras/lote`); 0: uma por requisição |
| `RETENCAO_FILA_DIAS` | 7 | dias que o enviado fica no SQLite do controlador antes do expurgo (0: nunca) |
| `RETENCAO_LEITURAS_DIAS` | 90 | dias que as leituras ficam no PostgreSQL; as mais antigas são apagadas na partida da API e pelo contêiner `expurgo` (vazio no ambiente da API: nunca) |
| `INTERVALO_EXPURGO_HORAS` | 24 | horas (inteiras) entre duas rodadas do contêiner `expurgo`; 0: desliga o expurgo agendado (a API ainda expurga na partida). Valor que não é inteiro derruba o contêiner com uma mensagem |
| `LIMITE_FALHAS_CHAVE` | 20 | chaves erradas por minuto, por IP, antes de a API responder 429 a esse IP (0: sem limite; vazio no ambiente da API: sem limite) |
| `FUSO_HORARIO` | `America/Sao_Paulo` | fuso da ILPI: o dia do histórico de quarto e dos ocupantes; e os horários do painel |
```
Copy-Item .env-example .env
```

| Quer | Comando | Os dados |
|---|---|---|
| subir (reconstruindo as imagens) | `docker compose up --build -d` | mantidos nos volumes |
| ver o estado (`db` e `api` ficam *healthy*) | `docker compose ps` | — |
| acompanhar os controladores | `docker compose logs -f controlador-101 controlador-102` | — |
| ver as requisições que chegam à API | `docker compose logs -f api` | — |
| parar sem apagar nada | `docker compose down` | mantidos |
| recomeçar do zero | `docker compose down -v` | **apagados** (os dois bancos); na próxima subida o PostgreSQL roda o DDL de novo |
| simular a API fora do ar | `docker compose stop api`, depois `docker compose start api` | as leituras se acumulam no SQLite e são enviadas quando a API volta |

- **Mudou `sql/api_postgres.sql` ou `sql/controlador_sqlite.sql`?** O DDL só cria o que não existe: recrie os
  volumes (`python subir.py --do-zero`). Num volume antigo, a API (`flask popular`) e o controlador param na partida
  com essa instrução no log.
- **Testar uma branch sem mexer nos volumes da `main`:** `$env:COMPOSE_PROJECT_NAME = "ilpi-melhorias"` antes de
  `python subir.py --do-zero` (e dos outros scripts); no fim, `docker compose down -v --rmi local` com a mesma
  variável. Os volumes ganham o nome do projeto, e os da `main` ficam como estavam.
- **Mudou `pyproject.toml`?** Regenere os `requirements.txt` ([Python com uv](#python-com-uv)) e suba com `--build`.

**Conferir os dados** (PowerShell, da raiz; a chave é lida do `.env` sem aparecer na tela):
```
$envs = Get-Content .env | ConvertFrom-StringData
docker compose exec db psql -U $envs.POSTGRES_USER -d $envs.POSTGRES_DB -c "select count(*) from leitura"
docker compose exec controlador-101 python -c "import sqlite3; c = sqlite3.connect('/data/controlador.db'); print(c.execute('select situacao, count(*) from leitura group by situacao').fetchall())"
uv run http :5000/saude
uv run http :5000/leituras/1 "X-API-Key:$($envs.API_KEY)"
```
No PowerShell, calcule antes, numa variável, qualquer valor que vá num argumento do HTTPie (por exemplo
`$id = [guid]::NewGuid()` e depois `"id_origem=$id"`): uma expressão colada ao argumento não é avaliada.

**Testes de integração contra o Compose:** os testes criam e apagam um schema próprio, então podem rodar contra o
banco do Compose sem mexer nos dados:
```
$env:TESTE_DATABASE_URL = "postgresql://$($envs.POSTGRES_USER):$($envs.POSTGRES_PASSWORD)@127.0.0.1:5433/$($envs.POSTGRES_DB)"
uv run pytest
```

## Relatório

Fonte em LaTeX (`relatorio/relatorio.tex`), compilada com o MiKTeX; até 5 páginas. As figuras saem dos documentos:
- o MER, dos DDLs de `sql/`: `python relatorio/gerar_mer.py`;
- a arquitetura, do Mermaid de [`arquitetura.md`](arquitetura.md): `python relatorio/exportar_figura.py`, e abrir a
  página que ele indica no navegador.

Detalhes e o que preencher antes da entrega: [`relatorio/README.md`](../relatorio/README.md).
