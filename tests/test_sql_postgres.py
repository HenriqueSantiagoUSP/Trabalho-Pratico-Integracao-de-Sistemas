"""
DDL do banco da API (sql/api_postgres.sql) num PostgreSQL de verdade: roda, roda de novo e recusa o que deve recusar.

Teste de integração: precisa de um PostgreSQL acessível e da variável TESTE_DATABASE_URL (por exemplo
postgresql://postgres:<senha>@127.0.0.1:5433/postgres; como subir um em docs/desenvolvimento.md). Sem ela, é pulado.
Cada execução cria um schema próprio e o apaga no fim, sem tocar no resto do banco.
"""

import os
import uuid
from pathlib import Path

import psycopg
import pytest
from psycopg import errors

URL = os.environ.get("TESTE_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TESTE_DATABASE_URL não definida (teste de integração)")

DDL = (Path(__file__).resolve().parents[1] / "sql" / "api_postgres.sql").read_text(encoding="utf-8")
TABELAS = {"ilpi", "cuidador", "quarto", "idoso", "pulseira", "sensor", "leitura", "historico_quarto", "alerta"}


@pytest.fixture(scope="module")
def conexao():
    schema = f"teste_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(URL, autocommit=True) as con:
        con.execute(f"CREATE SCHEMA {schema}")
        con.execute(f"SET search_path TO {schema}")
        con.execute(DDL)
        con.execute(DDL)   # IF NOT EXISTS: a segunda execução não falha
        try:
            yield con
        finally:
            con.execute(f"DROP SCHEMA {schema} CASCADE")


@pytest.fixture(scope="module")
def cadastro(conexao):
    """Uma ILPI, um quarto duplo com sensor de temperatura, um cuidador, um idoso no quarto com pulseira."""
    def um(sql, *valores):
        return conexao.execute(sql, valores).fetchone()[0]

    ilpi = um("INSERT INTO ilpi (nome, site, endereco) VALUES ('ILPI Butantã', 'butanta', 'Rua A, 1') RETURNING id_ilpi")
    quarto = um("INSERT INTO quarto (id_ilpi, codigo, capacidade) VALUES (%s, 'quarto101', 2) RETURNING id_quarto", ilpi)
    sensor = um("INSERT INTO sensor (id_quarto, tipo, lugar, modelo) VALUES (%s, 'temperatura', 'quarto', 'LM35DZ') "
                "RETURNING id_sensor", quarto)
    cuidador = um("INSERT INTO cuidador (id_ilpi, nome) VALUES (%s, 'Ana') RETURNING id_cuidador", ilpi)
    idoso = um("INSERT INTO idoso (nome, data_nascimento, id_quarto) VALUES ('José', '1940-05-01', %s) "
               "RETURNING id_idoso", quarto)
    conexao.execute("INSERT INTO pulseira (id_pulseira, id_idoso) VALUES ('a1b2c3', %s)", (idoso,))
    return {"ilpi": ilpi, "quarto": quarto, "sensor": sensor, "cuidador": cuidador, "idoso": idoso}


def test_tabelas_criadas(conexao):
    linhas = conexao.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = current_schema()").fetchall()
    assert {linha[0] for linha in linhas} == TABELAS


def test_id_gerado_pelo_banco_nao_aceita_valor_manual(conexao):
    with pytest.raises(errors.GeneratedAlways):
        conexao.execute("INSERT INTO ilpi (id_ilpi, nome, site, endereco) VALUES (99, 'X', 'x', 'Rua X')")


@pytest.mark.parametrize("site", ["Butantã", "vila sonia", ""])
def test_site_fora_do_padrao(conexao, site):
    with pytest.raises(errors.CheckViolation):
        conexao.execute("INSERT INTO ilpi (nome, site, endereco) VALUES ('X', %s, 'Rua X')", (site,))


def test_leitura_recebe_uuid_e_hora_de_recebimento(conexao, cadastro):
    id_origem, recebido_em = conexao.execute(
        "INSERT INTO leitura (id_sensor, ocorrido_em, valor) VALUES (%s, '2026-12-03T20:15:00Z', 23.4) "
        "RETURNING id_origem, recebido_em", (cadastro["sensor"],)).fetchone()
    assert isinstance(id_origem, uuid.UUID) and recebido_em is not None


def test_media_de_temperatura_sem_erro_de_arredondamento(conexao, cadastro):
    sensor = conexao.execute(
        "INSERT INTO sensor (id_quarto, tipo, lugar, modelo) VALUES (%s, 'temperatura', 'janela', 'LM35DZ') "
        "RETURNING id_sensor", (cadastro["quarto"],)).fetchone()[0]
    for _ in range(2):
        conexao.execute("INSERT INTO leitura (id_sensor, ocorrido_em, valor) VALUES (%s, now(), 23.4)", (sensor,))
    media = conexao.execute("SELECT avg(valor) FROM leitura WHERE id_sensor = %s", (sensor,)).fetchone()[0]
    assert media == 23.4   # DOUBLE PRECISION; com REAL, a média (calculada em double) daria 23.399999618530273


