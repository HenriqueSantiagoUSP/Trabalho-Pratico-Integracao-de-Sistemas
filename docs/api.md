# Contrato da API

**Fonte única da verdade** das rotas, payloads, códigos de status e autenticação. Qualquer mudança aqui acompanha, no
mesmo commit, o código da API **e** o do controlador ([`desenvolvimento.md`](desenvolvimento.md#como-trabalhamos)).
O esquema por trás está em [`banco.md`](banco.md) e em `sql/api_postgres.sql`; a arquitetura em
[`arquitetura.md`](arquitetura.md).

Situação de cada rota: *proposto* (contrato escrito) → *implementado* → *testado* (testes automáticos ou HTTPie,
anotado em [`estado.md`](estado.md)). A coluna "Situação" da visão geral diz em que pé está cada uma.

## Convenções

- **Endereço:** `http://127.0.0.1:5000` no host; `http://api:5000` dentro da rede do Compose.
- **JSON** em UTF-8, na entrada e na saída. Requisição com corpo precisa de `Content-Type: application/json` (o
  HTTPie põe sozinho).
- **Campos** em português, `snake_case`, com os nomes das colunas de `sql/api_postgres.sql`.
- **Datas:** `"AAAA-MM-DD"`. **Instantes:** ISO 8601 com fuso, `"2026-12-03T20:15:00Z"`. A entrada aceita `Z` ou
  um deslocamento (`-03:00`) e recusa instante sem fuso (400); a saída é sempre em UTC, com `Z`.
- **Dia da ILPI:** as datas do histórico de quarto (entrada, saída, transferência sem `data`) e o dia dos ocupantes
  de um alerta são do calendário no fuso `FUSO_HORARIO` (padrão `America/Sao_Paulo`), e não de UTC: às 22h de 7/12
  em São Paulo ainda é 7/12, embora em UTC já seja 8/12.
- **Ids gerados pelo banco** são inteiros e não vão no corpo do POST (aula 7.3). Ids que vêm de fora são texto: o
  MAC da pulseira (`id_pulseira`, 6 hexadecimais minúsculos), o `site` da ILPI, o `codigo` do quarto e o `id_origem`
  das leituras (UUID) e dos alertas (id do hub).
- **Criação:** 201, cabeçalho `Location` com a URL do recurso e o recurso no corpo. **Exclusão:** 204, sem corpo.
- **Erros:** corpo `{"erro": "mensagem em português"}` com o código abaixo.

| Código | Quando |
|---|---|
| 200 | sucesso de GET, PUT ou ação; **reenvio** de uma leitura ou de um alerta já recebidos; estado de dispositivo; lote |
| 201 | recurso criado |
| 204 | recurso apagado |
| 400 | corpo que não é um objeto JSON, campo ausente, tipo ou formato errado, valor fora da lista, referência a algo que não existe (por exemplo `id_quarto` ou o sensor de uma leitura) |
| 401 | chave de API ausente ou errada |
| 403 | chave válida, mas o papel dela não permite a operação; chave de dispositivo enviando dados de outro quarto |
| 413 | corpo da requisição maior que 64 KiB |
| 404 | o recurso **da URL** não existe |
| 405 | método não permitido na rota |
| 409 | conflito: valor duplicado, registro em uso (não pode ser apagado), regra de negócio (quarto sem vaga, alerta já encerrado) |
| 429 | muitas tentativas com chave errada vindas do mesmo IP (com `Retry-After`) |
| 500 | erro inesperado (corpo `{"erro": "erro interno"}`, sem detalhes) |
| 503 | `GET /saude` sem conexão com o banco |

## Autenticação

- **Toda rota exige o cabeçalho `X-API-Key`**, exceto `GET /saude`.
- A conferência é global, em `@app.before_request`, com comparação em tempo constante (`hmac.compare_digest`), como
  na aula 11.1 (slides 28–33). A chave recebida é comparada com todas as configuradas, sem parar na primeira.
- **Cada chave tem um papel**, com a matriz de permissões do slide 33:

  | Papel | Variável no `.env` | Pode | Quem usa |
  |---|---|---|---|
  | administração | `API_KEY` (obrigatória) | tudo | o grupo, na demonstração; o atendimento dos cuidadores |
  | controlador | `API_KEY_CONTROLADOR` (opcional) | só enviar: `POST /leituras`, `/leituras/lote`, `/alertas`, `/estados/hub` e `/estados/pulseira` | os controladores |
  | consulta | `API_KEY_CONSULTA` (opcional) | só `GET`, em qualquer rota menos `/chaves` | o painel de leitura |

  Sem as opcionais, só a chave de administração existe (e pode tudo). Os controladores usam a de controlador; se ela
  estiver em branco, a de administração.
- **401** `{"erro": "chave de API ausente ou inválida"}`: sem o cabeçalho, ou com uma chave que não é nenhuma das
  configuradas. Um pedaço da chave, ou a chave com um caractere a mais, também é recusado.
- **403** `{"erro": "a chave de <papel> não permite esta operação"}`: chave válida, mas o papel não pode a operação.
- **429** `{"erro": "muitas tentativas com chave de API inválida: tente de novo mais tarde"}`: o IP errou a chave
  (401) `LIMITE_FALHAS_CHAVE` vezes no último minuto (20 no Compose; 0 desliga). Até a falha mais antiga sair da
  janela, toda rota com chave responde 429 a esse IP, **mesmo com a chave certa** (senão, quem tenta adivinhar
  continuaria tentando), com o cabeçalho `Retry-After` em segundos. `GET /saude` nunca é limitado. A contagem fica
  na memória de cada worker do gunicorn (dois), então o limite efetivo chega ao dobro. Todo cliente que roda no host
  (HTTPie, Postman, `testar_postman.py`) chega à API com o mesmo IP, o do gateway da rede do Docker (por exemplo
  `172.18.0.1`), e divide a mesma contagem: rodar a coleção ou a demonstração várias vezes seguidas, dentro de um
  minuto, pode somar chaves erradas suficientes para um 429. Não é defeito: basta esperar o `Retry-After`.
- Sem chave, uma rota que não existe também responde **401** (não 404): a autenticação vem antes do roteamento, e
  quem não tem a chave não descobre quais rotas existem.
- Sem `API_KEY`, ou com duas chaves iguais em papéis diferentes, a API **não sobe**: erro na partida, em vez de
  aceitar qualquer chave. Chave com menos de 16 caracteres gera um aviso no log.
- Corpo de requisição maior que 64 KiB: **413**. Erro inesperado: **500** `{"erro": "erro interno"}`, sem detalhes
  (o detalhe vai só para o log da API).
- **Chaves por dispositivo** (além das três do `.env`): a administração cria uma chave para um dispositivo
  (`POST /chaves`), com o papel de controlador (presa a um quarto) ou de consulta, e a revoga (`DELETE /chaves/<id>`).
  Elas começam com `disp_`, e só essas são procuradas no banco, que guarda o SHA-256 delas, nunca a chave. A de um
  controlador só envia dados do próprio quarto: leitura, alerta ou estado de outro quarto dá **403**
  `{"erro": "a chave deste dispositivo não envia dados de outro quarto"}`. Revogada ou desconhecida: **401**.
- **TLS (opcional):** com o `docker-compose.tls.yml`, a API fala HTTPS, com um certificado assinado por uma
  autoridade local (`gerar_certificados.py`); os controladores e o painel conferem esse certificado.

Exemplos HTTPie neste documento usam `$API_KEY` (bash). No PowerShell: `X-API-Key:$env:API_KEY`.

## Visão geral das rotas

| Método | Rota | Finalidade | Quem usa | Situação |
|---|---|---|---|---|
| GET | `/saude` | a API está no ar e fala com o banco (sem chave) | healthcheck do Compose | *testado* |
| GET | `/` | lista das rotas | qualquer cliente | *testado* |
| POST | `/leituras` | **ingestão**: grava uma leitura de sensor (idempotente pelo `id_origem`) | controlador | *testado* |
| POST | `/leituras/lote` | **ingestão**: várias leituras numa requisição, com o resultado de cada uma | controlador | *testado* |
| GET | `/leituras/<id>` | uma leitura | consulta | *testado* |
| GET | `/leituras` | lista de leituras, com filtros | consulta | *testado* |
| POST | `/alertas` | **ingestão**: cria ou atualiza um alerta do hub (idempotente) | controlador | *testado* |
| GET | `/alertas/<id>` | um alerta | consulta | *testado* |
| GET | `/alertas` | lista de alertas, com filtros | consulta | *testado* |
| POST | `/alertas/<id>/reconhecimento` | um cuidador viu o alerta e está a caminho | administração | *testado* |
| POST | `/alertas/<id>/resolucao` | um cuidador atende: encerra o alerta ou, se o hub já encerrou, registra o atendimento | administração | *testado* |
| GET | `/alertas/<id>/eventos` | auditoria: cada mudança do alerta, de quem e quando | consulta | *testado* |
| GET | `/alertas/<id>/ocupantes` | quem estava no quarto no dia do alerta (no fuso da ILPI) | consulta | *testado* |
| DELETE | `/alertas/<id>` | apaga um alerta | administração | *testado* |
| GET, POST | `/ilpis`, `/quartos`, `/sensores`, `/idosos`, `/cuidadores`, `/pulseiras` | lista (com filtros) e cria | consulta / administração | *testado* |
| GET, PUT, DELETE | `/<recurso>/<id>` dos mesmos seis | lê, substitui, apaga | consulta / administração | *testado* |
| GET | `/ilpis/<id>/idosos` | idosos da ILPI, com quarto e pulseira | consulta | *testado* |
| GET | `/quartos/<id>/leituras` | últimas leituras dos sensores do quarto | consulta | *testado* |
| POST | `/idosos/<id>/transferencia` | troca o idoso de quarto e atualiza o histórico | administração | *testado* |
| GET | `/idosos/<id>/historico` | estadias do idoso | consulta | *testado* |
| GET | `/relatorios/alertas-ativos` | alertas em aberto, com ILPI, quarto e idoso | consulta | *testado* |
| GET | `/relatorios/atendimentos` | por cuidador: alertas resolvidos e tempo médio | consulta | *testado* |
| GET | `/relatorios/temperatura` | por quarto: média, mínima, máxima e última temperatura | consulta | *testado* |
| POST | `/estados/hub` | **ingestão**: o hub do quarto está online ou offline | controlador | *testado* |
| POST | `/estados/pulseira` | **ingestão**: estado da pulseira (bateria, sinal, atividade) | controlador | *testado* |
| GET | `/estados` | o último estado de cada hub e de cada pulseira | consulta | *testado* |
| GET, POST | `/chaves` | chaves por dispositivo: lista e cria | administração | *testado* |
| GET, DELETE | `/chaves/<id>` | uma chave; revoga | administração | *testado* |

*testado* = testes automáticos (`api/tests/`) e ponta a ponta no Compose (leituras na Fase 2, alertas na Fase 3, o
resto na Fase 4, 2026-12-04). Desde 2026-12-07, também pela coleção do Postman (`postman/`, `testar_postman.py`),
contra a API no ar. As rotas acrescentadas em 2026-12-08 (lote, reconhecimento, eventos, estados, chaves):
`api/tests/test_melhorias.py`, Compose (também com TLS) e coleção do Postman.

## Saúde

### `GET /saude`

Sem chave. Faz `SELECT 1` no banco.
- 200 `{"situacao": "ok"}`
- 503 `{"erro": "banco indisponível"}`

## Ingestão (controlador)

O controlador identifica o sensor pela **chave natural** `site` + `quarto` + `tipo` + `lugar` (decisão D4): não
precisa conhecer ids do servidor. Para o controlador, 200 e 201 são sucesso; 400, 404 e 409 são rejeição definitiva
(não reenvia); 401 e 403 são erro de configuração (mantém pendente); 5xx e falha de rede, tentar de novo
([`arquitetura.md`](arquitetura.md#fluxo-do-controlador-armazenamento-local-e-transmissão)).

### `POST /leituras`

| Campo | Tipo | Obrigatório | Regra |
|---|---|---|---|
| `id_origem` | texto (UUID) | sim | gerado no controlador; identifica a leitura para deduplicar reenvios |
| `site` | texto | sim | `ilpi.site` |
| `quarto` | texto | sim | `quarto.codigo` dentro da ILPI |
| `tipo` | texto | sim | `porta`, `presenca` ou `temperatura` |
| `lugar` | texto | sim | `sensor.lugar` (`quarto`, `banheiro`, …) |
| `ocorrido_em` | instante | sim | quando o sensor leu |
| `estado` | texto | porta e presença | porta: `aberta`/`fechada`; presença: `detectada`/`livre`; ausente na temperatura |
| `valor` | número | temperatura | °C, de −40 a 125 (faixa do LM35); ausente em porta e presença |

Respostas:
- **201** + `Location: /leituras/<id_leitura>`: leitura gravada.
- **200**: esse `id_origem` já foi recebido (reenvio); devolve a leitura gravada e não grava de novo. O conteúdo do
  reenvio não é comparado.
- **400**: campo ausente ou inválido; `estado`/`valor` incompatível com o `tipo`; sensor
  (`site`/`quarto`/`tipo`/`lugar`) não cadastrado.

Corpo da resposta (o mesmo de `GET /leituras/<id>`):
```json
{"id_leitura": 1, "id_origem": "0b0f6c3e-6f1d-4c55-9a7e-2f1c9e8d7a10", "id_sensor": 4,
 "site": "butanta", "quarto": "quarto101", "tipo": "temperatura", "lugar": "quarto",
 "ocorrido_em": "2026-12-03T20:15:00Z", "recebido_em": "2026-12-03T20:15:01Z", "estado": null, "valor": 23.5}
```

```
http POST :5000/leituras X-API-Key:$API_KEY id_origem=0b0f6c3e-6f1d-4c55-9a7e-2f1c9e8d7a10 \
     site=butanta quarto=quarto101 tipo=temperatura lugar=quarto ocorrido_em=2026-12-03T20:15:00Z valor:=23.5
http POST :5000/leituras X-API-Key:$API_KEY id_origem=5c1d… site=butanta quarto=quarto101 \
     tipo=porta lugar=banheiro ocorrido_em=2026-12-03T20:16:10Z estado=aberta
```

### `POST /leituras/lote`

Várias leituras numa requisição: é como o controlador envia (`ENVIO_EM_LOTE=1`, o padrão). Corpo
`{"leituras": [...]}`, de 1 a 200 leituras, cada uma com os campos de `POST /leituras`.
- **200** `{"resultados": [...]}`, um por leitura, na ordem do corpo: `{"id_origem", "status", "id_leitura"}` ou
  `{"id_origem", "status", "erro"}`. O `status` é o que a leitura teria sozinha: 201 (gravada), 200 (reenvio, também
  quando o mesmo `id_origem` aparece duas vezes no lote), 400 (inválida), 403 (outro quarto, com chave de
  dispositivo). Cada leitura é gravada num savepoint próprio: uma recusada não desfaz as outras.
- **400**: o corpo não tem uma lista `leituras` com 1 a 200 itens.

```
http POST :5000/leituras/lote X-API-Key:$API_KEY leituras:='[{"id_origem": "…", "site": "butanta",
     "quarto": "quarto101", "tipo": "temperatura", "lugar": "quarto", "ocorrido_em": "2026-12-03T20:15:00Z",
     "valor": 23.5}]'
```

### `POST /alertas`

Cria ou atualiza o alerta identificado por (`site`, `quarto`, `id_origem`). É assim que o hub informa um alerta novo
e, depois, o encerramento dele. O hub só conhece `ativo`, `resolvido` (a condição acabou) e `cancelado`; o estado
`reconhecido` é marcado pela API, quando um cuidador vê o alerta.

| Campo | Tipo | Obrigatório | Regra |
|---|---|---|---|
| `id_origem` | texto | sim | id do alerta no hub (ex.: `a1b2c3-17`, `temperatura-1764792900`) |
| `site`, `quarto` | texto | sim | como em `/leituras` |
| `tipo` | texto | sim | `queda`, `ajuda`, `saida_noturna`, `banheiro_prolongado`, `inatividade`, `temperatura`, `pulseira_offline`, `bateria_baixa` |
| `estado` | texto | não (padrão `ativo`) | `ativo`, `resolvido` ou `cancelado` (cancelado = o residente apertou "estou bem"); `reconhecido` dá 400 |
| `inicio` | instante | sim | |
| `fim` | instante | se `estado` ≠ `ativo` | ≥ `inicio`; ausente se `ativo` |
| `id_pulseira` | texto | não | pulseira que disparou; tem de estar cadastrada |
| `detalhe` | objeto JSON | não | dados do tipo, no formato do protocolo do projeto (ex.: queda `{"a2": 7.88, "prob": 0.97}`, temperatura `{"valor": 25.6, "limite": 25.5}`); guardado em `JSONB`. Um texto ainda é aceito |

Processamento:
- **Idoso do alerta:** o dono da pulseira, se veio `id_pulseira` e ela tem dono; senão, o único ocupante do quarto,
  se houver exatamente um; senão, nenhum (num quarto duplo não dá para saber).
- **Alerta novo:** **201** + `Location: /alertas/<id_alerta>`.
- **Alerta que já existe:**
  - mesmo `estado`, ou `ativo` para um alerta `reconhecido`: **200**, nada muda (reenvio; vale o `fim` já gravado);
  - em aberto (`ativo` ou `reconhecido`) → `resolvido`/`cancelado`: **200**, grava `estado`, `fim` e
    `atualizado_em`; o cuidador que reconheceu continua em `id_cuidador`;
  - encerrado → outro estado: **409** `{"erro": "alerta já encerrado"}`;
  - `tipo` ou `inicio` diferentes do gravado: **409**.
- **Auditoria:** cada mudança vira um evento (`GET /alertas/<id>/eventos`): `aberto` no início e `resolvido` ou
  `cancelado` no encerramento, com origem `hub`.
- **400:** campo ausente ou inválido, quarto ou pulseira não cadastrados, `fim` incoerente com o `estado`.

Corpo da resposta: o alerta, como em `GET /alertas/<id>`:
```json
{"id_alerta": 7, "id_origem": "a1b2c3-17", "site": "butanta", "quarto": "quarto101", "id_quarto": 1,
 "tipo": "queda", "estado": "ativo", "inicio": "2026-12-03T03:12:40Z", "fim": null,
 "detalhe": {"a2": 7.88, "prob": 0.97}, "id_idoso": 3, "id_pulseira": "a1b2c3", "id_cuidador": null,
 "reconhecido_em": null, "atendido_em": null,
 "recebido_em": "2026-12-03T03:12:41Z", "atualizado_em": "2026-12-03T03:12:41Z"}
```

```
http POST :5000/alertas X-API-Key:$API_KEY id_origem=a1b2c3-17 site=butanta quarto=quarto101 \
     tipo=queda inicio=2026-12-03T03:12:40Z id_pulseira=a1b2c3 detalhe:='{"a2": 7.88, "prob": 0.97}'
http POST :5000/alertas X-API-Key:$API_KEY id_origem=a1b2c3-17 site=butanta quarto=quarto101 \
     tipo=queda inicio=2026-12-03T03:12:40Z estado=cancelado fim=2026-12-03T03:12:52Z
```

## Consulta de leituras e alertas

### `GET /leituras`

Mais novas primeiro. Filtros: `id_quarto`, `id_sensor`, `tipo`, `desde` (instante), `limite` (padrão 100, máximo
1000). `GET /leituras/<id>`: 200 ou 404.

```
http :5000/leituras X-API-Key:$API_KEY id_quarto==1 tipo==temperatura limite==10
```

### `GET /alertas`

Mais novos primeiro. Filtros: `estado` (também `reconhecido`), `id_quarto`, `tipo`, `id_origem` (o id do alerta
no hub: liga o alerta do banco ao do hub e ao da notificação; é único só dentro do quarto), `limite` (padrão 100,
máximo 1000).
`GET /alertas/<id>`: 200 ou 404.
`DELETE /alertas/<id>`: 204 ou 404 (os eventos vão junto).

### `POST /alertas/<id>/reconhecimento`

Um cuidador da mesma ILPI viu o alerta e está a caminho. Corpo: `id_cuidador` (inteiro, obrigatório).
- **200**: alerta com `estado = reconhecido`, `id_cuidador` e `reconhecido_em`; evento `reconhecido`.
- **400**: cuidador não cadastrado. **404**: alerta não existe.
- **409**: o alerta não está `ativo` (já reconhecido ou encerrado), ou o cuidador é de outra ILPI.

### `POST /alertas/<id>/resolucao`

Um cuidador atende o alerta. Corpo: `id_cuidador` (inteiro, obrigatório), `fim` (instante, opcional; padrão: agora),
o instante do atendimento.
- **Em aberto** (`ativo` ou `reconhecido`): o cuidador o encerra. **200**, com `estado = resolvido`, `fim` e
  `atendido_em` (o mesmo instante) e `id_cuidador`; evento `resolvido` (origem `cuidador`).
- **Já encerrado pelo hub** (`resolvido` ou `cancelado`) e sem atendimento: o atendimento é registrado. **200**, com
  `atendido_em` e `id_cuidador`; o `estado` e o `fim` continuam os do hub; evento `atendido`. Assim o atendimento
  conta no relatório mesmo quando a condição acabou antes de o cuidador chegar.
- **400**: cuidador não cadastrado; `fim` antes do início. **404**: alerta não existe.
- **409**: o alerta já foi atendido, ou o cuidador é de outra ILPI.

Se o hub informar depois o mesmo encerramento (`POST /alertas` com `estado = resolvido`), nada muda (200); se
informar outro (`cancelado`), recebe 409 e o controlador marca o envio como rejeitado.

### `GET /alertas/<id>/eventos`

A auditoria do alerta: cada mudança, da mais antiga para a mais nova (pelo instante em que aconteceu):
`id_evento`, `evento` (`aberto`, `reconhecido`, `atendido`, `resolvido`, `cancelado`), `origem` (`hub` ou
`cuidador`), `id_cuidador`, `cuidador` (nome), `ocorrido_em`, `registrado_em` (quando a API soube). 200 ou 404.

### `GET /alertas/<id>/ocupantes`

Idosos que estavam no quarto no dia do início do alerta, no fuso da ILPI (`FUSO_HORARIO`), pelo
`historico_quarto`: `id_idoso`, `nome`, `data_entrada`, `data_saida`. 200 (lista) ou 404.

## Cadastro (CRUD)

Seis recursos com o mesmo formato (porte da tarefa python sql):
- `GET /<recurso>`: lista, com filtros;
- `GET /<recurso>/<id>`: um registro (404 se não existe);
- `POST /<recurso>`: cria (201);
- `PUT /<recurso>/<id>`: substitui todos os campos (os mesmos obrigatórios do POST; 200);
- `DELETE /<recurso>/<id>`: apaga (204; **409** se o registro estiver em uso, por exemplo um quarto ocupado).

A resposta tem as colunas da tabela (`sql/api_postgres.sql`), por exemplo
`{"id_quarto": 1, "id_ilpi": 1, "codigo": "quarto101", "capacidade": 2}`.

| Rota | Campos do corpo | Filtros da lista |
|---|---|---|
| `/ilpis` | `nome`, `site`, `endereco` | — |
| `/quartos` | `id_ilpi`, `codigo`, `capacidade` (padrão 1) | `id_ilpi` |
| `/sensores` | `id_quarto`, `tipo`, `lugar`, `modelo` | `id_quarto` |
| `/idosos` | `nome`, `data_nascimento`, `id_quarto` (opcional) | `nome` (parte do nome) |
| `/cuidadores` | `id_ilpi`, `nome`, `telegram_id` (opcional) | `id_ilpi` |
| `/pulseiras` | `id_pulseira` (só no POST: é o MAC; a URL usa o MAC, `/pulseiras/a1b2c3`), `id_idoso` (opcional; `null` no PUT devolve a pulseira à reserva) | `reserva=true` (sem dono) |

Regras:
- Valor duplicado em coluna única (`site`, (`id_ilpi`, `codigo`), `telegram_id`, uma pulseira por idoso…): **409**.
- Id do corpo que aponta para um registro inexistente (`id_ilpi`, `id_quarto`, `id_idoso`): **400**.
- `site`, `codigo` e `lugar` só com letras minúsculas sem acento, dígitos e `_`: **400** fora disso.
- `PUT /quartos/<id>` com `capacidade` menor que o número de ocupantes: **409**.
- `POST /idosos` com `id_quarto`: confere a vaga (capacidade; **409** se cheio) e abre a estadia no histórico com a
  data de hoje.
- `PUT /idosos/<id>` **não troca de quarto** (**409**): use a transferência, que mantém o histórico.

```
http :5000/quartos X-API-Key:$API_KEY id_ilpi==1
http POST :5000/ilpis X-API-Key:$API_KEY nome="ILPI Teste" site=teste endereco="Rua A, 1"
http DELETE :5000/ilpis/3 X-API-Key:$API_KEY
```

### Rotas extras

| Rota | Corpo / parâmetros | Resposta |
|---|---|---|
| `POST /idosos/<id>/transferencia` | `id_quarto` (obrigatório), `data` (padrão: hoje, no fuso da ILPI) | 200 com o idoso; 409 se o quarto estiver cheio ou for o mesmo; 400 se a `data` for anterior à entrada no quarto atual. Numa transação: fecha a estadia atual, abre a nova e atualiza `idoso.id_quarto` |
| `GET /idosos/<id>/historico` | — | estadias (`id_registro`, `id_quarto`, `quarto`, `data_entrada`, `data_saida`), da mais nova para a mais antiga |
| `GET /ilpis/<id>/idosos` | — | idosos com quarto e pulseira (`id_idoso`, `nome`, `data_nascimento`, `id_quarto`, `quarto`, `id_pulseira`) |
| `GET /quartos/<id>/leituras` | `limite` (padrão 50) | últimas leituras dos sensores do quarto |

## Relatórios

| Rota | Conteúdo |
|---|---|
| `GET /relatorios/alertas-ativos` | alertas em aberto (`ativo` e `reconhecido`): `id_alerta`, `tipo`, `estado`, `inicio`, `ilpi`, `quarto`, `idoso`, `id_pulseira`, `detalhe`, `cuidador` (quem reconheceu), `reconhecido_em`, `minutos_aberto` |
| `GET /relatorios/atendimentos` | por cuidador: `id_cuidador`, `cuidador`, `ilpi`, `alertas` (atendidos, também os que o hub encerrou antes), `minutos_em_media` (do início ao atendimento) |
| `GET /relatorios/temperatura` | por quarto: `site`, `quarto`, `leituras`, `media`, `minima`, `maxima`, `ultima` (°C) e `ultima_em` |

```
http :5000/relatorios/temperatura X-API-Key:$API_KEY
http POST :5000/alertas/7/resolucao X-API-Key:$API_KEY id_cuidador:=1
```

## Estado dos dispositivos

O controlador informa o estado do hub e da pulseira, como o hub do projeto publica nos tópicos `status` e
`pulseira/<id>`. A API guarda só o último estado de cada dispositivo (o histórico fica no InfluxDB do projeto): um
estado com `ocorrido_em` mais antigo que o gravado, que chegou fora de ordem, é ignorado, e a resposta traz o que
está gravado. Respostas: **200** com o estado guardado; **400** campo inválido, quarto ou pulseira não cadastrados;
**403** com a chave de dispositivo de outro quarto.

| Rota | Campos do corpo |
|---|---|
| `POST /estados/hub` | `site`, `quarto`, `estado` (`online` ou `offline`), `ocorrido_em`, `fw` (opcional, versão do firmware) |
| `POST /estados/pulseira` | `id_pulseira`, `estado`, `ocorrido_em` e, no resumo de online: `bateria_mv` (0 a 5000), `rssi` (−127 a 0 dBm), `atividade` (≥ 0). Offline não traz os números: ficam os últimos conhecidos |
| `GET /estados` | `{"hubs": [{site, quarto, id_quarto, estado, fw, ocorrido_em, recebido_em}], "pulseiras": [{id_pulseira, id_idoso, idoso, quarto, estado, bateria_mv, rssi, atividade, ocorrido_em, recebido_em}]}` |

```
http POST :5000/estados/pulseira X-API-Key:$API_KEY id_pulseira=a1b2c3 estado=online bateria_mv:=3900 \
     rssi:=-61 atividade:=0.12 ocorrido_em=2026-12-08T15:00:00Z
```

## Chaves por dispositivo

Só a chave de administração. A chave é gerada pela API e aparece **uma vez**, na resposta da criação (com
`Cache-Control: no-store`); o banco guarda o SHA-256 dela e o `prefixo` (os 12 primeiros caracteres), para
reconhecê-la na lista.

| Rota | Corpo / resposta |
|---|---|
| `POST /chaves` | `nome`, `papel` (`controlador` ou `consulta`) e, só no de controlador e obrigatório nele, `id_quarto`. **201** com `id_chave`, `nome`, `papel`, `id_quarto`, `quarto`, `prefixo`, `criada_em`, `revogada_em` e a `chave`. **400**: papel fora da lista, quarto ausente ou inexistente, consulta com quarto |
| `GET /chaves` | as chaves, sem a chave e sem o SHA-256 |
| `GET /chaves/<id>` | uma chave (200 ou 404) |
| `DELETE /chaves/<id>` | revoga: preenche `revogada_em` (a linha fica, para a auditoria); a chave passa a dar 401. **204** ou 404 |

```
http POST :5000/chaves X-API-Key:$API_KEY nome="hub do quarto101" papel=controlador id_quarto:=1
http DELETE :5000/chaves/1 X-API-Key:$API_KEY
```
