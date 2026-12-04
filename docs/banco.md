# Bancos de dados

Modelo dos dois bancos do sistema. **A fonte única do esquema são os DDLs em `sql/`**; este documento os descreve e
traz o MER. Se divergirem, vale o DDL, e a divergência deve ser apontada e corrigida. O porquê das escolhas está em
[`decisoes.md`](decisoes.md#modelo-de-dados-e-contrato-fase-1-2026-12-03).

| Banco | Onde | Arquivo de criação | Quem acessa |
|---|---|---|---|
| PostgreSQL 17 | contêiner `db`, volume próprio | `sql/api_postgres.sql` | só a API |
| SQLite | arquivo no volume do contêiner `controlador` | `sql/controlador_sqlite.sql` | só o controlador |

Nenhum serviço lê o banco do outro: os dados passam do SQLite para o PostgreSQL só pela API
([`arquitetura.md`](arquitetura.md)).

## PostgreSQL: banco da API

Porte do esquema da tarefa python sql, com o domínio do projeto integrativo (ILPI → quartos → sensores e idosos).

```mermaid
erDiagram
    ilpi ||--o{ quarto : "tem"
    ilpi ||--o{ cuidador : "emprega"
    quarto ||--o{ sensor : "tem"
    sensor ||--o{ leitura : "produz"
    quarto |o--o{ idoso : "abriga hoje"
    idoso |o--o| pulseira : "usa"
    idoso ||--o{ historico_quarto : "passou por"
    quarto ||--o{ historico_quarto : "recebeu"
    quarto ||--o{ alerta : "origem"
    idoso |o--o{ alerta : "envolve"
    pulseira |o--o{ alerta : "disparou"
    cuidador |o--o{ alerta : "atendeu"

    ilpi {
        integer id_ilpi PK
        text nome
        text site UK "ex.: butanta"
        text endereco
    }
    cuidador {
        integer id_cuidador PK
        integer id_ilpi FK
        text nome
        text telegram_id UK "opcional"
    }
    quarto {
        integer id_quarto PK
        integer id_ilpi FK "UK com codigo"
        text codigo "ex.: quarto101"
        integer capacidade "maior que 0"
    }
    idoso {
        integer id_idoso PK
        text nome
        date data_nascimento
        integer id_quarto FK "quarto atual, opcional"
    }
    pulseira {
        text id_pulseira PK "MAC: 6 hexadecimais"
        integer id_idoso FK, UK "NULL = reserva"
    }
    sensor {
        integer id_sensor PK
        integer id_quarto FK "UK com tipo e lugar"
        text tipo "porta, presenca, temperatura"
        text lugar "quarto, banheiro"
        text modelo
    }
    leitura {
        bigint id_leitura PK
        uuid id_origem UK "gerado no controlador"
        integer id_sensor FK
        timestamptz ocorrido_em
        timestamptz recebido_em
        text estado "porta e presença"
        double valor "temperatura em °C"
    }
    historico_quarto {
        integer id_registro PK
        integer id_idoso FK
        integer id_quarto FK
        date data_entrada
        date data_saida "NULL = estadia atual"
    }
    alerta {
        integer id_alerta PK
        text id_origem "UK com id_quarto"
        integer id_quarto FK
        text tipo
        text estado "ativo, resolvido, cancelado"
        timestamptz inicio
        timestamptz fim "NULL = em aberto"
        text detalhe
        integer id_idoso FK
        text id_pulseira FK
        integer id_cuidador FK "quem atendeu"
        timestamptz recebido_em
        timestamptz atualizado_em
    }
```

| Tabela | O que guarda | Chave natural | Ao apagar o referenciado |
|---|---|---|---|
| `ilpi` | instituição | `site` | — |
| `cuidador` | cuidador de uma ILPI | `telegram_id` (opcional) | ILPI com cuidadores não pode ser apagada |
| `quarto` | quarto de uma ILPI | (`id_ilpi`, `codigo`) | ILPI com quartos não pode ser apagada |
| `idoso` | residente e o quarto atual | — | quarto ocupado não pode ser apagado |
| `pulseira` | pulseira (MAC) e o dono atual | `id_pulseira` | idoso apagado: a pulseira vira reserva (`SET NULL`) |
| `sensor` | sensor de um quarto | (`id_quarto`, `tipo`, `lugar`) | quarto com sensores não pode ser apagado |
| `leitura` | leitura de um sensor | `id_origem` | sensor apagado leva as leituras (`CASCADE`) |
| `historico_quarto` | estadias `[data_entrada, data_saida)` | — | idoso apagado leva o histórico (`CASCADE`) |
| `alerta` | alerta do hub e seu atendimento | (`id_quarto`, `id_origem`) | idoso, pulseira ou cuidador apagados: o alerta fica, sem a referência (`SET NULL`) |

**Restrições que o banco garante sozinho:**
- `tipo` e `estado` só com os valores do protocolo do projeto integrativo (`CHECK`).
- Leitura com **exatamente um** de `estado` e `valor`.
- Alerta `ativo` **sem** `fim`; encerrado **com** `fim`; `fim ≥ inicio`.
- No máximo **uma estadia aberta** por idoso (índice único parcial em `historico_quarto` `WHERE data_saida IS NULL`).
- `site`, `codigo` e `lugar` só com minúsculas, dígitos e `_`; `id_pulseira` com 6 hexadecimais minúsculos.

Índices além das chaves: `leitura (id_sensor, ocorrido_em)` (consultas por quarto e período) e
`alerta (id_quarto, inicio)`.

## SQLite: banco local do controlador

O controlador faz o papel do hub de **um** quarto. Ele guarda o que lê e os alertas, e envia o que estiver pendente
(padrão outbox).

```mermaid
erDiagram
    sensor ||--o{ leitura : "produz"

    hub {
        integer id_hub PK "sempre 1"
        text site "ILPI deste controlador"
        text quarto "quarto deste controlador"
    }
    sensor {
        integer id_sensor PK
        text tipo "UK com lugar"
        text lugar
        text modelo
    }
    leitura {
        integer id_leitura PK
        text id_origem UK "UUID"
        integer id_sensor FK
        text ocorrido_em "ISO 8601 UTC"
        text estado
        real valor
        text situacao "pendente, enviada, rejeitada"
        integer tentativas
        text proxima_tentativa_em
        text enviada_em
        integer status_http
        text ultimo_erro
    }
    alerta {
        integer id_alerta PK
        text id_origem UK
        text tipo
        text estado
        text inicio
        text fim
        text id_pulseira
        text detalhe
        text situacao "pendente, enviada, rejeitada"
        integer tentativas
        text proxima_tentativa_em
        text enviada_em
        integer status_http
        text ultimo_erro
    }
```

- `hub` tem uma linha só (`CHECK (id_hub = 1)`): o `site` e o `quarto` vão em toda requisição.
- **Colunas de envio** (as mesmas em `leitura` e `alerta`):
  - `situacao`: `pendente` → `enviada` (2xx) ou `rejeitada` (4xx definitivo);
  - `tentativas` e `proxima_tentativa_em`: quantas vezes já tentou e quando tenta de novo (a espera vale para o envio
    inteiro, não só para a linha);
  - `enviada_em`, `status_http` e `ultimo_erro`: o último resultado.

  `situacao = 'enviada'` exige `enviada_em`.
- Um alerta que muda de estado volta a `pendente`, e o reenvio atualiza o mesmo alerta na API.
- Instantes em texto ISO 8601 UTC (`2026-12-03T20:15:00Z`), conferidos por `CHECK (col IS strftime(...))`. Tabelas
  `STRICT`.

## Do SQLite ao PostgreSQL

| No controlador (SQLite) | Na requisição (`docs/api.md`) | Na API (PostgreSQL) |
|---|---|---|
| `hub.site`, `hub.quarto` | `site`, `quarto` | `ilpi.site` → `quarto.codigo` → `id_quarto` |
| `sensor.tipo`, `sensor.lugar` | `tipo`, `lugar` | (`id_quarto`, `tipo`, `lugar`) → `sensor.id_sensor` |
| `leitura.id_origem`, `ocorrido_em`, `estado`, `valor` | os mesmos nomes | `leitura` (+ `recebido_em` gravado pela API) |
| `alerta.id_origem`, `tipo`, `estado`, `inicio`, `fim`, `id_pulseira`, `detalhe` | os mesmos nomes | `alerta` (+ `id_idoso` deduzido pela API, `id_cuidador` no atendimento) |
| `situacao`, `tentativas`, … | — | não existem no servidor: são estado do envio |
