-- Estrutura do banco local do controlador simulado (SQLite).
--
-- O controlador faz o papel do hub de um quarto: guarda aqui o que os sensores leram e os alertas, e um laço envia
-- à API, com o HTTPie, o que estiver pendente (padrão outbox; fluxo em docs/arquitetura.md). Executado pelo
-- controlador ao abrir o banco e pelos testes; pode rodar de novo sem erro. As chaves estrangeiras só valem com
-- PRAGMA foreign_keys = ON, que o controlador liga em cada conexão.
--
-- Instantes em TEXT ISO 8601 UTC, 'AAAA-MM-DDTHH:MM:SSZ', o mesmo texto do JSON da API: o CHECK
-- "col IS strftime(...)" recusa outro formato e datas que não existem. Tabelas STRICT: o SQLite recusa valor do
-- tipo errado, como o PostgreSQL. MER em docs/banco.md.
--
-- Num banco criado com uma versão anterior deste arquivo, as tabelas novas entram, mas as que já existem não mudam:
-- recrie o volume do controlador (python subir.py --do-zero). O controlador confere na partida e avisa.

CREATE TABLE IF NOT EXISTS hub (
    id_hub INTEGER PRIMARY KEY CHECK (id_hub = 1),      -- uma linha só: o quarto deste controlador
    site   TEXT NOT NULL,                              -- a ILPI, ex.: 'butanta'
    quarto TEXT NOT NULL,                              -- o código do quarto, ex.: 'quarto101'
    -- quantos alertas o hub já numerou ('<pulseira>-<seq>'): guardado aqui porque o expurgo apaga alertas antigos,
    -- e contar as linhas repetiria números já enviados
    seq_alertas INTEGER NOT NULL DEFAULT 0 CHECK (seq_alertas >= 0)
) STRICT;

CREATE TABLE IF NOT EXISTS sensor (
    id_sensor INTEGER PRIMARY KEY,
    tipo      TEXT NOT NULL CHECK (tipo IN ('porta', 'presenca', 'temperatura')),
    lugar     TEXT NOT NULL,                           -- ex.: 'quarto', 'banheiro'
    modelo    TEXT NOT NULL,                           -- MC-38, HC-SR501, LM35DZ
    UNIQUE (tipo, lugar)
) STRICT;

CREATE TABLE IF NOT EXISTS leitura (
    id_leitura  INTEGER PRIMARY KEY,
    id_origem   TEXT NOT NULL UNIQUE CHECK (length(id_origem) = 36),   -- UUID gerado aqui; a API deduplica por ele
    id_sensor   INTEGER NOT NULL REFERENCES sensor (id_sensor),
    ocorrido_em TEXT NOT NULL CHECK (ocorrido_em IS strftime('%Y-%m-%dT%H:%M:%SZ', ocorrido_em)),
    estado      TEXT CHECK (estado IN ('aberta', 'fechada', 'detectada', 'livre')),   -- porta e presença
    valor       REAL,                                                 -- temperatura em °C
    -- envio (outbox)
    situacao    TEXT NOT NULL DEFAULT 'pendente' CHECK (situacao IN ('pendente', 'enviada', 'rejeitada')),
    tentativas  INTEGER NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
    proxima_tentativa_em TEXT CHECK (proxima_tentativa_em IS strftime('%Y-%m-%dT%H:%M:%SZ', proxima_tentativa_em)),
    enviada_em  TEXT CHECK (enviada_em IS strftime('%Y-%m-%dT%H:%M:%SZ', enviada_em)),
    status_http INTEGER,                                              -- último código HTTP recebido
    ultimo_erro TEXT,                                                 -- última resposta de erro ou falha de rede
    CHECK ((estado IS NULL) <> (valor IS NULL)),                      -- exatamente um dos dois
    CHECK ((situacao = 'enviada') = (enviada_em IS NOT NULL))
) STRICT;

