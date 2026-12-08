"""Banco local do controlador (hub/banco_local.py) sobre o DDL de sql/. Testes no PC, SQLite em memória."""

import re
import sqlite3
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from hub import banco_local
from hub.__main__ import SENSORES
from hub.simulacao import Alerta, EstadoDispositivo, Leitura

DDL = Path(__file__).resolve().parents[2] / "sql" / "controlador_sqlite.sql"


@pytest.fixture
def con():
    conexao = banco_local.abrir(":memory:", DDL)
    banco_local.configurar(conexao, "butanta", "quarto101", SENSORES)
    yield conexao
    conexao.close()


def test_agora_no_formato_do_banco():
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", banco_local.agora())


def test_configurar_pode_rodar_de_novo(con):
    banco_local.configurar(con, "butanta", "quarto101", SENSORES)
    assert con.execute("SELECT count(*) FROM sensor").fetchone()[0] == len(SENSORES)
    assert con.execute("SELECT count(*) FROM hub").fetchone()[0] == 1


def test_banco_de_outro_quarto_e_recusado(con):
    with pytest.raises(ValueError, match="butanta/quarto101"):
        banco_local.configurar(con, "butanta", "quarto102", SENSORES)


def test_leitura_nasce_pendente_com_o_quarto_do_hub(con):
    id_origem = banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=22.7)
    (pendente,) = banco_local.leituras_pendentes(con)
    assert dict(pendente) | {"id_leitura": None, "ocorrido_em": None} == {
        "id_leitura": None, "id_origem": id_origem, "site": "butanta", "quarto": "quarto101", "tipo": "temperatura",
        "lugar": "quarto", "ocorrido_em": None, "estado": None, "valor": 22.7}
    assert banco_local.contagem(con) == {"pendente": 1, "enviada": 0, "rejeitada": 0}


def test_sensor_nao_configurado(con):
    with pytest.raises(ValueError, match="umidade/quarto"):
        banco_local.inserir_leitura(con, "umidade", "quarto", banco_local.agora(), valor=50.0)


def test_pendentes_em_ordem_de_criacao(con):
    for valor in (21.0, 21.1, 21.2):
        banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=valor)
    assert [linha["valor"] for linha in banco_local.leituras_pendentes(con)] == [21.0, 21.1, 21.2]


def test_registrar_resultados(con):
    for _ in range(3):
        banco_local.inserir_leitura(con, "porta", "banheiro", banco_local.agora(), estado="aberta")
    ids = [linha["id_leitura"] for linha in banco_local.leituras_pendentes(con)]
    banco_local.registrar_resultado(con, "leitura", ids[0], "enviada", 201, None)
    banco_local.registrar_resultado(con, "leitura", ids[1], "rejeitada", 400, "sensor não cadastrado")
    banco_local.registrar_resultado(con, "leitura", ids[2], "pendente", 503, "banco indisponível",
                                    "2026-12-03T20:16:00Z")
    linhas = {linha["id_leitura"]: linha for linha in con.execute("SELECT * FROM leitura")}
    assert linhas[ids[0]]["situacao"] == "enviada" and linhas[ids[0]]["enviada_em"] is not None
    assert (linhas[ids[1]]["situacao"], linhas[ids[1]]["ultimo_erro"]) == ("rejeitada", "sensor não cadastrado")
    assert (linhas[ids[2]]["situacao"], linhas[ids[2]]["tentativas"]) == ("pendente", 1)
    assert linhas[ids[2]]["proxima_tentativa_em"] == "2026-12-03T20:16:00Z"
    assert [linha["id_leitura"] for linha in banco_local.leituras_pendentes(con)] == [ids[2]]


# --- alertas -------------------------------------------------------------------------------------------------------

INICIO = datetime(2026, 12, 3, 20, 15, tzinfo=UTC)


def test_alerta_novo_e_encerramento_voltam_a_pendente(con):
    ativo = Alerta("a1b2c3-1", "queda", "ativo", INICIO, id_pulseira="a1b2c3", detalhe={"a2": 7.88, "prob": 0.97})
    banco_local.gravar(con, [], [ativo])
    (pendente,) = banco_local.alertas_pendentes(con)
    assert (pendente["estado"], pendente["inicio"], pendente["fim"]) == ("ativo", "2026-12-03T20:15:00Z", None)
    assert (pendente["site"], pendente["quarto"]) == ("butanta", "quarto101")

    banco_local.registrar_resultado(con, "alerta", pendente["id_alerta"], "enviada", 201, None)
    assert banco_local.alertas_pendentes(con) == []

    cancelado = replace(ativo, estado="cancelado", fim=INICIO + timedelta(seconds=8), detalhe=None)
    banco_local.gravar(con, [], [cancelado])
    (pendente,) = banco_local.alertas_pendentes(con)            # a mudança precisa chegar à API
    esperado = ("cancelado", "2026-12-03T20:15:08Z", '{"a2": 7.88, "prob": 0.97}')   # o detalhe antigo fica (JSON)
    assert (pendente["estado"], pendente["fim"], pendente["detalhe"]) == esperado
    assert banco_local.total_alertas(con) == 1


