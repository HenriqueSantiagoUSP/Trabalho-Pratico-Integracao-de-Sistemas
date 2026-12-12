# Estado do trabalho

**O único lugar que diz em que etapa estamos.** O que falta está em [`pendencias.md`](pendencias.md); aqui fica o que já foi feito e **como foi verificado**. Atualize ao fim de cada
tarefa, com uma entrada no diário (a mais nova no topo).

Níveis de verificação usados abaixo:

| Nível | Significa |
|---|---|
| **testes no PC** | pytest pelo uv no host, sem Docker: lógica pura, validação, montagem do comando HTTPie com processo falso |
| **integração** | pytest no host contra um PostgreSQL em contêiner na `127.0.0.1:5433` (o do Compose ou um descartável) |
| **ponta a ponta** | `docker compose up --build`: controlador → HTTPie → API → PostgreSQL, conferido por consulta |
| **reprodução limpa** | clone novo, `.env` preenchido a partir do `.env-example`, volumes apagados, só os passos do README |

## Etapa atual

**Expurgo agendado e limite de tentativas na `main` (2026-12-12):** os PRs #1 (contêiner `expurgo`) e #2 (429
depois de chaves erradas demais) foram revisados, testados na pilha completa e juntados à `main`. O relatório foi
refeito (5 páginas: seis contêineres, a figura da arquitetura com o `expurgo`, o 429 na autenticação e no fluxo
do controlador, 266 testes), e o PDF e os três ZIPs também; o do Dimitri passou a ter o nome completo,
`Dimitri_de_Moura_Garcia.zip`. Quem já tiver entregue reenvia ([`pendencias.md`](pendencias.md)).

**Melhorias na `main` (2026-12-08):** as melhorias levantadas na integração com o projeto integrativo (detalhe em
JSONB, reconhecimento e atendimento com auditoria, dia local, estado dos dispositivos, retenção, lote, chaves por
dispositivo, expurgo da fila, painel de leitura, TLS opcional) estão na `main`. O relatório foi refeito para o
sistema novo (5 páginas), e o PDF e os três ZIPs também; quem já tiver entregue reenvia
([`pendencias.md`](pendencias.md)).

**Testes com o Postman (2026-12-07):** a coleção de `postman/` (75 requisições, 218 asserções tiradas do contrato)
passa contra o Compose, com `python testar_postman.py`. O relatório cita a coleção na seção Verificação; o PDF e os
três ZIPs foram refeitos.

