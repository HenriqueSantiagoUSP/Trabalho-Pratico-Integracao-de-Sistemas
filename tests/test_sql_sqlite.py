"""
DDL do banco local do controlador (sql/controlador_sqlite.sql): roda, roda de novo e recusa o que deve recusar.

Testes no PC, com o SQLite em memória (sem Docker).
"""

import sqlite3
from pathlib import Path

import pytest

DDL = (Path(__file__).resolve().parents[1] / "sql" / "controlador_sqlite.sql").read_text(encoding="utf-8")
UUID = "0b0f6c3e-6f1d-4c55-9a7e-2f1c9e8d7a10"


@pytest.fixture
def banco():
    conexao = sqlite3.connect(":memory:")
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.executescript(DDL)
    conexao.execute("INSERT INTO hub (id_hub, site, quarto) VALUES (1, 'butanta', 'quarto101')")
    conexao.execute("INSERT INTO sensor (id_sensor, tipo, lugar, modelo) VALUES (1, 'temperatura', 'quarto', 'LM35DZ')")
    conexao.execute("INSERT INTO sensor (id_sensor, tipo, lugar, modelo) VALUES (2, 'porta', 'banheiro', 'MC-38')")
    yield conexao
    conexao.close()


def inserir_leitura(banco, **campos):
    linha = {"id_origem": UUID, "id_sensor": 1, "ocorrido_em": "2026-12-03T20:15:00Z", "estado": None, "valor": 23.5}
    linha.update(campos)
    colunas = ", ".join(linha)
    marcadores = ", ".join(f":{c}" for c in linha)
    banco.execute(f"INSERT INTO leitura ({colunas}) VALUES ({marcadores})", linha)


def inserir_alerta(banco, **campos):
    linha = {"id_origem": "a1b2c3-1", "tipo": "queda", "estado": "ativo", "inicio": "2026-12-03T20:15:00Z", "fim": None}
    linha.update(campos)
    colunas = ", ".join(linha)
    marcadores = ", ".join(f":{c}" for c in linha)
    banco.execute(f"INSERT INTO alerta ({colunas}) VALUES ({marcadores})", linha)


