"""Banco local do controlador (hub/banco_local.py) sobre o DDL de sql/. Testes no PC, SQLite em memória."""

import re
from pathlib import Path

import pytest
from hub import banco_local
from hub.__main__ import SENSORES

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
    (pendente,) = banco_local.pendentes(con)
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
    assert [linha["valor"] for linha in banco_local.pendentes(con)] == [21.0, 21.1, 21.2]


def test_registrar_resultados(con):
    for _ in range(3):
        banco_local.inserir_leitura(con, "porta", "banheiro", banco_local.agora(), estado="aberta")
    ids = [linha["id_leitura"] for linha in banco_local.pendentes(con)]
    banco_local.registrar_resultado(con, ids[0], "enviada", 201, None)
    banco_local.registrar_resultado(con, ids[1], "rejeitada", 400, "sensor não cadastrado")
    banco_local.registrar_resultado(con, ids[2], "pendente", 503, "banco indisponível")
    linhas = {linha["id_leitura"]: linha for linha in con.execute("SELECT * FROM leitura")}
    assert linhas[ids[0]]["situacao"] == "enviada" and linhas[ids[0]]["enviada_em"] is not None
    assert (linhas[ids[1]]["situacao"], linhas[ids[1]]["ultimo_erro"]) == ("rejeitada", "sensor não cadastrado")
    assert (linhas[ids[2]]["situacao"], linhas[ids[2]]["tentativas"]) == ("pendente", 1)
    assert [linha["id_leitura"] for linha in banco_local.pendentes(con)] == [ids[2]]
