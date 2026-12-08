-- Estrutura do banco da API (PostgreSQL 17).
--
-- Executado pelo contêiner db no primeiro start (montado em /docker-entrypoint-initdb.d) e pelos testes de
-- integração. Pode rodar de novo sem erro (IF NOT EXISTS), mas não altera tabelas que já existem.
--
-- Porte do esquema da tarefa python sql (SQLite) para o PostgreSQL. MER e descrição em docs/banco.md; o porquê de
-- cada escolha em docs/decisoes.md. Convenções:
--   - ids gerados pelo banco: GENERATED ALWAYS AS IDENTITY, devolvidos com INSERT ... RETURNING;
--   - ids que vêm de fora (MAC da pulseira, site da ILPI, código do quarto, id do alerta no hub): TEXT;
--   - datas: DATE; instantes: TIMESTAMPTZ (a API grava e devolve em UTC);
--   - objetos que vêm do hub (o detalhe do alerta): JSONB;
--   - domínios pequenos (tipo, estado): CHECK com a lista de valores, os mesmos do protocolo do projeto integrativo.
--
-- Num banco criado com uma versão anterior deste arquivo, as tabelas novas entram, mas as que já existem não mudam:
-- para o esquema inteiro, recrie o volume (python subir.py --do-zero). A API confere na partida e avisa.

BEGIN;

CREATE TABLE IF NOT EXISTS ilpi (
    id_ilpi  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome     TEXT NOT NULL,
    site     TEXT NOT NULL UNIQUE CHECK (site ~ '^[a-z0-9_]+$'),     -- identificador curto, ex.: 'butanta'
    endereco TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cuidador (
    id_cuidador INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ilpi     INTEGER NOT NULL REFERENCES ilpi (id_ilpi),
    nome        TEXT NOT NULL,
    telegram_id TEXT UNIQUE                                        -- identificador, não número: fica TEXT
);

CREATE TABLE IF NOT EXISTS quarto (
    id_quarto  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ilpi    INTEGER NOT NULL REFERENCES ilpi (id_ilpi),
    codigo     TEXT NOT NULL CHECK (codigo ~ '^[a-z0-9_]+$'),     -- ex.: 'quarto101'
    capacidade INTEGER NOT NULL DEFAULT 1 CHECK (capacidade > 0),
    UNIQUE (id_ilpi, codigo)                                       -- duas ILPIs podem ter um 'quarto101'
);

CREATE TABLE IF NOT EXISTS idoso (
    id_idoso        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome            TEXT NOT NULL,
    data_nascimento DATE NOT NULL,
    id_quarto       INTEGER REFERENCES quarto (id_quarto)          -- quarto atual (NULL: sem quarto)
);

CREATE TABLE IF NOT EXISTS pulseira (
    id_pulseira TEXT PRIMARY KEY CHECK (id_pulseira ~ '^[0-9a-f]{6}$'),          -- 3 últimos bytes do MAC
    id_idoso    INTEGER UNIQUE REFERENCES idoso (id_idoso) ON DELETE SET NULL   -- NULL: pulseira reserva
);

CREATE TABLE IF NOT EXISTS sensor (
    id_sensor INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_quarto INTEGER NOT NULL REFERENCES quarto (id_quarto),
    tipo      TEXT NOT NULL CHECK (tipo IN ('porta', 'presenca', 'temperatura')),
    lugar     TEXT NOT NULL CHECK (lugar ~ '^[a-z0-9_]+$'),       -- ex.: porta do 'quarto' ou do 'banheiro'
    modelo    TEXT NOT NULL,                                       -- MC-38, HC-SR501, LM35DZ
    UNIQUE (id_quarto, tipo, lugar)                                -- chave natural usada pelo controlador
);

CREATE TABLE IF NOT EXISTS leitura (
    id_leitura  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_origem   UUID NOT NULL UNIQUE DEFAULT gen_random_uuid(),   -- gerado no controlador: deduplica reenvios
    id_sensor   INTEGER NOT NULL REFERENCES sensor (id_sensor) ON DELETE CASCADE,
    ocorrido_em TIMESTAMPTZ NOT NULL,                              -- quando o sensor leu
    recebido_em TIMESTAMPTZ NOT NULL DEFAULT now(),                -- quando a API gravou
    estado      TEXT CHECK (estado IN ('aberta', 'fechada', 'detectada', 'livre')),   -- porta e presença
    valor       DOUBLE PRECISION,                                  -- temperatura em °C
    CHECK ((estado IS NULL) <> (valor IS NULL))                    -- exatamente um dos dois
);

CREATE TABLE IF NOT EXISTS historico_quarto (
    id_registro  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_idoso     INTEGER NOT NULL REFERENCES idoso (id_idoso) ON DELETE CASCADE,
    id_quarto    INTEGER NOT NULL REFERENCES quarto (id_quarto),
    data_entrada DATE NOT NULL,
    data_saida   DATE,                                             -- NULL: ainda está no quarto
    CHECK (data_saida IS NULL OR data_saida >= data_entrada)
);

CREATE TABLE IF NOT EXISTS alerta (
    id_alerta     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_origem     TEXT NOT NULL,              -- id do alerta no hub, ex.: 'a1b2c3-17' ou 'temperatura-1764792900'
    id_quarto     INTEGER NOT NULL REFERENCES quarto (id_quarto),
    tipo          TEXT NOT NULL CHECK (tipo IN ('queda', 'ajuda', 'saida_noturna', 'banheiro_prolongado',
                      'inatividade', 'temperatura', 'pulseira_offline', 'bateria_baixa')),
    -- ativo e reconhecido estão em aberto; reconhecido = um cuidador viu e está a caminho (só a API marca: o hub
    -- não conhece esse estado); resolvido = a condição acabou (pelo hub) ou um cuidador encerrou; cancelado = o
    -- residente cancelou na pulseira
    estado        TEXT NOT NULL DEFAULT 'ativo'
                      CHECK (estado IN ('ativo', 'reconhecido', 'resolvido', 'cancelado')),
    inicio        TIMESTAMPTZ NOT NULL,
    fim           TIMESTAMPTZ,                                     -- NULL: alerta em aberto
    detalhe       JSONB,                                           -- objeto do hub, ex.: {"a2": 7.88, "prob": 0.97}
    id_idoso      INTEGER REFERENCES idoso (id_idoso) ON DELETE SET NULL,
    id_pulseira   TEXT REFERENCES pulseira (id_pulseira) ON DELETE SET NULL,
    id_cuidador   INTEGER REFERENCES cuidador (id_cuidador) ON DELETE SET NULL,   -- quem reconheceu ou atendeu
    reconhecido_em TIMESTAMPTZ,                                    -- quando um cuidador reconheceu
    atendido_em   TIMESTAMPTZ,                                     -- quando um cuidador atendeu (NULL: ninguém)
    recebido_em   TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id_quarto, id_origem),            -- 'temperatura-<ts>' pode se repetir em outro quarto
    CHECK ((estado IN ('ativo', 'reconhecido')) = (fim IS NULL)),
    CHECK (fim IS NULL OR fim >= inicio)
);