def test_ddl_cria_as_tabelas_e_roda_de_novo(banco):
    banco.executescript(DDL)   # IF NOT EXISTS: a segunda execução não falha
    tabelas = {linha[0] for linha in banco.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert tabelas == {"hub", "sensor", "leitura", "alerta", "estado"}


def test_hub_tem_uma_linha_so(banco):
    with pytest.raises(sqlite3.IntegrityError):
        banco.execute("INSERT INTO hub (id_hub, site, quarto) VALUES (2, 'butanta', 'quarto102')")


def test_leitura_nasce_pendente(banco):
    inserir_leitura(banco)
    situacao, tentativas, enviada_em = banco.execute("SELECT situacao, tentativas, enviada_em FROM leitura").fetchone()
    assert (situacao, tentativas, enviada_em) == ("pendente", 0, None)


def test_porta_com_estado(banco):
    inserir_leitura(banco, id_sensor=2, estado="aberta", valor=None)


@pytest.mark.parametrize("estado, valor", [(None, None), ("aberta", 23.5)])
def test_leitura_exige_exatamente_estado_ou_valor(banco, estado, valor):
    with pytest.raises(sqlite3.IntegrityError):
        inserir_leitura(banco, estado=estado, valor=valor)


@pytest.mark.parametrize("instante", [
    "2026-12-03 20:15:00",       # sem o T e o Z
    "2026-12-03T20:15:00",       # sem o Z (fuso ambíguo)
    "2026-12-03T20:15:00.5Z",    # com fração de segundo
    "2026-02-30T10:00:00Z",      # data que não existe
    "ontem",
])
def test_instante_fora_do_formato_e_recusado(banco, instante):
    with pytest.raises(sqlite3.IntegrityError):
        inserir_leitura(banco, ocorrido_em=instante)


def test_id_origem_unico(banco):
    inserir_leitura(banco)
    with pytest.raises(sqlite3.IntegrityError):
        inserir_leitura(banco)


def test_sensor_inexistente_e_recusado(banco):
    with pytest.raises(sqlite3.IntegrityError):
        inserir_leitura(banco, id_sensor=99)


def test_estado_e_tipo_fora_da_lista(banco):
    with pytest.raises(sqlite3.IntegrityError):
        inserir_leitura(banco, id_sensor=2, estado="entreaberta", valor=None)
    with pytest.raises(sqlite3.IntegrityError):
        banco.execute("INSERT INTO sensor (tipo, lugar, modelo) VALUES ('umidade', 'quarto', 'DHT22')")


def test_enviada_exige_data_de_envio(banco):
    inserir_leitura(banco)
    with pytest.raises(sqlite3.IntegrityError):
        banco.execute("UPDATE leitura SET situacao = 'enviada'")
    banco.execute("UPDATE leitura SET situacao = 'enviada', enviada_em = '2026-12-03T20:15:01Z', status_http = 201")


def test_tipo_real_recusa_texto(banco):
    with pytest.raises(sqlite3.IntegrityError):   # STRICT
        inserir_leitura(banco, valor="quente")


def test_alerta_ativo_sem_fim_e_encerrado_com_fim(banco):
    inserir_alerta(banco)
    inserir_alerta(banco, id_origem="a1b2c3-2", estado="cancelado", fim="2026-12-03T20:15:10Z")
    with pytest.raises(sqlite3.IntegrityError):
        inserir_alerta(banco, id_origem="a1b2c3-3", estado="ativo", fim="2026-12-03T20:16:00Z")
    with pytest.raises(sqlite3.IntegrityError):
        inserir_alerta(banco, id_origem="a1b2c3-4", estado="resolvido", fim=None)
    with pytest.raises(sqlite3.IntegrityError):   # fim antes do início
        inserir_alerta(banco, id_origem="a1b2c3-5", estado="resolvido", fim="2026-12-03T20:00:00Z")


def test_alerta_tipo_do_protocolo_atual(banco):
    inserir_alerta(banco, tipo="ajuda")
    inserir_alerta(banco, id_origem="pulseira_offline-1", tipo="pulseira_offline")
    with pytest.raises(sqlite3.IntegrityError):   # nome antigo, trocado no protocolo em 2026-11-17
        inserir_alerta(banco, id_origem="x-1", tipo="vestivel_offline")


@pytest.mark.parametrize("pulseira, aceita", [("a1b2c3", True), (None, True), ("A1B2C3", False), ("a1b2c", False)])
def test_alerta_id_pulseira(banco, pulseira, aceita):
    if aceita:
        inserir_alerta(banco, id_pulseira=pulseira)
    else:
        with pytest.raises(sqlite3.IntegrityError):
            inserir_alerta(banco, id_pulseira=pulseira)


# --- branch melhorias -----------------------------------------------------------------------------------------------

def inserir_estado(banco, **campos):
    linha = {"dispositivo": "pulseira", "id_pulseira": "a1b2c3", "estado": "online", "bateria_mv": 3900, "rssi": -61,
             "atividade": 0.12, "ocorrido_em": "2026-12-03T20:15:00Z"}
    linha.update(campos)
    colunas = ", ".join(linha)
    marcadores = ", ".join(f":{c}" for c in linha)
    banco.execute(f"INSERT INTO estado ({colunas}) VALUES ({marcadores})", linha)


def test_estado_de_dispositivo(banco):
    inserir_estado(banco)
    inserir_estado(banco, dispositivo="hub", id_pulseira=None, bateria_mv=None, rssi=None, atividade=None)
    for errado in ({"dispositivo": "hub"},                       # hub com pulseira
                   {"id_pulseira": None},                         # pulseira sem pulseira
                   {"estado": "dormindo"}, {"rssi": 5}, {"bateria_mv": -1},
                   {"ocorrido_em": "2026-12-03 20:15:00"}):
        with pytest.raises(sqlite3.IntegrityError):
            inserir_estado(banco, **errado)


def test_detalhe_do_alerta_e_json_e_hub_guarda_a_numeracao(banco):
    inserir_alerta(banco, detalhe='{"a2": 7.88, "prob": 0.97}')
    with pytest.raises(sqlite3.IntegrityError):
        inserir_alerta(banco, id_origem="a1b2c3-2", detalhe="impacto de 3 g")
    assert banco.execute("SELECT seq_alertas FROM hub").fetchone()[0] == 0
    with pytest.raises(sqlite3.IntegrityError):
        banco.execute("UPDATE hub SET seq_alertas = -1")
