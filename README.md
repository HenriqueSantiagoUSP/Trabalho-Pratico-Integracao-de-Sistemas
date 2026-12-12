# Monitoramento de idosos em ILPI — integração de sistemas

Trabalho prático de **Fundamentos de Software e Arquitetura** (0323225, PSI, Escola Politécnica da USP): um
ecossistema de software ligado ao projeto integrativo do grupo, uma rede de sensores para monitoramento não invasivo
de idosos em ILPIs (Instituições de Longa Permanência para Idosos).

## O sistema

No projeto integrativo, um **hub** em cada quarto (uma placa ESP32) lê as portas, a presença e a temperatura, recebe
a pulseira do residente (que detecta quedas) e avisa a central. Aqui, dois **controladores simulados**, um por quarto,
fazem o papel do hub:

1. a cada 10 s, simulam os sensores e os alertas do quarto (queda, pedido de ajuda, temperatura, banheiro
   prolongado…), com o **Faker**;
2. guardam tudo num **SQLite** local, como pendente;
3. enviam os pendentes, com o **HTTPie**, para uma **API REST em Flask**, que confere a **chave de API** e grava no
   **PostgreSQL**. O que a API confirmou vira "enviado" no SQLite; se ela estiver fora do ar, o controlador espera
   (10, 20, 40… até 300 s) e tenta de novo, sem perder nem duplicar nada.

A API também atende consultas, o cadastro (ILPIs, quartos, sensores, idosos, pulseiras, cuidadores), o
reconhecimento e o atendimento de alertas por um cuidador (com auditoria de cada mudança), o estado do hub e da
pulseira e relatórios. Um **painel de leitura** (uma página Flask, cliente da API com a chave de consulta) mostra a
situação das ILPIs, e um contêiner de **expurgo** apaga periodicamente as leituras mais antigas que a retenção
(90 dias por padrão). Cada parte roda no seu contêiner, orquestrada pelo **Docker Compose**:

![Arquitetura: dois controladores (SQLite + HTTPie), a API (Flask), o PostgreSQL, o painel de leitura e o expurgo, cada um em seu contêiner](relatorio/figuras/arquitetura.png)

A API exige o cabeçalho `X-API-Key` em toda rota, menos `GET /saude`. Cada chave tem um papel:

| Papel | Variável no `.env` | Pode |
|---|---|---|
| administração | `API_KEY` | tudo |
| controlador | `API_KEY_CONTROLADOR` | só enviar (leituras, alertas, estado dos dispositivos) |
| consulta | `API_KEY_CONSULTA` | só ler (`GET`), menos a lista de chaves |

