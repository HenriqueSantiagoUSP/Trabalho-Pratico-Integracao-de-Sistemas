"""
Banco local do controlador (SQLite): o quarto deste hub, os sensores e as leituras a enviar (outbox).

O esquema vem de sql/controlador_sqlite.sql (no contêiner, montado em /app/sql); este módulo só o executa ao abrir
o banco. Instantes em texto ISO 8601 UTC, 'AAAA-MM-DDTHH:MM:SSZ', o mesmo formato do JSON da API.
"""

import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path


def agora() -> str:
    """Instante atual no formato do banco: '2026-12-03T20:15:00Z'."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def abrir(caminho_banco: str | Path, caminho_ddl: str | Path) -> sqlite3.Connection:
    """Abre (ou cria) o banco e garante a estrutura. As chaves estrangeiras são ligadas em cada conexão."""
    con = sqlite3.connect(caminho_banco)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(Path(caminho_ddl).read_text(encoding="utf-8"))
    return con


def configurar(con: sqlite3.Connection, site: str, quarto: str, sensores) -> None:
    """
    Grava o quarto deste hub e garante os sensores (tipo, lugar, modelo). Pode rodar a cada partida.

    Um banco local já gravado para outro quarto é recusado: as leituras pendentes seriam enviadas com o quarto
    errado. Para trocar de quarto, apague o volume do controlador.
    """
    atual = con.execute("SELECT site, quarto FROM hub").fetchone()
    if atual and (atual["site"], atual["quarto"]) != (site, quarto):
        raise ValueError(f"o banco local é do quarto {atual['site']}/{atual['quarto']}, não de {site}/{quarto}")
    with con:
        if not atual:
            con.execute("INSERT INTO hub (id_hub, site, quarto) VALUES (1, ?, ?)", (site, quarto))
        con.executemany(
            "INSERT INTO sensor (tipo, lugar, modelo) VALUES (?, ?, ?) ON CONFLICT (tipo, lugar) DO NOTHING",
            sensores,
        )


def inserir_leitura(con: sqlite3.Connection, tipo: str, lugar: str, ocorrido_em: str,
                    estado: str | None = None, valor: float | None = None) -> str:
    """Grava uma leitura pendente do sensor (tipo, lugar) e devolve o id_origem (UUID) gerado para ela."""
    id_origem = str(uuid.uuid4())
    with con:
        cursor = con.execute(
            """
            INSERT INTO leitura (id_origem, id_sensor, ocorrido_em, estado, valor)
            SELECT ?, id_sensor, ?, ?, ? FROM sensor WHERE tipo = ? AND lugar = ?
            """,
            (id_origem, ocorrido_em, estado, valor, tipo, lugar),
        )
    if cursor.rowcount == 0:
        raise ValueError(f"sensor não configurado neste hub: {tipo}/{lugar}")
    return id_origem


def pendentes(con: sqlite3.Connection, limite: int = 100) -> list[sqlite3.Row]:
    """Leituras ainda não confirmadas pela API, da mais antiga para a mais nova, com o quarto do hub."""
    return con.execute(
        """
        SELECT l.id_leitura, l.id_origem, h.site, h.quarto, s.tipo, s.lugar, l.ocorrido_em, l.estado, l.valor
          FROM leitura l
          JOIN sensor s USING (id_sensor)
         CROSS JOIN hub h
         WHERE l.situacao = 'pendente'
         ORDER BY l.id_leitura
         LIMIT ?
        """,
        (limite,),
    ).fetchall()


def registrar_resultado(con: sqlite3.Connection, id_leitura: int, situacao: str,
                        status_http: int | None, erro: str | None) -> None:
    """
    Anota o resultado de uma tentativa de envio. `situacao`: 'enviada', 'rejeitada' ou 'pendente' (falhou e
    será tentada de novo).
    """
    with con:
        con.execute(
            """
            UPDATE leitura
               SET situacao = ?, tentativas = tentativas + 1, status_http = ?, ultimo_erro = ?,
                   enviada_em = CASE WHEN ? = 'enviada' THEN ? END
             WHERE id_leitura = ?
            """,
            (situacao, status_http, erro, situacao, agora(), id_leitura),
        )


def contagem(con: sqlite3.Connection) -> dict[str, int]:
    """Quantas leituras há em cada situação."""
    linhas = con.execute("SELECT situacao, count(*) AS n FROM leitura GROUP BY situacao").fetchall()
    return {"pendente": 0, "enviada": 0, "rejeitada": 0} | {linha["situacao"]: linha["n"] for linha in linhas}