def test_leitura_id_origem_unico(conexao, cadastro):
    origem = uuid.uuid4()
    sql = "INSERT INTO leitura (id_origem, id_sensor, ocorrido_em, valor) VALUES (%s, %s, now(), 22.0)"
    conexao.execute(sql, (origem, cadastro["sensor"]))
    with pytest.raises(errors.UniqueViolation):
        conexao.execute(sql, (origem, cadastro["sensor"]))


@pytest.mark.parametrize("estado, valor", [(None, None), ("aberta", 23.5)])
def test_leitura_exige_exatamente_estado_ou_valor(conexao, cadastro, estado, valor):
    with pytest.raises(errors.CheckViolation):
        conexao.execute("INSERT INTO leitura (id_sensor, ocorrido_em, estado, valor) VALUES (%s, now(), %s, %s)",
                        (cadastro["sensor"], estado, valor))


@pytest.mark.parametrize("mac", ["A1B2C3", "a1b2c", "a1b2c3d", "g1b2c3"])
def test_pulseira_mac_fora_do_padrao(conexao, mac):
    with pytest.raises(errors.CheckViolation):
        conexao.execute("INSERT INTO pulseira (id_pulseira) VALUES (%s)", (mac,))


def test_alerta_estado_e_fim(conexao, cadastro):
    sql = ("INSERT INTO alerta (id_origem, id_quarto, tipo, estado, inicio, fim) "
           "VALUES (%s, %s, 'queda', %s, '2026-12-03T20:00:00Z', %s)")
    conexao.execute(sql, ("a1b2c3-1", cadastro["quarto"], "ativo", None))
    conexao.execute(sql, ("a1b2c3-2", cadastro["quarto"], "resolvido", "2026-12-03T20:10:00Z"))
    with pytest.raises(errors.CheckViolation):     # ativo com fim
        conexao.execute(sql, ("a1b2c3-3", cadastro["quarto"], "ativo", "2026-12-03T20:10:00Z"))
    with pytest.raises(errors.CheckViolation):     # encerrado sem fim
        conexao.execute(sql, ("a1b2c3-4", cadastro["quarto"], "cancelado", None))
    with pytest.raises(errors.CheckViolation):     # fim antes do início
        conexao.execute(sql, ("a1b2c3-5", cadastro["quarto"], "resolvido", "2026-12-03T19:00:00Z"))
    with pytest.raises(errors.UniqueViolation):    # mesmo id do hub no mesmo quarto
        conexao.execute(sql, ("a1b2c3-1", cadastro["quarto"], "ativo", None))


def test_alerta_tipo_do_protocolo_atual(conexao, cadastro):
    sql = "INSERT INTO alerta (id_origem, id_quarto, tipo, inicio) VALUES (%s, %s, %s, now())"
    conexao.execute(sql, ("ajuda-1", cadastro["quarto"], "ajuda"))
    with pytest.raises(errors.CheckViolation):     # nome antigo, trocado no protocolo em 2026-11-17
        conexao.execute(sql, ("x-1", cadastro["quarto"], "vestivel_offline"))


def test_uma_estadia_aberta_por_idoso(conexao, cadastro):
    sql = "INSERT INTO historico_quarto (id_idoso, id_quarto, data_entrada, data_saida) VALUES (%s, %s, %s, %s)"
    conexao.execute(sql, (cadastro["idoso"], cadastro["quarto"], "2026-01-01", "2026-06-30"))
    conexao.execute(sql, (cadastro["idoso"], cadastro["quarto"], "2026-07-01", None))
    with pytest.raises(errors.UniqueViolation):
        conexao.execute(sql, (cadastro["idoso"], cadastro["quarto"], "2026-08-01", None))
    with pytest.raises(errors.CheckViolation):     # saída antes da entrada
        conexao.execute(sql, (cadastro["idoso"], cadastro["quarto"], "2026-05-01", "2026-04-01"))


def test_quarto_ocupado_nao_pode_ser_apagado(conexao, cadastro):
    with pytest.raises(errors.ForeignKeyViolation):
        conexao.execute("DELETE FROM quarto WHERE id_quarto = %s", (cadastro["quarto"],))


def test_apagar_idoso_libera_a_pulseira_e_o_sensor_leva_as_leituras(conexao, cadastro):
    um = conexao.execute
    idoso = um("INSERT INTO idoso (nome, data_nascimento) VALUES ('Maria', '1938-02-10') RETURNING id_idoso").fetchone()[0]
    um("INSERT INTO pulseira (id_pulseira, id_idoso) VALUES ('d4e5f6', %s)", (idoso,))
    um("DELETE FROM idoso WHERE id_idoso = %s", (idoso,))
    assert um("SELECT id_idoso FROM pulseira WHERE id_pulseira = 'd4e5f6'").fetchone()[0] is None

    sensor = um("INSERT INTO sensor (id_quarto, tipo, lugar, modelo) VALUES (%s, 'porta', 'banheiro', 'MC-38') "
                "RETURNING id_sensor", (cadastro["quarto"],)).fetchone()[0]
    um("INSERT INTO leitura (id_sensor, ocorrido_em, estado) VALUES (%s, now(), 'aberta')", (sensor,))
    um("DELETE FROM sensor WHERE id_sensor = %s", (sensor,))
    assert um("SELECT count(*) FROM leitura WHERE id_sensor = %s", (sensor,)).fetchone()[0] == 0
