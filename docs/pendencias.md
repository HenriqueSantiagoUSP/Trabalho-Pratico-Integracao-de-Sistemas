# Pendências

**A lista única do que falta fazer.** Atualizada ao fim de toda tarefa:
- o que foi feito vai para [Concluído](#concluído), marcado, com a data e como foi verificado;
- o que surgiu entra na seção certa.

A fase atual e o diário estão em [`estado.md`](estado.md).

Um item só sai daqui quando o critério dele foi cumprido. Se ele pede ponta a ponta, o pytest não basta.

## Entregas da disciplina

Pedidos e nomes de arquivo em [`relatorio/README.md`](../relatorio/README.md); rastreabilidade em
[`requisitos.md`](requisitos.md).

- [ ] **Enviar o ZIP no e-Disciplinas, cada integrante o seu**. Os três estão em `entrega/`
  (fora do git): `Dimitri_de_Moura_Garcia.zip`, `Henrique_Guimaraes_Margarido.zip`, `Henrique_Santiago.zip`, com o
  nome completo de cada um (o enunciado pede `Nome_Completo_Do_Aluno.zip`).
  - Os ZIPs foram refeitos em 2026-12-07 (relatório com o Postman), duas vezes em 2026-12-08 (seta do MER; depois,
    as melhorias na `main`, com o relatório refeito) e em 2026-12-12 (expurgo agendado e limite de tentativas):
    quem já tiver entregue um ZIP anterior precisa reenviar, para os três terem o mesmo PDF.
  - Cada ZIP tem o `.env` e o mesmo PDF (`Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf`), que não pode ser alterado depois de um integrante entregar.

## Revisão do grupo

- [ ] **Revisar o relatório, o contrato** ([`api.md`](api.md)) **e o modelo** ([`banco.md`](banco.md)). Se algo mudar,
  depois de corrigir:
  1. gerar o PDF de novo (`latexmk` em `relatorio/`, que já sai com o nome padrão; `relatorio/README.md`);
  2. refazer os três ZIPs;
  3. fazer o push.

## Projeto integrativo

- [ ] **Copiar de novo para o projeto integrativo** a parte que ele guarda deste repositório (a API sem os testes, os
  dois DDL e a fila de envio do controlador), como diz o item da integração em Concluído: o esquema mudou em
  2026-12-08, e o banco de lá precisa ser recriado. A ponte do projeto passa a poder mandar o `detalhe` como objeto e
  o estado dos dispositivos (`POST /estados/…`).

## Futuro (sem data)

- Papel "cuidador" com login de pessoa (HTTP Basic ou JWT, aula 11.1), para o reconhecimento e o atendimento não
  dependerem da chave de administração.
- O fuso por ILPI (hoje um só, `FUSO_HORARIO`), se houver ILPIs em fusos diferentes.
- `test_admissao_confere_vaga_e_abre_estadia` (`api/tests/test_cadastro.py`) falha entre 21 h e meia-noite de
  Brasília: compara a data de entrada, gravada no dia local da ILPI, com `datetime.now(UTC).date()`. Comparar com a
  data no fuso da ILPI.

## Concluído

- [x] **2026-12-12 — pip como alternativa ao uv.** `requirements-dev.txt` (o grupo `dev` do `uv.lock`) e
  `tests/test_dependencias.py`, que confere as versões dos `requirements` contra o lock. Verificado: ambiente limpo
  só com o pip, 179 testes no PC e 266 com o PostgreSQL; erros plantados pegos. Detalhes em `estado.md`.
- [x] **2026-12-12 — Controlador: o 429 mantém o item pendente** (`controlador/hub/envio.py`). Antes, ele caía em
  "outros 4xx" e o item virava `rejeitada`, sem reenvio. Agora fica pendente, com a espera crescente, como no
  5xx; no lote, o 429 não faz as leituras irem uma por uma. Verificado: 4 testes novos (falharam antes da
  correção); na pilha, o IP do `controlador-101` bloqueado por chaves erradas mandadas de dentro do contêiner: o
  controlador recebeu 429 três vezes, esperou e mandou tudo depois da janela, sem nenhuma rejeição. Fluxo de
  `arquitetura.md`, `decisoes.md` e o relatório (passo 4) atualizados; PDF e ZIPs refeitos.
- [x] **2026-12-12 — PRs #1 (expurgo agendado) e #2 (limite de tentativas) revisados e na `main`; relatório, PDF e
  ZIPs refeitos.** Os ajustes pedidos na revisão foram feitos nas branches antes do merge. Relatório com seis
  contêineres, a figura nova, o 429 e o nome completo do Dimitri (5 páginas); o ZIP dele virou
  `Dimitri_de_Moura_Garcia.zip`. Verificado: pilha completa, demonstração, Postman, conferência e testes em cada
  PR; 429 e expurgo no ar; detalhes em `estado.md`.
- [x] **2026-12-11 — Limite de tentativas com chave errada** (429). Um IP que erra a chave `LIMITE_FALHAS_CHAVE`
  vezes num minuto (20 no Compose) recebe 429 até a janela passar. Verificado: 15 testes novos no PC; erro plantado
  pego (o bloqueio deixando a chave certa passar); o gunicorn com o limite em 20: 20 vezes 401, a 21ª 429 com
  `Retry-After`, a chave certa também 429 e o `/saude` 200. Detalhes em `estado.md`.
- [x] **2026-12-11 — Retenção das leituras agendada** (contêiner `expurgo`). O `flask expurgar` roda na partida da
  API e, depois, a cada `INTERVALO_EXPURGO_HORAS` (24 no Compose). Verificado: `docker compose config` com o serviço
  novo; o laço do contêiner com o `$$` do Compose, a falha do comando sem derrubar o laço e o `docker stop` imediato
  (com `init: true`); `flask expurgar` contra um PostgreSQL com uma leitura de 200 dias (apagada) e uma de hoje
  (mantida); testes no PC e de integração. A figura da arquitetura foi exportada de novo em 2026-12-12. Detalhes em
  `estado.md`.

- [x] **2026-12-09 — Coleção do Postman também sem o Postman CLI** (Newman em contêiner). Verificado: os dois
  executores com 306 de 306, também com TLS; erro plantado pego no Newman. Detalhes em `estado.md`.
- [x] **2026-12-08 — Melhorias na `main`, com o relatório, o PDF e os ZIPs refeitos.** Merge por fast-forward da
  branch `melhorias`; relatório atualizado para o sistema novo (5 páginas); `.env` com os nomes novos; PDF e ZIPs
  refeitos. Como foi verificado: em `estado.md`.
- [x] **2026-12-08 — Branch `melhorias`: as melhorias levantadas na integração com o projeto integrativo.**
  - Modelo: `alerta.detalhe` em `JSONB`; estado `reconhecido`, atendimento à parte (`atendido_em`) e auditoria
    (`alerta_evento`); o dia do histórico e dos ocupantes no fuso da ILPI (`FUSO_HORARIO`); o último estado do hub e
    da pulseira (`estado_hub`, `estado_pulseira`); retenção das leituras (`flask expurgar`).
  - API: filtro `id_origem` em `GET /alertas`; `POST /alertas/<id>/reconhecimento`, `GET /alertas/<id>/eventos`;
    `POST /estados/hub`, `/estados/pulseira`, `GET /estados`; `POST /leituras/lote`; chaves por dispositivo com
    revogação (`/chaves`); esquema conferido na partida.
  - Controlador: detalhe em objeto, no formato do protocolo do projeto; estado do hub e da pulseira na fila; envio
    das leituras em lote; expurgo da fila (`RETENCAO_FILA_DIAS`), com a numeração dos alertas em `hub.seq_alertas`.
  - Painel de leitura (contêiner `painel`, 127.0.0.1:5002) e TLS opcional (`docker-compose.tls.yml`,
    `gerar_certificados.py`).
  - Verificado:
    - testes: 151 no PC; 238 com o PostgreSQL; erros plantados pegos (sem a trava do quarto da chave; 409 no
      atendimento depois do hub);
    - ponta a ponta, numa pilha com outro nome de projeto (`ilpi-melhorias`, sem tocar nos volumes da `main`): subida
      do zero, demonstração com 25 de 25 passos, conferência SQLite × PostgreSQL, Postman com 104 requisições e
      306 asserções;
    - com TLS: controladores e painel por HTTPS, demonstração 25 de 25, Postman `--tls` 306 de 306; cliente sem a
      autoridade local recusado.
- [x] **2026-12-08 — Duas correções levantadas na integração com o projeto integrativo.**
  - `docs/api.md`: na visão geral das rotas, `POST /alertas/<id>/resolucao` passou de "consulta" para
    "administração", como na matriz de `autenticacao.py` (a consulta só faz `GET`) e na tabela do relatório.
  - MER do relatório: a seta `pulseira` → `idoso` passava pelo canto da tabela `alerta`; um caminho próprio em
    `relatorio/gerar_mer.py` a faz contornar `alerta` pela direita e entrar em `idoso` na altura de `id_idoso`.
    PDF e ZIPs refeitos.
  - Verificado: a página do MER conferida na imagem; 4 páginas, nenhuma linha estourando a margem; PDF idêntico nos
    três ZIPs, com o `.env` de antes.
- [x] **2026-12-07 — Este banco na central do projeto integrativo** (feito no repositório do projeto, sem mudança
  aqui). O projeto guarda só a parte que roda deste repositório, copiada do commit `ab4fcf2`: a API (sem os
  testes), os dois DDL e a fila de envio do controlador (`banco_local.py` e `envio.py`, com as classes `Leitura` e
  `Alerta` separadas do simulador). Uma mudança na API ou nos esquemas é feita aqui e depois copiada de novo para
  lá. Uma ponte assina os alertas e os estados dos sensores no MQTT e os entrega à API com essa fila de envio, com
  o MQTT no lugar da simulação; um painel do Grafana lê o PostgreSQL com um papel só de leitura; o cuidador resolve
  os alertas pela API.
  - Verificado no projeto, com o simulador do hub: os alertas no PostgreSQL ~2 s depois de publicados, sem perda
    com a API ou a ponte paradas, e o atendimento pela API.
  - As melhorias que a integração mostrou estão em Futuro.

- [x] **2026-12-07 — Relatório com a verificação pelo Postman.** Item novo na seção Verificação; PDF e ZIPs
  refeitos.
  - Verificado: 4 páginas; PDF idêntico nos três ZIPs; `.env` dos ZIPs inalterado.
- [x] **2026-12-07 — Testes da API com o Postman.**
  - Coleção em `postman/` (75 requisições, 218 asserções do contrato), ambiente com as chaves em branco e
    `testar_postman.py` na raiz.
  - Verificado: tudo passando contra o Compose; erro plantado pego (3 falhas de 403); sem sobras no banco.
- [x] **2026-12-04 — Pasta `aulas/` fora do GitHub.**
  - O índice dos slides deixou de ser versionado (a pasta inteira está no `.gitignore`); `desenvolvimento.md`
    cita as aulas sem link.
  - Verificado: `git ls-files` sem `aulas/`; links relativos dos `.md` versionados conferidos por script; testes
    passando; clone do GitHub sem a pasta.
- [x] **2026-12-04 — Fase 7 (preparação): GitHub, PDF e ZIPs.**
  - Repositório no GitHub (https://github.com/HenriqueSantiagoUSP/Trabalho-Pratico-Integracao-de-Sistemas), com o histórico conferido antes do push. Relatório com o link e a equipe em ordem
    alfabética; PDF com o nome padrão; `.env` da entrega; três ZIPs em `entrega/`.
  - Verificado:
    - clone do GitHub com o `.env` do ZIP: `subir.py`, `demonstrar.py` (16 de 16), `conferir.py` e 189 testes;
    - PDF idêntico nos três ZIPs.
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
  ([`decisoes.md`](decisoes.md#abordagem-2026-12-03)); NUSP do Dimitri (16862224)
  confirmado.
- [x] **2026-12-03 — Fase 0: estrutura do repositório e documentação.**
  - Git (`main`, identidade noreply), `.gitignore`, `.gitattributes`, `README.md`, `docs/`, índices
    de `relatorio/` e `aulas/`; `enunciado.pdf` levado para `relatorio/`.
  - Verificado: links relativos entre os `.md` conferidos por script; LF no índice do git; slides fora do git e
    índice dentro (`git check-ignore`).