-- auditoria: cada mudança de um alerta, de quem veio e quando (o alerta guarda só o estado atual)
CREATE TABLE IF NOT EXISTS alerta_evento (
    id_evento     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_alerta     INTEGER NOT NULL REFERENCES alerta (id_alerta) ON DELETE CASCADE,
    evento        TEXT NOT NULL CHECK (evento IN ('aberto', 'reconhecido', 'atendido', 'resolvido', 'cancelado')),
    origem        TEXT NOT NULL CHECK (origem IN ('hub', 'cuidador')),
    id_cuidador   INTEGER REFERENCES cuidador (id_cuidador) ON DELETE SET NULL,
    ocorrido_em   TIMESTAMPTZ NOT NULL,                            -- quando aconteceu (no hub ou na API)
    registrado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (origem = 'hub' OR evento IN ('reconhecido', 'atendido', 'resolvido')),
    CHECK (origem = 'cuidador' OR evento IN ('aberto', 'resolvido', 'cancelado'))
);

-- último estado de cada hub e de cada pulseira (o histórico desses estados fica no InfluxDB do projeto)
CREATE TABLE IF NOT EXISTS estado_hub (
    id_quarto   INTEGER PRIMARY KEY REFERENCES quarto (id_quarto) ON DELETE CASCADE,
    estado      TEXT NOT NULL CHECK (estado IN ('online', 'offline')),
    fw          TEXT,                                              -- versão do firmware, ex.: '0.1.0'
    ocorrido_em TIMESTAMPTZ NOT NULL,                              -- quando o hub informou
    recebido_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS estado_pulseira (
    id_pulseira TEXT PRIMARY KEY REFERENCES pulseira (id_pulseira) ON DELETE CASCADE,
    estado      TEXT NOT NULL CHECK (estado IN ('online', 'offline')),
    bateria_mv  INTEGER CHECK (bateria_mv BETWEEN 0 AND 5000),     -- tensão da bateria, em mV
    rssi        INTEGER CHECK (rssi BETWEEN -127 AND 0),          -- sinal recebido pelo hub, em dBm
    atividade   DOUBLE PRECISION CHECK (atividade >= 0),           -- movimento médio (g) no último resumo
    ocorrido_em TIMESTAMPTZ NOT NULL,
    recebido_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- chaves de API por dispositivo (além das três do .env): só o SHA-256 fica no banco; revogar = preencher
-- revogada_em. A chave de um controlador só envia dados do próprio quarto.
CREATE TABLE IF NOT EXISTS chave_api (
    id_chave    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome        TEXT NOT NULL,                                     -- ex.: 'hub do quarto101'
    papel       TEXT NOT NULL CHECK (papel IN ('controlador', 'consulta')),
    id_quarto   INTEGER REFERENCES quarto (id_quarto) ON DELETE CASCADE,
    hash        TEXT NOT NULL UNIQUE CHECK (hash ~ '^[0-9a-f]{64}$'),
    prefixo     TEXT NOT NULL,                                     -- começo da chave, para reconhecê-la na lista
    criada_em   TIMESTAMPTZ NOT NULL DEFAULT now(),
    revogada_em TIMESTAMPTZ,                                       -- NULL: válida
    CHECK ((papel = 'controlador') = (id_quarto IS NOT NULL))
);

-- índices
CREATE INDEX IF NOT EXISTS idx_leitura_sensor_tempo ON leitura (id_sensor, ocorrido_em);
CREATE INDEX IF NOT EXISTS idx_leitura_ocorrido ON leitura (ocorrido_em);   -- retenção: apaga pelas mais antigas
CREATE INDEX IF NOT EXISTS idx_alerta_quarto_inicio ON alerta (id_quarto, inicio);
CREATE INDEX IF NOT EXISTS idx_alerta_evento_alerta ON alerta_evento (id_alerta, id_evento);
CREATE UNIQUE INDEX IF NOT EXISTS idx_historico_quarto_atual
    ON historico_quarto (id_idoso) WHERE data_saida IS NULL;      -- no máximo uma estadia aberta por idoso

COMMIT;