**Fase 7 preparada (2026-12-04):** o repositório está no GitHub (https://github.com/HenriqueSantiagoUSP/Trabalho-Pratico-Integracao-de-Sistemas). O relatório tem o link e a equipe em
ordem alfabética. O PDF tem o nome padrão (`relatorio/Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf`), e os três ZIPs estão prontos em `entrega/`. Um clone
do GitHub, com o `.env` do ZIP, sobe, passa na demonstração, na conferência e nos 189 testes.

**Fase 6 concluída (2026-12-04):**
- scripts auxiliares na raiz (`subir.py`, `demonstrar.py`, `conferir.py`);
- README final, com exemplos HTTPie conferidos;
- relatório em LaTeX, em 4 páginas, com o MER gerado dos DDLs e a figura da arquitetura exportada do Mermaid dos
  docs.

Um clone novo do repositório sobe, passa na demonstração e na conferência só com os passos do README. Falta no
relatório o link do GitHub e a ordem dos NUSPs.

**Fase 5 concluída (2026-12-04):** chaves de API por papel (administração, controlador, consulta), com 403 fora do
papel. A matriz de testes cobre todas as rotas, tirada da própria aplicação. Conferências automáticas de segurança
rodam a cada `pytest`: SQL só com parâmetros, `.env-example`, portas em `127.0.0.1`, contêineres sem root, `.env` fora
do git. Nenhum segredo aparece nos logs.

**Fase 4 concluída (2026-12-04):** a API está completa e todas as rotas de [`api.md`](api.md) estão testadas:
- CRUD do cadastro (ILPIs, quartos, sensores, idosos, cuidadores, pulseiras), com as regras de vaga e de registro em
  uso;
- transferência de quarto com histórico;
- consultas de leituras e alertas com filtros;
- resolução de alertas por um cuidador da mesma ILPI e quem estava no quarto;
- os três relatórios.

O cadastro inicial ganhou a segunda ILPI e os cuidadores.

**Fase 3 concluída (2026-12-03):** dois controladores (quarto101 e quarto102) simulam portas, presença, temperatura e
alertas com o Faker, nascem com 1 h de histórico fictício no SQLite e enviam tudo com o HTTPie, alertas primeiro e com
espera crescente quando a API cai. A API recebe os alertas (`POST /alertas`, com upsert) e deduz o idoso. Com a API
parada e religada, o SQLite e o PostgreSQL conferem item por item.

**Fase 2 concluída (2026-12-03):** o esqueleto funciona de ponta a ponta no Compose. O controlador grava leituras de
temperatura no SQLite e as envia com o HTTPie; a API confere a chave e grava no PostgreSQL; com a API derrubada, as
leituras se acumulam e chegam todas, sem duplicata, quando ela volta. Rotas prontas: `GET /saude`, `GET /`,
`POST /leituras`, `GET /leituras/<id>` ([`api.md`](api.md)).

**Fase 1 concluída (2026-12-03):** abordagem decidida (D1–D9), contrato da API, MER dos dois bancos
([`banco.md`](banco.md)), DDLs em `sql/` testados e esqueleto uv.

**Próximo passo:** só o envio. Cada integrante envia no e-Disciplinas o seu ZIP, que está em `entrega/` (fora do
git), com o nome completo de cada um. Se o grupo mudar algo depois da
revisão, gerar de novo o PDF e os três ZIPs ([`pendencias.md`](pendencias.md)).

## Situação por fase

| Fase | O quê | Situação | Verificado por |
|---|---|---|---|
| 0 | Estrutura do repositório e documentação | feito | conferência de links, fim de linha e arquivos ignorados (diário de 2026-12-03) |
| 1 | Contrato (`api.md`), MER (`banco.md`), DDLs em `sql/`, esqueleto uv | feito; falta a revisão do contrato pelo grupo | testes no PC (22) e integração (19) dos DDLs; erros plantados; diário de 2026-12-03 |
| 2 | Esqueleto ponta a ponta (Compose com 3 serviços, `/saude`, `POST /leituras`, API Key, uma leitura enviada) | feito | testes no PC (73), integração (101 no total), ponta a ponta no Compose com a API derrubada e religada (diário de 2026-12-03) |
| 3 | Controlador completo (gerador, outbox, retry, idempotência, alertas) | feito | testes no PC (107), integração (145 no total), ponta a ponta com dois controladores e a API derrubada e religada, conferido item por item (diário de 2026-12-03) |
| 4 | API completa (porte da tarefa, consultas, cadastro inicial, testes) | feito | integração (167 testes, também contra o banco do Compose), ponta a ponta pelo HTTPie do host, subida do zero (diário de 2026-12-04) |
| 5 | Segurança e controle de acesso | feito | testes no PC (124) e integração (188), matriz de chaves pelo HTTPie do host, segredos ausentes dos logs, erros plantados (diário de 2026-12-04) |
| 6 | Documentação de entrega (README final, scripts, relatório) | feito; faltam no relatório o link do GitHub e a ordem dos NUSPs | exemplos do README rodados, `demonstrar.py` e `conferir.py`, reprodução limpa a partir de um clone, relatório compilado em 4 páginas (diário de 2026-12-04) |
| 7 | Entrega (GitHub, PDF, ZIPs) | pronto; falta o envio dos ZIPs por cada integrante | clone do GitHub com o `.env` do ZIP: `subir.py`, `demonstrar.py` (16 de 16), `conferir.py`, 189 testes (diário de 2026-12-04) |

## Diário

### 2026-12-12 — pip como alternativa ao uv

- **Objetivo:** dar a opção do pip, além do uv, para montar o ambiente de desenvolvimento no host.
- **Feito:**
  - `requirements-dev.txt` na raiz: o grupo `dev` exportado do `uv.lock` (`uv export --only-group dev`), com as
    mesmas versões do uv; os contêineres continuam com o `requirements.txt` de cada aplicação;
  - `tests/test_dependencias.py` (8 testes, sem precisar do uv): as versões dos quatro `requirements` são as do
    `uv.lock`, e o de desenvolvimento tem tudo das aplicações, mais pytest, ruff e HTTPie;
  - docs: README (Testes, Tecnologias, Estrutura), `desenvolvimento.md` (Ambiente, "Com pip, sem o uv" e o
    comando de exportação), `decisoes.md` (a decisão e o resumo), `arquitetura.md` (o HTTPie do TLS); relatório
    ("uv ou pip", 266 testes, a conferência das versões). Numa conferência de todos os docs depois disso, o resumo
    de `decisoes.md` ainda dizia 9 tabelas no PostgreSQL e 4 no SQLite (são 13 e 5 desde 2026-12-08): corrigido.
- **Verificado:**
  - os três `requirements.txt` das aplicações já estavam iguais ao que o `uv export` gera hoje (só o comentário
    do cabeçalho difere);
  - erros plantados: uma versão trocada no `requirements-dev.txt` e um pacote da API apagado dele; os dois pegos;
  - ambiente limpo com `venv` do Python 3.12 e só o pip (26.2): `pip install -r requirements-dev.txt`; 179 testes
    no PC e 266 com o PostgreSQL (um descartável do Compose); `ruff check` limpo; `http --version` 3.2.4. Com o
    uv, os mesmos números;
  - relatório: 5 páginas, sem caixa estourando; PDF e ZIPs refeitos, o mesmo PDF nos três.

### 2026-12-12 — Um PDF só do relatório

- **Objetivo:** deixar só o PDF de nome padrão. A compilação gerava o `relatorio.pdf` (fora do git), copiado
  depois para o nome padrão: dois arquivos iguais com nomes diferentes.
- **Feito:** `relatorio/latexmkrc` (`$jobname` com o nome padrão): `latexmk` em `relatorio/` compila o
  `relatorio.tex` direto para o PDF da entrega. Apagados o `relatorio.pdf` e os auxiliares antigos
  (`relatorio.aux`, `.log`…); instruções do `relatorio/README.md`, comentário do `relatorio.tex`, `.gitignore` e
  `pendencias.md` atualizados.
- **Verificado:** `latexmk` sem argumentos gerou só o PDF de nome padrão (5 páginas, sem caixa estourando), com
  os auxiliares ignorados pelo git; o texto e a imagem das 5 páginas idênticos aos do PDF anterior; ZIPs refeitos
  com ele, o mesmo PDF nos três.

### 2026-12-12 — Controlador: o 429 mantém o item pendente

- **Objetivo:** corrigir o achado da conferência geral. O 429 da API (muitas chaves erradas vindas do mesmo IP)
  caía em "outros 4xx" no controlador, e o item virava `rejeitada`: nunca mais era enviado.
- **Quando acontece:** sozinho, um controlador com a chave errada não chega ao limite, porque a espera crescente
  (10, 20, 40… s) o deixa bem abaixo de 20 erros por minuto. Acontece quando o IP é dividido com outro cliente que
  erra a chave (hubs atrás do mesmo roteador, por exemplo): a API bloqueia o IP, e até o controlador com a chave
  certa recebe 429.
- **Feito:** `envio.py` trata o 429 como pedido de espera: o item continua pendente e a espera crescente é
  acionada, como no 5xx (`interpretar` e `resultados_do_lote`, com `_rejeicao` para os 4xx que rejeitam). No lote,
  um 429 não faz as leituras irem uma por uma (só daria mais 429). 4 testes novos em
  `controlador/tests/test_envio.py`. Docs: fluxo de `arquitetura.md`, `decisoes.md`, relatório (passo 4).
- **Verificado:**
  - os 4 testes novos falharam antes da correção e passam depois; 171 testes no PC e 258 com o PostgreSQL;
    `ruff check` limpo;
  - na pilha (`COMPOSE_PROJECT_NAME=ilpi-429`, com a imagem nova): 50 requisições com a chave errada mandadas de
    dentro do contêiner `controlador-101` (o mesmo IP) deram 40 vezes 401 e 10 vezes 429. O controlador, com a
    chave certa, recebeu 429 em três rodadas ("não enviado… Nova tentativa em 10, 20, 40 s"), manteve as leituras
    pendentes e mandou as 10 acumuladas quando a janela passou. No SQLite do 101, todas as 120 leituras como
    `enviada`, nenhuma rejeitada; `conferir.py` confere; nenhum segredo nos logs;
  - relatório: 5 páginas, sem caixa estourando; PDF e ZIPs refeitos, o mesmo PDF nos três.

### 2026-12-12 — Revisão dos PRs do expurgo e do limite de tentativas; relatório, PDF e ZIPs refeitos

- **Objetivo:** revisar os PRs #1 (`expurgo-agendado`) e #2 (`limite-tentativas`) do Dimitri antes do merge e,
  depois dele, deixar o relatório e a entrega de acordo com o código.
- **Revisão** (Henrique Santiago): código lido inteiro e a pilha rodada para cada PR. Pedidos e atendidos: o
  intervalo do expurgo sem conferência (0 rodava sem pausa; `1.5` reiniciava o contêiner sem parar); o comentário
  de `RETENCAO_LEITURAS_DIAS`; `isascii()` no `LIMITE_FALHAS_CHAVE`; o 429 na ordem da tabela de códigos; e a nota
  sobre os clientes do host dividirem a contagem. Merge dos dois com merge commit, para o commit do expurgo, que
  também estava na branch do 429, entrar com o mesmo ID; as duas branches foram apagadas.
- **Feito depois do merge:**
  - `relatorio/figuras/arquitetura.png` exportada de novo, com o contêiner `expurgo`. No Mermaid de
    `arquitetura.md`: o rótulo virou "a cada 24 h (padrão)", porque o nome da variável quebrava no meio; e as setas dos
    contêineres de um componente só (`api`, `painel`, `expurgo`, `db`) passaram a apontar para a moldura do
    contêiner, e não para a caixa de dentro. Apontando para a caixa, o Mermaid esticava a moldura até onde as setas
    entravam (a do `api` ficava três vezes mais larga que o conteúdo); apontando para a moldura, ele desenha cada
    contêiner à parte, do tamanho do conteúdo. No relatório, a figura ocupa 88% da largura, para caber na página 1;
  - relatório: seis contêineres e o `expurgo` na descrição, na ordem de subida e na tabela de interfaces; o 429
    na autenticação; a retenção agendada no fluxo; 254 testes na verificação; a equipe com o nome completo do
    Dimitri (Dimitri de Moura Garcia);
  - PDF no nome padrão e os três ZIPs refeitos; o do Dimitri renomeado para `Dimitri_de_Moura_Garcia.zip`.
- **Verificado:**
  - PR #1, na branch corrigida: 151 testes no PC e 238 com o PostgreSQL; `subir.py --do-zero` com os 6
    contêineres; `demonstrar.py` 25 de 25; Postman 104 requisições e 306 asserções; `conferir.py` confere;
    `flask expurgar` no contêiner; com o intervalo em 0, o expurgo fica parado com a mensagem; com `1.5` e `12h`,
    sai com a mensagem de valor inválido; sem a variável, volta ao laço de 24 h;
  - PR #2, já com a `main` juntada (a mesma árvore que entrou na `main`): 167 testes no PC e 254 com o
    PostgreSQL; `ruff check` limpo; a mesma pilha, demonstração, Postman e conferência; com a janela zerada, 45
    chaves erradas do host deram 40 vezes 401 (20 em cada worker do gunicorn) e 5 vezes 429; a chave certa logo
    depois, 429 com `Retry-After: 60`; o `/saude`, 200; depois da janela, a chave certa voltou a 200;
  - nenhum segredo do `.env` nos logs das duas pilhas;
  - relatório: 5 páginas, nenhuma caixa estourando a margem, cada página conferida como imagem; o PDF sem
    caminhos locais; o mesmo PDF (mesmo SHA-256) nos três ZIPs.
- **Conferência geral, depois do relatório refeito:**
  - docs, README e índice da entrega comparados com o código (variáveis do `.env-example`, do Compose e de
    `desenvolvimento.md`; números do relatório; listas de contêineres); acertados o índice da entrega, a situação
    no topo de `arquitetura.md` e o 429 no README. Links relativos e âncoras dos `.md`: nenhum quebrado;
  - ZIPs: só os três, cada um com o `.env` (os nomes do `.env-example`, as obrigatórias preenchidas, o mesmo nos
    três) e o PDF igual ao do repositório;
  - reprodução limpa: clone novo, com o `.env` tirado do ZIP e o Python da máquina, só os passos do README:
    `subir.py` com os 6 contêineres; `demonstrar.py` 25 de 25; Postman 104 requisições e 306 asserções;
    `conferir.py` confere; 254 testes com o PostgreSQL; o painel responde; nenhum segredo nos logs;
  - achado: o controlador tratava um 429 como "outro 4xx" e marcava o item como `rejeitada` (sem reenvio), quando
    deveria mantê-lo pendente e tentar depois. Corrigido no mesmo dia (entrada seguinte).

### 2026-12-11 — Limite de tentativas com chave errada

- **Objetivo:** proteger a chave de API contra força bruta. Ela é a única autenticação, e não havia limite de
  tentativas.
- **Feito:**
  - `autenticacao.py`: a classe `LimiteDeFalhas` conta, por IP, os 401 do último minuto (janela deslizante num
    `deque`, com trava para o servidor de desenvolvimento, que usa threads, e limpeza dos IPs antigos). Passando do
    limite, o `before_request` responde 429 com `Retry-After` antes de conferir a chave, então nem a chave certa
    entra até a janela passar. O bloqueio gera um aviso no log, uma vez. O `/saude` continua de fora;
  - `criar_app(limite_falhas=…)` e a variável `LIMITE_FALHAS_CHAVE` (vazia ou 0: sem limite; inválida: a API não
    sobe). No Compose, 20. Fora dele, desligado, porque os testes de permissão erram a chave centenas de vezes;
  - `api/tests/test_limite_falhas.py` (15 testes, no PC, com relógio falso);
  - docs: `api.md` (429 nos códigos e na autenticação), README, `decisoes.md`, `desenvolvimento.md`,
    `.env-example`.
- **Verificado:**
  - testes: 166 no PC; com o PostgreSQL, 252 de 253. A falha (`test_admissao_confere_vaga_e_abre_estadia`) não vem
    desta mudança: o teste compara a data de entrada, no fuso da ILPI, com a data em UTC, e quebra entre 21 h e
    meia-noite de Brasília. `ruff check` limpo;
  - erro plantado: o bloqueio deixando passar a chave certa. Pego por 2 testes;
  - gunicorn com `LIMITE_FALHAS_CHAVE=20`, contra um PostgreSQL com o DDL: 20 vezes 401, a 21ª 429 com
    `Retry-After: 60`; a chave certa, logo depois, 429; o `/saude` 200;
  - a coleção do Postman espera 401 em 5 requisições e a demonstração em 3: as duas ficam abaixo do limite;
  - não verificado aqui: a pilha completa no Compose (as imagens do Docker Hub não estavam acessíveis). Antes do
    merge, rodar `python subir.py`, `python demonstrar.py` e `python testar_postman.py`.
- **Revisão (Henrique Santiago, 2026-12-12):** a pilha completa foi rodada por ele (6 contêineres, demonstração 25 de 25,
  Postman 306 de 306 duas vezes, `conferir.py` confere, 429 na pilha). Ajustes: `"²".isdigit()` é True e o `int()`
  quebrava sem a mensagem de `LIMITE_FALHAS_CHAVE` inválido (agora `isascii() and isdigit()`, com teste); a linha
  do 429 na tabela de códigos de `api.md` foi para depois da do 409; e `api.md` explica que os clientes do host
  dividem a contagem, porque chegam à API pelo IP do gateway do Docker.

### 2026-12-11 — Retenção das leituras agendada

- **Objetivo:** o item de Futuro "retenção agendada". O `flask expurgar` só rodava na partida da API, então uma API
  que ficasse meses no ar nunca apagava as leituras antigas.
- **Feito:**
  - `docker-compose.yml`: serviço `expurgo`, com a imagem da API e outro comando: um laço `sh` que espera
    `INTERVALO_EXPURGO_HORAS` e roda `flask expurgar`. Espera antes da primeira rodada, porque a API acabou de
    expurgar na partida. Uma falha (banco fora do ar) só é registrada no log, e o laço segue. `init: true` para o
    `docker stop` não esperar 10 s. Sobe depois da API saudável (o esquema já foi conferido). Não publica porta;
  - `.env-example` com `INTERVALO_EXPURGO_HORAS`;
  - docs: README, `arquitetura.md` (diagrama, componentes, interfaces, fluxo, ordem de subida), `decisoes.md`,
    `desenvolvimento.md`.
- **Verificado:**
  - `docker compose config` aceita o arquivo, com o comando, o ambiente, o `init` e o `depends_on` do serviço novo;
  - o laço, num contêiner mínimo com um `flask` falso que falha: o `$$((…))` chega ao `sh` como aritmética, a falha
    imprime o aviso e o laço continua, e o `docker stop` leva 0,1 s;
  - `flask expurgar` com só as variáveis do serviço, contra um PostgreSQL com o DDL e o cadastro inicial: a leitura
    de 200 dias saiu, a de hoje ficou; a segunda rodada apagou 0;
  - testes: 151 no PC; com o PostgreSQL, 237 de 238. A falha (`test_admissao_confere_vaga_e_abre_estadia`) não
    vem desta mudança: o teste compara a data de entrada, no fuso da ILPI, com a data em UTC, e quebra entre 21 h e
    meia-noite de Brasília;
  - não verificado aqui: a pilha completa no Compose (as imagens do Docker Hub não estavam acessíveis). Antes do
    merge, rodar `python subir.py` e conferir `docker compose logs expurgo`.
- **Figura:** `relatorio/figuras/arquitetura.png` exportada de novo com o contêiner novo em 2026-12-12, com o
  relatório refeito (entrada desse dia).
- **Revisão do PR (Henrique Santiago, 2026-12-12):** o intervalo não era conferido. Com 0, o laço rodava `flask expurgar` sem
  pausa; com `1.5` ou `12h`, o `sh` recusava a conta, o contêiner saía e o `restart` o reiniciava sem parar. Agora
  vazio ou não inteiro sai com uma mensagem, e 0 desliga (`exec sleep infinity`, porque com `restart:
  unless-stopped` até um `exit 0` reiniciaria). Corrigido também o comentário de `RETENCAO_LEITURAS_DIAS` no
  serviço (vazio no `.env` vira 90, não "não apaga nada"). Verificado com 0, 00, 24, 1.5, 12h, -1 e vazio.

### 2026-12-09 — Coleção do Postman também sem o Postman CLI

- **Objetivo:** rodar a coleção do Postman sem instalar o Postman CLI, só com o Docker, como o resto do projeto.
- **Feito:** `testar_postman.py` com dois executores: o Postman CLI, se estiver no PATH; senão (ou com `--newman`),
  o Newman num contêiner descartável da imagem oficial `postman/newman:6-alpine`, na rede do Compose, contra
  `http://api:5000` (com `--tls`, `https://api:5000` e o certificado da autoridade local montado). README e docs
  atualizados; o relatório não muda (continua verdade que a coleção roda pelo Postman CLI).
- **Verificado:**
  - Postman CLI: 104 requisições, 306 asserções, nenhuma falha;
  - `--newman`: 104 e 306, nenhuma falha;
  - sem o Postman CLI no PATH, o script escolhe o Newman sozinho; com `-i "01 Saúde e autenticação"`, 9 requisições
    e 27 asserções (o `-i` vira `--folder`);
  - erro plantado no Newman (a chave de administração no lugar da do controlador): falham exatamente as 3
    asserções de 403, código de saída 1;
  - com TLS (`gerar_certificados.py`, `subir.py --tls`): Postman CLI e Newman, 306 de 306 cada; depois, a pilha de
    volta sem TLS, conferência "tudo confere", certificados apagados.

### 2026-12-08 — Melhorias na `main`; relatório, PDF e ZIPs refeitos

- **Objetivo:** levar as melhorias da branch `melhorias` para a `main` e deixar o relatório e os
  ZIPs coerentes com o sistema novo (decisão do grupo).
- **Feito:**
  - merge por fast-forward da `melhorias` na `main`;
  - relatório: cinco contêineres e o painel na descrição; figura da arquitetura exportada de novo (com o painel);
    tabela de interfaces com o painel e o TLS; MER gerado com as 13 tabelas do PostgreSQL e as 5 do SQLite (posições
    novas em `gerar_mer.py`); rotas novas, autenticação com chaves por dispositivo, fluxo com estados, lote e
    expurgo; verificação com 238 testes e a coleção do Postman de 104 requisições;
  - paginação: a tabela de rotas agora pode quebrar entre páginas (`xltabular`), porque transbordava no fim da
    página; os MERs ficam na seção 3 (`[H]`), o do SQLite antes do do PostgreSQL, em vez de flutuarem para depois da
    Verificação;
  - `.env` com os quatro nomes novos do `.env-example` (em branco: valem os padrões); PDF copiado para o nome padrão
    e os três ZIPs refeitos;
  - docs: o que dizia "na branch" passou a dizer "na `main`".
- **Verificado:**
  - relatório: 5 páginas, nenhuma linha estourando a margem, cada página conferida na imagem; nenhum caminho local
    nem menção indevida no PDF;
  - testes: 238 com o PostgreSQL e 151 sem; ruff;
  - reprodução limpa: clone novo da `main`, com o `.env` da entrega, num projeto Compose próprio: `subir.py --do-zero`
    com o Python da máquina, os cinco contêineres saudáveis; `demonstrar.py` com 25 de 25 passos; `conferir.py`
    "tudo confere"; `testar_postman.py` com 104 requisições e 306 asserções;
  - API parada por 40 s e religada: os pendentes zeraram em ~10 s, e a conferência continuou "tudo confere" (nada
    perdido nem duplicado);
  - nenhum dos segredos do `.env` nos logs dos cinco contêineres nem nas saídas da demonstração e do Postman;
  - os três ZIPs com o PDF novo (idêntico ao do repositório) e o `.env` com as 14 variáveis do `.env-example`;
  - no meio da verificação, o Docker Desktop não subia: um socket antigo em
    `%LOCALAPPDATA%\docker-secrets-engine` travava a partida; a pasta foi renomeada e o Docker voltou.

### 2026-12-08 — Branch `melhorias`

- **Objetivo:** fazer as melhorias que ficaram em Futuro depois da integração com o projeto integrativo, sem mexer
  na entrega: tudo na branch `melhorias`; a `main`, o relatório e os ZIPs ficam como entregues.
- **Feito:**
  - esquemas: no PostgreSQL, `detalhe` em `JSONB`, estado `reconhecido`, `reconhecido_em` e `atendido_em` no alerta,
    e as tabelas `alerta_evento`, `estado_hub`, `estado_pulseira` e `chave_api`; no SQLite, `hub.seq_alertas`,
    `detalhe` conferido como JSON e a fila `estado`;
  - API: o fluxo do alerta com reconhecimento, atendimento depois do hub e eventos; filtro `id_origem`; estado dos
    dispositivos; lote de leituras com savepoint por leitura; chaves por dispositivo (SHA-256, prefixo `disp_`, presas
    ao quarto, revogáveis); o dia no fuso `FUSO_HORARIO` (com `tzdata`); `flask expurgar`; o esquema conferido na
    partida; healthcheck por `verificar_saude.py`; TLS no gunicorn quando há certificado;
  - controlador: detalhe em objeto (formato do protocolo do projeto), estado do hub e da pulseira (gerador próprio,
    para não mudar a sequência da simulação), envio em lote, expurgo da fila uma vez por hora, `--verify` com TLS;
  - painel de leitura (`painel/`, contêiner `painel`); `docker-compose.tls.yml` e `gerar_certificados.py`;
  - scripts: `subir.py --tls`, `demonstrar.py` com 25 passos (e o TLS do contêiner), `conferir.py` contando o
    expurgado e as ações de cuidador, `testar_postman.py --tls`; coleção do Postman com 104 requisições;
  - testes novos (`api/tests/test_melhorias.py`, `painel/tests/`, e nos DDLs e no controlador) e docs.
- **Verificado:**
  - testes: 151 no PC; 238 contra um PostgreSQL descartável; ruff limpo;
  - erros plantados pegos, cada um pelo teste certo: a trava do quarto desligada (`test_chave_de_dispositivo`) e o
    409 de volta no atendimento depois do hub (`test_atendimento_depois_de_o_hub_encerrar`);
  - ponta a ponta, numa pilha com outro nome de projeto (os volumes da `main` não foram tocados): subida do zero com
    os cinco contêineres saudáveis; controladores mandando o estado dos dispositivos e as leituras em lote;
    demonstração com 25 de 25 passos (a chave criada escondida, nenhuma chave do `.env` na saída); conferência
    SQLite × PostgreSQL "tudo confere"; Postman com 104 requisições e 306 asserções;
  - com TLS: controladores e painel por HTTPS; demonstração 25 de 25 com `--verify`; Postman `--tls` com 306 de 306;
    um cliente sem a autoridade local recebe `CERTIFICATE_VERIFY_FAILED`;
  - o painel conferido no navegador; ali apareceu um defeito, corrigido: o `pyfloat` do Faker não arredondava a
    `prob` da queda (`0.8599992262582006`).

### 2026-12-08 — Correções levantadas na integração com o projeto integrativo

- **Objetivo:** avaliar as melhorias registradas em 2026-12-07 e corrigir já as que são defeito do
  trabalho atual. As outras continuam em Futuro, em [`pendencias.md`](pendencias.md).
- **Feito:**
  - `api.md`: a resolução de alerta passou para o papel de administração na visão geral das rotas (a chave de
    consulta só faz `GET`; o relatório já dizia administração);
  - `relatorio/gerar_mer.py`: caminho próprio para a seta `pulseira` → `idoso`, que passava pelo canto da tabela
    `alerta`; MER gerado de novo, PDF compilado e copiado para o nome padrão, três ZIPs refeitos;
  - Futuro: notas novas em três itens (o 409 do atendimento depois que o hub encerra o alerta; o `id_origem` único
    só no quarto; o expurgo da fila junto com o `conferir.py`).
- **Verificado:**
  - o caminho foi testado antes numa cópia; na página final, a seta contorna `alerta` e entra em `idoso` na linha
    `id_idoso`, e o resto do desenho não mudou;
  - 4 páginas, nenhuma linha estourando a margem; o PDF de cada ZIP é idêntico ao do repositório, com o `.env` de
    antes; nenhum caminho local nem menção indevida no PDF;
  - as outras sugestões conferidas no código: nada apaga a fila do controlador; `GET /alertas` não filtra por
    `id_origem`; ocupantes pelo dia UTC (`daos.py`); `detalhe` é objeto no protocolo do projeto e texto aqui.

### 2026-12-07 — Pendências: como o projeto integrativo usa este banco

- **Objetivo:** corrigir o item da integração em Concluído. O projeto integrativo deixou de usar este repositório
  como submódulo: o grupo decidiu guardar lá só a parte que roda, sem o relatório, o enunciado, os docs e os testes
  desta disciplina.
- **Feito:** `pendencias.md`, Concluído: o que o projeto copia (a API sem os testes, os dois DDL e a fila de envio
  do controlador), de qual commit (`ab4fcf2`) e que uma mudança aqui é copiada de novo para lá.
- **Verificado:** só documentação; nenhum código, teste, PDF ou ZIP mudou.

### 2026-12-07 — Pendências: o que a integração com o projeto integrativo mostrou

- **Objetivo:** registrar aqui as melhorias que apareceram ao ligar este banco à central do projeto integrativo,
  para fazê-las depois.
- **Feito:**
  - `pendencias.md`: em Futuro, as melhorias do modelo (`detalhe` em `JSONB`, estado "reconhecido" e auditoria,
    dia local no histórico, estado do hub e da pulseira, retenção das leituras), da API (filtro `id_origem`), da
    segurança, do controlador (expurgo da fila) e do MER do relatório (a seta `pulseira` → `idoso` sobre
    `alerta`);
  - uma divergência na documentação: em `docs/api.md`, a resolução de alerta aparece com o papel "consulta", mas
    a matriz de `autenticacao.py` só deixa a consulta fazer `GET` (a resolução pede a chave de administração);
  - em Concluído, a integração com a central do projeto, feita no repositório de lá; o item "levar este esquema
    para a central" saiu de Futuro.
- **Verificado:** só documentação; nenhum código, teste, PDF ou ZIP mudou.

### 2026-12-07 — Relatório: verificação com o Postman

- **Objetivo:** levar os testes com o Postman para a seção Verificação do relatório.
- **Feito:**
  - `relatorio.tex`: um item novo na Verificação (coleção, o que ela cobre, o erro plantado) e o Postman entre as
    ferramentas de desenvolvimento;
  - PDF compilado e copiado para o nome padrão; os três ZIPs de `entrega/` refeitos com o `.env` de antes e o PDF
    novo.
- **Verificado:**
  - 4 páginas, nenhuma linha estourando a margem; o link do repositório continua na primeira página;
  - o PDF de cada ZIP é idêntico ao do repositório, e o `.env` dos ZIPs é o mesmo de antes;
  - nenhum caminho local nem menção indevida no texto ou nos metadados do PDF.

### 2026-12-07 — Testes da API com o Postman

- **Objetivo:** testar a API também com o Postman (o Postman CLI está instalado na máquina de desenvolvimento) e
  deixar a coleção no repositório.
- **Feito:**
  - `postman/ilpi.postman_collection.json`: 75 requisições em 7 pastas (saúde e autenticação; cadastro; ingestão com
    a chave do controlador; consultas com a de consulta; resolução e transferência; limites; limpeza), com 218
    asserções tiradas de [`api.md`](api.md). Uma asserção comum confere, em toda resposta, o JSON e o formato
    `{"erro": ...}` dos erros;
  - `postman/ilpi.postman_environment.json`, com as chaves em branco;
  - `testar_postman.py` na raiz: lê as chaves do `.env` e roda com `--no-report-events`;
  - README, [`desenvolvimento.md`](desenvolvimento.md), [`api.md`](api.md) e [`decisoes.md`](decisoes.md)
    atualizados. O relatório não muda.
- **Verificado:**
  - contra o Compose: 75 requisições e 218 asserções, nenhuma falha (código 0); uma pasta só (`-i`), com o ambiente
    do arquivo (`-e`): 27 de 27;
  - erro plantado (a chave de administração no lugar da do controlador): falham exatamente as 3 asserções de 403 do
    controlador, com código 1;
  - nenhuma sobra no banco depois das rodadas; as chaves não aparecem na saída do CLI;
  - o `conferir.py` acusou uma leitura do quarto102 faltando no PostgreSQL. Era a que o erro plantado da Fase 6
    (2026-12-04) apagou e que não tinha sido reposta. Ela voltou a pendente no SQLite, o controlador a reenviou pelo
    HTTPie (201) e a conferência voltou a "tudo confere".

### 2026-12-04 — Pasta `aulas/` fora do GitHub

- **Objetivo:** não publicar a pasta `aulas/`. Os slides já ficavam fora; o índice (`aulas/README.md`) era
  versionado.
- **Feito:**
  - `aulas/` inteira no `.gitignore`; o índice saiu do git e continua só no disco;
  - `desenvolvimento.md` cita as aulas sem link; a decisão antiga foi riscada em `decisoes.md`;
  - o relatório não citava a pasta: o PDF e os ZIPs não mudam.
- **Verificado:** `git ls-files` sem `aulas/`; links relativos dos `.md` versionados apontando para arquivos
  versionados (script); testes passando; clone do GitHub sem a pasta.

### 2026-12-04 — Fase 7: GitHub, PDF e ZIPs

- **Objetivo:** publicar o repositório e deixar a entrega pronta. Repositório: https://github.com/HenriqueSantiagoUSP/Trabalho-Pratico-Integracao-de-Sistemas. Ordem dos NUSPs: alfabética.
- **Feito:**
  - relatório:
    - o link do repositório e a equipe em ordem alfabética;
    - compilado e copiado para o nome padrão (`relatorio/Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf`);
    - o `relatorio.pdf` da compilação passou a ficar fora do git;
  - `.env` da entrega: as 10 variáveis do `.env-example`. As chaves de administração, controlador e consulta são
    diferentes entre si, e a senha do banco é aleatória; as opcionais ficam em branco;
  - os três ZIPs em `entrega/` (fora do git): `Dimitri_Garcia.zip`, `Henrique_Guimaraes_Margarido.zip`,
    `Henrique_Santiago.zip`, cada um com o `.env` e o mesmo PDF;
  - antes do primeiro push, o histórico foi reescrito para tirar dois caminhos locais (`C:/Users/...`) que estavam em
    versões antigas de `arquitetura.md` e `decisoes.md`. O conteúdo atual não mudou, e um backup foi feito antes;
  - `remote` configurado e push da branch `main`;
  - o relatório dizia 188 testes; agora são 189 (o teste do `subir.py`). O PDF e os ZIPs foram refeitos.
- **Verificado:**
  - antes do push, em todas as revisões:
    - nenhuma atribuição nas mensagens;
    - nenhum `.env` versionado;
    - nenhum dos valores secretos do `.env`;
    - nenhum e-mail pessoal nem caminho local;
    - autor e committer só com o e-mail noreply;
  - o GitHub ficou no mesmo commit que o local (`git ls-remote`);
  - clone do GitHub numa pasta nova, com o `.env` extraído do ZIP, num projeto Compose próprio:
    - `subir.py` subiu tudo; `demonstrar.py` com 16 de 16 passos no código esperado; `conferir.py` conferiu os
      dois quartos;
    - `uv run pytest` passou nos 189 testes contra o banco desse Compose;
    - depois, `down -v --rmi local` sem sobras;
  - o PDF de cada ZIP é idêntico, byte a byte, ao do repositório; 4 páginas.

### 2026-12-04 — Fase 6: documentação de entrega

- **Objetivo:** deixar o trabalho pronto para outra pessoa reproduzir e avaliar: README, scripts auxiliares na raiz
  e relatório de até 5 páginas.
- **Feito:**
  - scripts da raiz (Python, só a biblioteca padrão):
    - `subir.py`: cria o `.env` se faltar e sobe com `--wait`;
    - `demonstrar.py`: 16 passos com o HTTPie de dentro do controlador, cada um com o código esperado;
    - `conferir.py`: o SQLite de cada controlador contra o PostgreSQL;
  - README final: o sistema, a figura da arquitetura, os papéis das chaves, tecnologias, como reproduzir, exemplos
    HTTPie (bash e PowerShell), estrutura, testes;
  - [`arquitetura.md`](arquitetura.md): diagrama Mermaid de cima para baixo no lugar do ASCII;
  - relatório (`relatorio/relatorio.tex`, 4 páginas):
    - descrição, arquitetura, MER dos dois bancos, endpoints, autenticação, fluxo do controlador e verificação;
    - o MER é gerado dos DDLs (`relatorio/gerar_mer.py`, TikZ, notação da aula 4.2);
    - a figura vem do Mermaid dos docs (`relatorio/exportar_figura.py`, pelo navegador);
  - `tests/test_scripts.py` (o `.env` criado pelo `subir.py`);
  - docs: [`desenvolvimento.md`](desenvolvimento.md) (scripts e relatório),
    [`decisoes.md`](decisoes.md#entrega-fase-6-2026-12-04), [`requisitos.md`](requisitos.md),
    [`relatorio/README.md`](../relatorio/README.md).
- **Verificado:**
  - testes no PC: 125 passando;
  - `demonstrar.py`: os 16 passos com o código esperado (200, 401, 201, 200 no reenvio, 400, 403, resolução 200 e
    depois 409, relatórios);
  - `conferir.py`: tudo confere nos dois quartos. Erro plantado: uma leitura apagada no PostgreSQL foi apontada,
    com saída 1;
  - cada exemplo HTTPie do README, rodado como está escrito contra o Compose, deu o código anunciado. O exemplo de
    transferência foi corrigido: dava 409 por outro motivo ("já está no quarto"), e não pelo quarto cheio;
  - reprodução limpa: clone novo, sem `.env`, num projeto Compose próprio (`reproducao`). O `subir.py` criou o
    `.env` e subiu tudo; o `demonstrar.py` passou nos 16 passos; o `conferir.py` conferiu os dois quartos. Depois,
    `down -v --rmi local` sem sobras;
  - relatório: compila sem caixas estouradas, em 4 páginas (`pdfinfo`); conferido página a página como imagem.
    `exportar_figura.py` gerou a figura (2428 × 2054) de novo e terminou sozinho.
- **Corrigido no caminho:**
  - `demonstrar.py` desempacotava dois valores de uma função que devolve três;
  - o `--pretty=format` do HTTPie reordenava as chaves do JSON: trocado por `--pretty=none`, com a formatação feita
    pelo script;
  - `conferir.py` exigia igualdade e acusava "pendente" como falha, o que dava falso alarme com os controladores
    rodando;
  - as figuras da arquitetura e do MER, na primeira versão, ficariam com texto de uns 4 pt na página.
- **Falta:** o link do GitHub e a ordem dos NUSPs no relatório (Fase 7).

### 2026-12-04 — Fase 5: segurança

- **Objetivo:** provar, com testes que continuam rodando, que toda rota exige a chave, que o SQL é parametrizado e
  que segredos e portas estão protegidos; com o tempo que sobrou, a chave por papel (D3).
- **Feito:**
  - `autenticacao.py`:
    - papéis: `API_KEY` = administração (tudo); `API_KEY_CONTROLADOR` = só `POST /leituras` e `/alertas`;
      `API_KEY_CONSULTA` = só `GET`; fora do papel, 403;
    - a API não sobe com chaves repetidas entre papéis; chave curta gera aviso;
  - `criar_app()`: corpo de até 64 KiB (413 em JSON);
  - Compose: a API recebe as três chaves, e os controladores usam a de controlador (com a de administração como
    alternativa); `.env-example` com as duas novas;
  - testes:
    - `api/tests/test_permissoes.py`: a matriz em todas as rotas, tirada do `url_map`; sem chave e com chave
      errada (inclusive pedaços dela) → 401; papel sem permissão → 403; papel com permissão passa (integração);
      chaves repetidas; chave curta; 413; 500 sem detalhes; `compare_digest`;
    - `api/tests/test_injecao.py`: injeção de SQL pela API;
    - `tests/test_seguranca.py`: SQL só com parâmetros (análise do código, com erros plantados embutidos),
      `.env-example`, portas, contêineres sem root, `.env` fora do git;
  - docs: [`api.md`](api.md#autenticação), [`decisoes.md`](decisoes.md#segurança-fase-5-2026-12-04),
    [`desenvolvimento.md`](desenvolvimento.md), [`requisitos.md`](requisitos.md).
- **Verificado:**
  - testes no PC: 124 passando (64 de integração pulados);
  - integração: 188 passando, contra um PostgreSQL descartável e contra o do Compose, sem deixar schema de teste;
  - erros plantados:
    - o relatório de temperatura virando rota pública e a consulta podendo tudo: pegos;
    - a chave aceita por prefixo: **não** foi pego de primeira, porque nenhuma chave errada era um pedaço da certa.
      A matriz passou a tentar prefixo, sufixo e espaço, e um teste confere o `compare_digest`; replantado, o erro
      foi pego por dois testes;
  - ponta a ponta:
    - os controladores enviam com a chave de controlador (201);
    - pelo HTTPie do host: administração 200/201/404; controlador 403/201/403; consulta 200/403/403; sem chave
      401; `/saude` 200;
    - só a API (`127.0.0.1:5000`) e o banco (`127.0.0.1:5433`) publicam portas;
  - nenhuma das quatro chaves e nem a senha do banco aparecem nos logs dos contêineres (contagem por script, sem
    exibir os valores);
  - `ruff check` limpo.
- **Corrigido no caminho:** a primeira contagem de segredos nos logs (no PowerShell) leu um padrão vazio e deu
  8251 para tudo; foi refeita em Python, conferindo que nenhum padrão é vazio.

### 2026-12-04 — Fase 4: API completa

- **Objetivo:** portar da tarefa o resto da API (cadastro, consultas, transferência, resolução, relatórios) para o
  psycopg 3, seguindo o contrato.
- **Feito:**
  - `daos.py`:
    - `TabelaDAO`: o CRUD de cada tabela com `psycopg.sql`, a partir de nomes fixos;
    - DAOs de ILPI, quarto, sensor, cuidador, pulseira, idoso (busca por nome, idosos da ILPI, transferência) e
      histórico;
    - lista de leituras e de alertas com filtros; ocupantes do alerta; os três relatórios;
  - rotas novas:
    - `cadastro.py`: ILPIs, quartos, sensores, cuidadores, pulseiras, idosos da ILPI, leituras do quarto;
    - `idosos.py`: CRUD, transferência, histórico;
    - `relatorios.py`;
    - `GET /leituras`, `GET /alertas`, `DELETE /alertas/<id>`, `POST /alertas/<id>/resolucao`,
      `GET /alertas/<id>/ocupantes`;
  - regras:
    - vaga conferida com o quarto travado;
    - `PUT /idosos` não troca de quarto;
    - a capacidade do quarto não fica menor que os ocupantes;
    - referência inexistente no corpo → 400; registro em uso → 409;
  - cadastro inicial: a ILPI Vila Sônia (quartos 201 e 202, três residentes com pulseira) e três cuidadores por ILPI;
  - `validacao.py`: código, MAC, inteiro positivo, referência, filtros da URL (opção, instante, limite);
  - testes: `api/tests/test_cadastro.py` e `api/tests/test_consultas.py`;
  - docs: [`api.md`](api.md) (todas as rotas *testadas*, campos das respostas, regras novas),
    [`decisoes.md`](decisoes.md#api-completa-fase-4-2026-12-04).
- **Verificado:**
  - testes no PC: 107 passando (60 de integração pulados);
  - integração: 167 passando contra um `postgres:17-alpine` descartável. Também passam rodando as consultas antes do
    cadastro, então não dependem da ordem;
  - os mesmos 167 passam contra o PostgreSQL do Compose, sem deixar schema de teste para trás;
  - ponta a ponta:
    - API nova sobre os volumes da Fase 3: o cadastro idempotente acrescentou só a Vila Sônia e os cuidadores;
    - pelo HTTPie do host: as ILPIs, os idosos da ILPI com pulseira, as leituras do quarto e os ocupantes no dia;
    - a resolução de um alerta ativo do controlador → 200; de novo → 409 "o alerta já está resolvido";
    - a transferência para um quarto cheio → 409;
    - os relatórios de atendimentos (a cuidadora com 1 alerta) e de temperatura por quarto;
  - subida do zero (`down -v`), a terceira desde o início: 8 s até os controladores; o cadastro completo entrou; a
    conferência SQLite × PostgreSQL bateu item por item nos dois quartos;
  - `ruff check` limpo.
- **Corrigido no caminho:**
  - as fixtures constantes dos testes passaram a ter escopo de sessão (a de módulo `ids` não podia usá-las);
  - a fixture `ids` passou a olhar só as ILPIs do cadastro inicial, porque os testes de cadastro criam outras, sem
    cuidadores.
- **Não verificado:** a reprodução limpa a partir de um clone novo (Fase 6).

### 2026-12-03 — Fase 3: controlador completo

- **Objetivo:** o controlador simular o hub inteiro (sensores e alertas), com o Faker, e o envio sobreviver à API fora
  do ar sem perder nem duplicar; dois quartos no Compose.
- **Feito:**
  - `controlador/hub/simulacao.py`:
    - portas e presença por eventos;
    - temperatura em passeio aleatório;
    - alerta de temperatura com histerese;
    - alertas sorteados com desfecho ("estou bem", resolvido pelo hub ou à espera do cuidador);
    - detalhes gerados pelo Faker; semente opcional;
  - `banco_local.py`: alertas com upsert no outbox, gravação de cada passo numa transação, tabela escolhida por lista
    de permitidas;
  - `envio.py`: `POST /alertas` pelo HTTPie, alertas antes das leituras, limite por rodada, espera exponencial
    (10 → 300 s);
  - `__main__.py`: histórico fictício num banco novo e as variáveis `PULSEIRA`, `HISTORICO_HORAS`,
    `ALERTAS_POR_HORA`, `LIMITE_POR_RODADA` e `SEMENTE`;
  - API:
    - `POST /alertas` (upsert, 409 para alerta encerrado ou com outro tipo/início, idoso deduzido) e
      `GET /alertas/<id>`;
    - cadastro inicial com 3 idosos (Faker), pulseiras `a1b2c3`, `b2c3d4` e `d4e5f6` e as estadias;
    - Faker no grupo `api`;
  - Compose com `controlador-101` e `controlador-102` (âncora YAML, volumes próprios); `.env-example` com as
    variáveis opcionais;
  - testes da simulação, dos alertas, da espera, da validação e da ingestão de alertas, e do cadastro idempotente;
  - docs: [`arquitetura.md`](arquitetura.md) (fluxo novo), [`api.md`](api.md), [`banco.md`](banco.md),
    [`desenvolvimento.md`](desenvolvimento.md) (variáveis), [`decisoes.md`](decisoes.md#controlador-completo-fase-3-2026-12-03).
- **Verificado:**
  - testes no PC: 107 passando (38 de integração pulados);
  - integração: 145 passando contra um `postgres:17-alpine` descartável;
  - ponta a ponta, com os volumes apagados antes:
    - subida em 17 s; o cadastro inseriu 3 idosos e 3 pulseiras;
    - cada controlador gerou 1 h de histórico (98 e 102 leituras; 20 e 7 mudanças de alertas) e o enviou em cerca
      de 1,5 min, sem nenhuma rejeição;
  - resiliência:
    - API parada por 40 s: o envio esperou 10, 20 e 40 s entre tentativas, e as leituras se acumularam;
    - depois de religar, tudo foi enviado;
    - conferência item por item (script) entre o SQLite de cada controlador e o PostgreSQL, sem pendentes nem
      rejeitados: mesmas leituras pelo `id_origem`, sem duplicata, e mesmos alertas com o mesmo estado e fim;
      quarto101: 116 leituras e 12 alertas; quarto102: 121 e 4;
  - idoso deduzido: todos os alertas com pulseira têm idoso; sem pulseira, os do quarto101 (dois ocupantes) ficaram
    sem e o do quarto102 (um ocupante) com;
  - `GET /alertas/1` pelo HTTPie do host devolveu o alerta com `detalhe` e `id_idoso`;
  - `ruff check` limpo.
- **Corrigido no caminho:**
  - o `popular()` usava `fetchone()[0]`, que quebraria com as conexões `dict_row` do pool no contêiner; passou a
    usar um cursor de tuplas;
  - a mensagem "API fora do ar" aparecia durante a espera mesmo com a API de volta; virou "envio em espera depois de
    uma falha".
- **Não verificado:** a reprodução limpa a partir de um clone novo (Fase 6).

### 2026-12-03 — Fase 2: esqueleto ponta a ponta no Compose

- **Objetivo:** uma leitura percorrer controlador → HTTPie → API com chave → PostgreSQL, com tudo em contêineres.
- **Feito:**
  - `api/servidor/`: `criar_app()`, chave de API em `before_request` com `hmac.compare_digest`, pool do psycopg,
    tratadores de erro em JSON (exceções do psycopg por SQLSTATE), `GET /saude`, `GET /`, `POST /leituras`
    (idempotente), `GET /leituras/<id>`, `flask popular` (ILPI butanta, quartos 101 e 102, 4 sensores em cada);
  - `controlador/hub/`: banco local sobre o DDL de `sql/`, envio com o HTTPie em subprocesso (sem shell), decisão
    pelo código de saída e pela linha de status, laço com temperatura simulada;
  - Dockerfiles (`python:3.12-slim`, usuário sem privilégio, gunicorn na API), `docker-compose.yml` (healthchecks,
    `depends_on` por saúde, volumes nomeados, portas em `127.0.0.1`), `.env-example`;
  - testes: `api/tests/` (chave, validação, ingestão) e `controlador/tests/` (banco local, comando do HTTPie,
    rodada de envio com HTTPie falso);
  - runbook do Compose em [`desenvolvimento.md`](desenvolvimento.md#docker-compose); decisões em
    [`decisoes.md`](decisoes.md#esqueleto-ponta-a-ponta-fase-2-2026-12-03).
- **Verificado:**
  - testes no PC: `uv run pytest`, 73 passando (28 de integração pulados), em 2,3 s;
  - integração: 101 passando contra um `postgres:17-alpine` descartável;
  - ponta a ponta, com os volumes apagados antes: `docker compose up --build -d` sobe em 20 s, na ordem db
    (saudável) → api (saudável) → controlador. O cadastro inicial inseriu 1 ILPI, 2 quartos e 8 sensores, e o
    controlador enviou uma leitura a cada 10 s, com `POST /leituras 201` e `User-Agent: HTTPie/3.2.4` no log da
    API. As 4 primeiras leituras estavam no PostgreSQL, com latência abaixo de 1,5 s;
  - pelo host, com o HTTPie:
    - `GET /saude` sem chave → 200; `GET /leituras/1` sem chave ou com chave errada → 401, com a chave → 200;
    - `POST` de uma porta com `-03:00` → 201 + `Location`, gravado em UTC; o reenvio → 200; sensor inexistente →
      400;
  - resiliência:
    - `docker compose stop api` por 25 s: as leituras ficaram pendentes no SQLite;
    - depois do `start`: as 3 acumuladas foram enviadas;
    - no fim, 12 enviadas no SQLite = 12 no PostgreSQL, com 12 `id_origem` distintos;
  - `docker compose stop` do controlador em 0,4 s (SIGTERM tratado) e da API em 0,7 s;
  - `ruff check` limpo.
- **Não verificado:** a reprodução limpa a partir de um clone novo (Fase 6).

### 2026-12-03 — Decisões D1–D9 e Fase 1 (contrato, MER, DDLs, esqueleto uv)

- **Objetivo:** fechar a abordagem e escrever o contrato e o modelo de dados antes do código.
- **Decidido:**
  - D1–D9 com as recomendações da Fase 0 ([`decisoes.md`](decisoes.md#abordagem-2026-12-03));
  - D8: relatório em LaTeX e diagramas em Mermaid;
  - NUSP do Dimitri: 16862224.
- **Feito:**
  - [`api.md`](api.md): convenções, autenticação, ingestão idempotente (`POST /leituras`, `POST /alertas` com
    upsert), consultas, CRUD do porte da tarefa, relatórios;
  - [`banco.md`](banco.md): MER dos dois bancos em Mermaid, restrições, correspondência SQLite → PostgreSQL;
  - `sql/api_postgres.sql`: porte das 9 tabelas, com `gadget` → `pulseira`, `evento_sensor` → `leitura`,
    `id_mqtt` → `id_origem`, `alerta.tipo` corrigido e colunas de ingestão;
  - `sql/controlador_sqlite.sql`: `hub`, `sensor`, `leitura` e `alerta` com colunas de envio (outbox);
  - `pyproject.toml` com um grupo por aplicação, `uv.lock` (Python 3.12.16), `api/requirements.txt` e
    `controlador/requirements.txt` exportados;
  - `tests/test_sql_sqlite.py` e `tests/test_sql_postgres.py`;
  - decisões da Fase 1 em [`decisoes.md`](decisoes.md#modelo-de-dados-e-contrato-fase-1-2026-12-03).
- **Verificado:**
  - testes no PC: `uv run pytest`, 22 testes do SQLite passando (os 19 do PostgreSQL pulados sem banco);
  - integração: com um `postgres:17-alpine` descartável na 5433, os 41 testes passam;
  - o DDL montado em `/docker-entrypoint-initdb.d` criou as 9 tabelas na primeira subida, e rodou de novo pelo `psql`
    sem erro (só avisos "already exists");
  - erros plantados: sem o `CHECK` de formato do instante no SQLite, 5 testes falham; com `REAL` no lugar de
    `DOUBLE PRECISION`, o teste da média falha (`23.399999618530273 == 23.4`). O primeiro teste de `REAL`
    comparava só o valor lido, que o psycopg devolve certo; foi trocado pela média, onde o erro aparece;
  - os dois diagramas Mermaid passam no parser do Mermaid 11 (página local no navegador) e renderizam;
  - `uv run http --offline` monta o corpo de `POST /leituras` igual ao contrato;
  - `ruff check` limpo.
- **Não verificado:** a revisão do contrato pelo grupo.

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
  - `README.md`, `docs/` (estado, pendências, decisões, requisitos, arquitetura, desenvolvimento);
  - índices de `relatorio/` e `aulas/`;
  - `enunciado.pdf` levado da raiz para `relatorio/`. Ele estava aberto em outro programa e não pôde ser movido;
    foi copiado (cópia conferida com `cmp`) e o da raiz foi apagado quando o programa o liberou.
- **Verificado:**
  - os links relativos entre os `.md` apontam para arquivos que existem (script);
  - `git ls-files --eol` mostra LF no índice;
  - `git check-ignore` confirma os slides fora do git e o índice dentro.