CREATE TABLE IF NOT EXISTS alerta (
    id_alerta   INTEGER PRIMARY KEY,
    id_origem   TEXT NOT NULL UNIQUE,                  -- id do alerta no hub, ex.: 'a1b2c3-17' ou 'temperatura-1764792900'
    tipo        TEXT NOT NULL CHECK (tipo IN ('queda', 'ajuda', 'saida_noturna', 'banheiro_prolongado',
                    'inatividade', 'temperatura', 'pulseira_offline', 'bateria_baixa')),
    estado      TEXT NOT NULL DEFAULT 'ativo' CHECK (estado IN ('ativo', 'resolvido', 'cancelado')),
    inicio      TEXT NOT NULL CHECK (inicio IS strftime('%Y-%m-%dT%H:%M:%SZ', inicio)),
    fim         TEXT CHECK (fim IS strftime('%Y-%m-%dT%H:%M:%SZ', fim)),
    id_pulseira TEXT CHECK (length(id_pulseira) = 6 AND id_pulseira NOT GLOB '*[^0-9a-f]*'),
    detalhe     TEXT CHECK (detalhe IS NULL OR json_valid(detalhe)),   -- objeto JSON, ex.: '{"a2": 7.88, "prob": 0.97}'
    -- envio (outbox): cada mudança de estado volta o alerta para 'pendente', e a API atualiza o mesmo alerta
    situacao    TEXT NOT NULL DEFAULT 'pendente' CHECK (situacao IN ('pendente', 'enviada', 'rejeitada')),
    tentativas  INTEGER NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
    proxima_tentativa_em TEXT CHECK (proxima_tentativa_em IS strftime('%Y-%m-%dT%H:%M:%SZ', proxima_tentativa_em)),
    enviada_em  TEXT CHECK (enviada_em IS strftime('%Y-%m-%dT%H:%M:%SZ', enviada_em)),
    status_http INTEGER,
    ultimo_erro TEXT,
    CHECK ((estado = 'ativo') = (fim IS NULL)),
    CHECK (fim IS NULL OR fim >= inicio),
    CHECK ((situacao = 'enviada') = (enviada_em IS NOT NULL))
) STRICT;

-- estado do hub e da pulseira (online/offline, bateria, sinal, atividade). Só o mais recente de cada dispositivo
-- importa: ao gravar um novo, os pendentes mais antigos do mesmo dispositivo saem da fila
CREATE TABLE IF NOT EXISTS estado (
    id_estado   INTEGER PRIMARY KEY,
    dispositivo TEXT NOT NULL CHECK (dispositivo IN ('hub', 'pulseira')),
    id_pulseira TEXT CHECK (length(id_pulseira) = 6 AND id_pulseira NOT GLOB '*[^0-9a-f]*'),
    estado      TEXT NOT NULL CHECK (estado IN ('online', 'offline')),
    fw          TEXT,                                  -- hub: versão do firmware
    bateria_mv  INTEGER CHECK (bateria_mv BETWEEN 0 AND 5000),
    rssi        INTEGER CHECK (rssi BETWEEN -127 AND 0),
    atividade   REAL CHECK (atividade >= 0),
    ocorrido_em TEXT NOT NULL CHECK (ocorrido_em IS strftime('%Y-%m-%dT%H:%M:%SZ', ocorrido_em)),
    -- envio (outbox)
    situacao    TEXT NOT NULL DEFAULT 'pendente' CHECK (situacao IN ('pendente', 'enviada', 'rejeitada')),
    tentativas  INTEGER NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
    proxima_tentativa_em TEXT CHECK (proxima_tentativa_em IS strftime('%Y-%m-%dT%H:%M:%SZ', proxima_tentativa_em)),
    enviada_em  TEXT CHECK (enviada_em IS strftime('%Y-%m-%dT%H:%M:%SZ', enviada_em)),
    status_http INTEGER,
    ultimo_erro TEXT,
    CHECK ((dispositivo = 'pulseira') = (id_pulseira IS NOT NULL)),
    CHECK ((situacao = 'enviada') = (enviada_em IS NOT NULL))
) STRICT;

-- o laço de envio busca só os pendentes
CREATE INDEX IF NOT EXISTS idx_leitura_pendente ON leitura (id_leitura) WHERE situacao = 'pendente';
CREATE INDEX IF NOT EXISTS idx_alerta_pendente ON alerta (id_alerta) WHERE situacao = 'pendente';
CREATE INDEX IF NOT EXISTS idx_estado_pendente ON estado (id_estado) WHERE situacao = 'pendente';