def test_reenviar_o_mesmo_estado_nao_volta_a_pendente(con):
    ativo = Alerta("bateria_baixa-1", "bateria_baixa", "ativo", INICIO, id_pulseira="a1b2c3")
    banco_local.gravar(con, [], [ativo])
    (pendente,) = banco_local.alertas_pendentes(con)
    banco_local.registrar_resultado(con, "alerta", pendente["id_alerta"], "enviada", 201, None)
    banco_local.gravar(con, [], [ativo])
    assert banco_local.alertas_pendentes(con) == []


def test_gravar_e_uma_transacao(con):
    boa = Leitura("temperatura", "quarto", INICIO, valor=22.0)
    ruim = Leitura("umidade", "quarto", INICIO, valor=50.0)
    with pytest.raises(ValueError):
        banco_local.gravar(con, [boa, ruim], [])
    assert banco_local.vazio(con)                              # a boa também não ficou


def test_tabela_fora_da_lista_e_recusada(con):
    with pytest.raises(KeyError):
        banco_local.registrar_resultado(con, "hub; DROP TABLE leitura", 1, "enviada", 201, None)


# --- estado dos dispositivos, numeração e expurgo (branch melhorias) ------------------------------------------------

def test_estado_novo_tira_da_fila_o_pendente_antigo_do_mesmo_dispositivo(con):
    resumo = EstadoDispositivo("pulseira", "online", INICIO, id_pulseira="a1b2c3", bateria_mv=4000, rssi=-60,
                               atividade=0.1)
    hub = EstadoDispositivo("hub", "online", INICIO, fw="0.1.0")
    banco_local.gravar(con, [], [], [hub, resumo])
    banco_local.gravar(con, [], [], [replace(resumo, estado="offline", ocorrido_em=INICIO + timedelta(minutes=1),
                                             bateria_mv=None, rssi=None, atividade=None)])
    pendentes = banco_local.estados_pendentes(con)
    assert [(linha["dispositivo"], linha["estado"]) for linha in pendentes] == [("hub", "online"),
                                                                              ("pulseira", "offline")]
    assert (pendentes[0]["site"], pendentes[0]["quarto"], pendentes[0]["fw"]) == ("butanta", "quarto101", "0.1.0")


def test_estado_enviado_nao_sai_da_fila_com_um_novo(con):
    hub = EstadoDispositivo("hub", "online", INICIO, fw="0.1.0")
    banco_local.gravar(con, [], [], [hub])
    (pendente,) = banco_local.estados_pendentes(con)
    banco_local.registrar_resultado(con, "estado", pendente["id_estado"], "enviada", 200, None)
    banco_local.gravar(con, [], [], [replace(hub, ocorrido_em=INICIO + timedelta(hours=1))])
    assert banco_local.contagem(con, "estado") == {"pendente": 1, "enviada": 1, "rejeitada": 0}


def test_detalhe_que_nao_e_json_e_recusado(con):
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO alerta (id_origem, tipo, inicio, detalhe) VALUES ('x', 'queda', ?, 'texto')",
                    ("2026-12-03T20:15:00Z",))


def test_numeracao_dos_alertas_sobrevive_ao_expurgo(con):
    antigo = INICIO - timedelta(days=30)
    alerta = Alerta("a1b2c3-41", "queda", "cancelado", antigo, fim=antigo + timedelta(seconds=9),
                    id_pulseira="a1b2c3", detalhe={})
    banco_local.gravar(con, [], [alerta], seq_alertas=41)
    (pendente,) = banco_local.alertas_pendentes(con)
    banco_local.registrar_resultado(con, "alerta", pendente["id_alerta"], "enviada", 201, None)
    assert banco_local.expurgar(con, 7, INICIO)["alerta"] == 1
    assert banco_local.total_alertas(con) == 41                # o próximo é a1b2c3-42, sem repetir


def test_expurgo_apaga_so_o_resolvido_e_antigo(con):
    antigo, recente = INICIO - timedelta(days=10), INICIO - timedelta(days=1)
    for quando in (antigo, antigo, recente):
        banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.instante(quando), valor=21.0)
    ids = [linha["id_leitura"] for linha in banco_local.leituras_pendentes(con)]
    banco_local.registrar_resultado(con, "leitura", ids[0], "enviada", 201, None)    # antiga e enviada: sai
    banco_local.registrar_resultado(con, "leitura", ids[2], "enviada", 201, None)    # enviada, mas recente: fica
    ativo = Alerta("ajuda-1", "ajuda", "ativo", antigo, id_pulseira="a1b2c3", detalhe={})
    banco_local.gravar(con, [], [ativo])
    (alerta,) = banco_local.alertas_pendentes(con)
    banco_local.registrar_resultado(con, "alerta", alerta["id_alerta"], "enviada", 201, None)

    apagados = banco_local.expurgar(con, 7, INICIO)
    assert apagados == {"leitura": 1, "alerta": 0, "estado": 0}  # o alerta ativo fica: o encerramento o atualiza
    restantes = {linha["id_leitura"] for linha in con.execute("SELECT id_leitura FROM leitura")}
    assert restantes == {ids[1], ids[2]}                        # a antiga ainda pendente fica


def test_banco_de_versao_anterior_e_recusado(tmp_path):
    antigo = tmp_path / "antigo.db"
    with sqlite3.connect(antigo) as velho:
        velho.execute("CREATE TABLE hub (id_hub INTEGER PRIMARY KEY, site TEXT NOT NULL, quarto TEXT NOT NULL)")
    with pytest.raises(ValueError, match="versão anterior"):
        banco_local.abrir(antigo, DDL)