Sem chave ou com chave errada: 401. Chave válida sem permissão para a operação: 403. Errar a chave 20 vezes num
minuto (`LIMITE_FALHAS_CHAVE`, contado por processo da API) bloqueia o IP com 429 até a janela passar, contra a
força bruta ([`docs/api.md`](docs/api.md#autenticação)). Além das três do `.env`, a administração cria **chaves por
dispositivo** (`POST /chaves`), que podem ser revogadas; a de um hub só envia dados do próprio quarto.

## Tecnologias

| Parte | Tecnologia |
|---|---|
| Linguagem | Python 3.12 |
| API REST | Flask 3.1, servida pelo gunicorn |
| Banco da API | PostgreSQL 17 (imagem `postgres:17-alpine`), acessado com o psycopg 3 (pool de conexões, SQL parametrizado em DAOs) |
| Banco do controlador | SQLite (biblioteca `sqlite3` do Python) |
| Envio do controlador | HTTPie 3.2, chamado como subprocesso |
| Dados fictícios | Faker (`pt_BR`) |
| Painel de leitura | Flask, servido pelo gunicorn |
| Contêineres | Docker Compose: `db`, `api`, `controlador-101`, `controlador-102`, `painel`, `expurgo`; TLS opcional (`docker-compose.tls.yml`) |
| Desenvolvimento | uv ou pip (dependências e ambiente; para o pip, `requirements-dev.txt`), pytest (testes), ruff (estilo), coleção do Postman (testes da API no ar, pelo Postman CLI ou pelo Newman em contêiner) |

## Como reproduzir

Pré-requisitos: **Docker** com o Compose v2 e **Python 3.10+** (só para os scripts auxiliares; não precisa de nenhum
pacote). Da raiz do repositório:

```
python subir.py            # cria o .env se faltar, constrói as imagens, sobe tudo e espera a API ficar saudável
python demonstrar.py       # demonstração da API com o HTTPie (veja abaixo)
python conferir.py         # confere que tudo o que os controladores guardaram no SQLite chegou ao PostgreSQL
python testar_postman.py   # testes da API pela coleção do Postman (só precisa do Docker; veja Testes)
docker compose down        # para tudo (os dados ficam nos volumes)
```

O painel de leitura fica em http://127.0.0.1:5002 (atualiza a cada 10 s).

- **O `.env`:** sem ele, o `subir.py` cria um a partir do `.env-example`, com chaves e senha aleatórias. Para usar o
  `.env` da entrega, copie-o para a raiz antes. O `.env-example` lista todas as variáveis; da `INTERVALO` em diante,
  podem ficar em branco (valem os padrões de [`docs/desenvolvimento.md`](docs/desenvolvimento.md#docker-compose)).
- **Sem Python:** copie o `.env-example` para `.env`, preencha as chaves e os dados do banco, e rode
  `docker compose up --build -d --wait`.
- **Recomeçar do zero:** `python subir.py --do-zero` apaga os volumes antes de subir. É preciso também depois de
  uma mudança nos DDLs de `sql/` (a API e o controlador avisam no log).
- **Com TLS:** `python gerar_certificados.py` (precisa do openssl) e `python subir.py --tls`: a API passa a falar
  HTTPS, e os controladores e o painel conferem o certificado ([`docs/arquitetura.md`](docs/arquitetura.md#tls-opcional)).
- **Acompanhar um controlador:** `docker compose logs -f controlador-101`. Num banco novo, ele grava 1 h de histórico
  fictício e o envia aos poucos (`enviada (HTTP 201)`); depois, uma rodada a cada 10 s.

O que esperar: a API em `http://127.0.0.1:5000`, o painel em `http://127.0.0.1:5002` e o PostgreSQL em
`127.0.0.1:5433` (a porta 5432 fica livre para um PostgreSQL instalado na máquina). Os controladores não publicam
porta.

## Exemplos de requisições HTTPie

O `demonstrar.py` faz um roteiro completo e mostra o código esperado de cada passo. Para fazer as requisições à mão,
há dois jeitos:

- **Sem instalar nada:** o HTTPie já está no contêiner do controlador, que acessa a API pelo nome `api`:
  `docker compose exec controlador-101 http api:5000/saude`
- **Com o HTTPie na máquina** (`pip install httpie`, ou `uv run http` no ambiente de desenvolvimento):
  `http :5000/saude` (atalho do HTTPie para `http://localhost:5000/saude`).

Os exemplos abaixo usam o segundo jeito e as chaves do `.env`, carregadas assim:

```bash
set -a; . ./.env; set +a                                  # bash
```
```powershell
$e = Get-Content .env | ConvertFrom-StringData            # PowerShell: use $($e.API_KEY) no lugar de $API_KEY
```

Saúde e chave:
```bash
http :5000/saude                                          # 200, sem chave
http :5000/ilpis                                          # 401: falta a chave
http :5000/ilpis X-API-Key:$API_KEY                       # 200: as ILPIs cadastradas
http :5000/ilpis X-API-Key:$API_KEY_CONTROLADOR           # 403: o controlador só envia
```

O que o controlador envia (`campo=texto`, `campo:=número`):
```bash
http POST :5000/leituras X-API-Key:$API_KEY_CONTROLADOR id_origem=8f1d2c3e-1a2b-4c5d-9e8f-001122334455 \
     site=butanta quarto=quarto101 tipo=temperatura lugar=quarto ocorrido_em=2026-12-08T20:15:00Z valor:=23.5
                                                          # 201; repetir a mesma requisição dá 200, sem duplicar
http POST :5000/leituras X-API-Key:$API_KEY_CONTROLADOR id_origem=8f1d2c3e-1a2b-4c5d-9e8f-001122334466 \
     site=butanta quarto=quarto101 tipo=porta lugar=banheiro ocorrido_em=2026-12-08T20:16:00Z estado=aberta
http POST :5000/alertas X-API-Key:$API_KEY_CONTROLADOR id_origem=a1b2c3-900 site=butanta quarto=quarto101 \
     tipo=queda inicio=2026-12-08T20:17:00Z id_pulseira=a1b2c3 detalhe:='{"a2": 7.88, "prob": 0.97}'
                                                          # 201; com estado=cancelado e fim=…, encerra o mesmo alerta
http POST :5000/estados/pulseira X-API-Key:$API_KEY_CONTROLADOR id_pulseira=a1b2c3 estado=online \
     bateria_mv:=3900 rssi:=-61 atividade:=0.12 ocorrido_em=2026-12-08T20:18:00Z
http POST :5000/leituras/lote X-API-Key:$API_KEY_CONTROLADOR leituras:='[{"id_origem": "8f1d2c3e-1a2b-4c5d-9e8f-001122334477",
     "site": "butanta", "quarto": "quarto101", "tipo": "temperatura", "lugar": "quarto",
     "ocorrido_em": "2026-12-08T20:19:00Z", "valor": 23.6}]'   # 200, com o resultado de cada leitura
```

Consultas (chave de consulta ou de administração):
```bash
http :5000/leituras X-API-Key:$API_KEY_CONSULTA id_quarto==1 tipo==temperatura limite==5
http :5000/alertas X-API-Key:$API_KEY_CONSULTA estado==ativo
http :5000/ilpis/1/idosos X-API-Key:$API_KEY_CONSULTA      # residentes, com quarto e pulseira
http :5000/relatorios/temperatura X-API-Key:$API_KEY_CONSULTA
http :5000/relatorios/alertas-ativos X-API-Key:$API_KEY_CONSULTA
http :5000/alertas X-API-Key:$API_KEY_CONSULTA id_origem==a1b2c3-900
http :5000/alertas/7/eventos X-API-Key:$API_KEY_CONSULTA   # auditoria: cada mudança do alerta
http :5000/estados X-API-Key:$API_KEY_CONSULTA             # último estado de cada hub e pulseira
```

Cadastro, atendimento e chaves (chave de administração):
```bash
http POST :5000/alertas/7/reconhecimento X-API-Key:$API_KEY id_cuidador:=1   # o cuidador viu e está a caminho
http POST :5000/alertas/7/resolucao X-API-Key:$API_KEY id_cuidador:=1   # atende: encerra, ou registra o atendimento
http POST :5000/chaves X-API-Key:$API_KEY nome="hub do quarto101" papel=controlador id_quarto:=1   # a chave aparece uma vez
http DELETE :5000/chaves/1 X-API-Key:$API_KEY                            # revoga: a chave passa a dar 401
http POST :5000/idosos/1/transferencia X-API-Key:$API_KEY id_quarto:=2   # troca de quarto, com histórico; aqui, 409: o quarto 2 está cheio
http POST :5000/ilpis X-API-Key:$API_KEY nome="Lar Exemplo" site=lar_exemplo endereco="Rua A, 1"
```

Todas as rotas, campos e códigos estão em [`docs/api.md`](docs/api.md).

## Estrutura

```
.
├── api/                 aplicação servidora: Flask (servidor/), Dockerfile, requirements.txt, testes
├── controlador/         controlador simulado (hub/): simulação, SQLite, envio com HTTPie; Dockerfile, requirements.txt
├── sql/                 criação da estrutura de cada banco: api_postgres.sql e controlador_sqlite.sql
├── tests/               testes dos DDLs e conferências de segurança do repositório
├── docs/                documentação: contrato da API, bancos, arquitetura, decisões, estado, pendências
├── relatorio/           enunciado, índice da entrega, relatório (LaTeX) e figuras
├── painel/              painel de leitura (visor/): página Flask, cliente da API; Dockerfile, requirements.txt, testes
├── docker-compose.yml   os contêineres: db, api, controlador-101, controlador-102, painel e expurgo
├── docker-compose.tls.yml  opcional: a API em HTTPS (com gerar_certificados.py)
├── .env-example         nomes das variáveis de ambiente, sem valores
├── subir.py             script auxiliar: sobe o sistema
├── demonstrar.py        script auxiliar: demonstração com o HTTPie
├── conferir.py          script auxiliar: SQLite de cada controlador × PostgreSQL
├── testar_postman.py    script auxiliar: roda a coleção do Postman contra a API
├── gerar_certificados.py  script auxiliar: certificados do TLS opcional, em certs/ (fora do git)
├── postman/             coleção e ambiente do Postman (testes da API pelo contrato)
├── pyproject.toml       dependências de desenvolvimento (uv); uv.lock fixa as versões
└── requirements-dev.txt  as mesmas dependências de desenvolvimento, para o pip (gerado do uv.lock)
```

## Testes

O ambiente de desenvolvimento (Python 3.12, o mesmo dos contêineres) pode ser montado com o **uv** ou com o
**pip**; as versões são as mesmas, fixadas no `uv.lock`. Com o uv:

```
uv sync
uv run pytest                    # no PC: lógica, validação, chave de API, SQLite, conferências de segurança
```

Com o pip, num ambiente virtual (o `requirements-dev.txt` é gerado do `uv.lock`):

```
python -m venv .venv                         # com o Python 3.12 (no Windows: py -3.12 -m venv .venv)
.venv\Scripts\activate                       # Windows; Linux e macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Os testes de integração (rotas da API e DDL do PostgreSQL) rodam com um PostgreSQL acessível em
`TESTE_DATABASE_URL`, por exemplo o do Compose; eles criam e apagam um schema próprio. Como rodar: 
[`docs/desenvolvimento.md`](docs/desenvolvimento.md#testes).

### Postman

A coleção de [`postman/`](postman/) testa a API no ar como um cliente qualquer, com as asserções tiradas de
[`docs/api.md`](docs/api.md): 104 requisições e 306 asserções sobre chaves e papéis (401 e 403), cadastro, ingestão
com reenvio e em lote, consultas, relatórios, reconhecimento e atendimento de alertas com auditoria, estado dos
dispositivos, chaves por dispositivo, transferência e o limite de 64 KiB. Ela cria uma ILPI
própria, faz tudo nela e a apaga no fim, sem tocar no cadastro inicial. Com o sistema no ar:

```
python testar_postman.py                                     # a coleção inteira
python testar_postman.py -i "03 Ingestão (chave do controlador)"   # só uma pasta
python testar_postman.py --tls                               # com a API em HTTPS (python subir.py --tls)
python testar_postman.py --newman                            # no contêiner do Newman, mesmo com o Postman CLI
```

Não é preciso instalar nada além do Docker. Se o
[Postman CLI](https://learning.postman.com/docs/postman-cli/postman-cli-installation/) estiver instalado, o script o
usa, no host; senão, roda a mesma coleção no **Newman** (o executor de coleções de código aberto do Postman), num
contêiner descartável da imagem oficial `postman/newman`, dentro da rede do Compose, como os controladores. Os dois
dão o mesmo resultado. O script lê as chaves do `.env` e roda só na máquina: nada vai para a nuvem do Postman. No aplicativo do Postman,
importe `postman/ilpi.postman_collection.json` e `postman/ilpi.postman_environment.json` e preencha as três chaves
no ambiente. O ambiente versionado fica com as chaves em branco, como o `.env-example`.

## Documentação

- [`docs/api.md`](docs/api.md): contrato da API (rotas, campos, códigos, chaves e papéis).
- [`docs/banco.md`](docs/banco.md): MER do PostgreSQL e do SQLite.
- [`docs/arquitetura.md`](docs/arquitetura.md): componentes, contêineres, protocolos e o fluxo do controlador.
- [`docs/decisoes.md`](docs/decisoes.md): decisões e o porquê de cada uma.
- [`docs/requisitos.md`](docs/requisitos.md): o enunciado como lista verificável.
- [`docs/estado.md`](docs/estado.md) e [`docs/pendencias.md`](docs/pendencias.md): em que etapa estamos e o que falta.
- [`docs/desenvolvimento.md`](docs/desenvolvimento.md): como o grupo trabalha.
- [`relatorio/README.md`](relatorio/README.md): enunciado, entrega e equipe.
