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
TABELAS = {"ilpi", "cuidador", "quarto", "idoso", "pulseira", "sensor", "leitura", "historico_quarto", "alerta",
           "alerta_evento", "estado_hub", "estado_pulseira", "chave_api"}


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


# --- branch melhorias: reconhecido, auditoria, estado dos dispositivos, chaves --------------------------------------

def test_reconhecido_esta_em_aberto_e_detalhe_e_jsonb(conexao, cadastro):
    sql = ("INSERT INTO alerta (id_origem, id_quarto, tipo, estado, inicio, fim, detalhe) "
           "VALUES (%s, %s, 'queda', %s, '2026-12-03T20:00:00Z', %s, %s) RETURNING detalhe")
    detalhe = conexao.execute(sql, ("m-1", cadastro["quarto"], "reconhecido", None, '{"a2": 7.88, "prob": 0.97}')
                              ).fetchone()[0]
    assert detalhe == {"a2": 7.88, "prob": 0.97}                   # volta como objeto
    with pytest.raises(errors.CheckViolation):     # reconhecido ainda não tem fim
        conexao.execute(sql, ("m-2", cadastro["quarto"], "reconhecido", "2026-12-03T20:05:00Z", None))
    with pytest.raises(errors.InvalidTextRepresentation):           # detalhe que não é JSON
        conexao.execute(sql, ("m-3", cadastro["quarto"], "ativo", None, "impacto de 3 g"))


def test_eventos_do_alerta(conexao, cadastro):
    id_alerta = conexao.execute("INSERT INTO alerta (id_origem, id_quarto, tipo, inicio) VALUES "
                                "('m-4', %s, 'ajuda', now()) RETURNING id_alerta", (cadastro["quarto"],)).fetchone()[0]
    sql = "INSERT INTO alerta_evento (id_alerta, evento, origem, id_cuidador, ocorrido_em) VALUES (%s, %s, %s, %s, now())"
    conexao.execute(sql, (id_alerta, "aberto", "hub", None))
    conexao.execute(sql, (id_alerta, "reconhecido", "cuidador", cadastro["cuidador"]))
    with pytest.raises(errors.CheckViolation):     # o hub não reconhece
        conexao.execute(sql, (id_alerta, "reconhecido", "hub", None))
    with pytest.raises(errors.CheckViolation):     # o cuidador não cancela (é o residente, pela pulseira)
        conexao.execute(sql, (id_alerta, "cancelado", "cuidador", cadastro["cuidador"]))
    conexao.execute("DELETE FROM alerta WHERE id_alerta = %s", (id_alerta,))   # os eventos vão junto
    assert conexao.execute("SELECT count(*) FROM alerta_evento WHERE id_alerta = %s", (id_alerta,)).fetchone()[0] == 0


def test_estado_dos_dispositivos(conexao, cadastro):
    conexao.execute("INSERT INTO estado_hub (id_quarto, estado, fw, ocorrido_em) VALUES (%s, 'online', '0.1.0', now())",
                    (cadastro["quarto"],))
    sql = "INSERT INTO estado_pulseira (id_pulseira, estado, bateria_mv, rssi, ocorrido_em) VALUES ('a1b2c3', %s, %s, %s, now())"
    with pytest.raises(errors.CheckViolation):
        conexao.execute(sql, ("online", 9000, -60))                # bateria fora da faixa
    with pytest.raises(errors.CheckViolation):
        conexao.execute(sql, ("online", 3900, 10))                 # rssi positivo
    with pytest.raises(errors.CheckViolation):
        conexao.execute(sql, ("dormindo", None, None))
    conexao.execute(sql, ("online", 3900, -61))


def test_chave_de_dispositivo(conexao, cadastro):
    sql = "INSERT INTO chave_api (nome, papel, id_quarto, hash, prefixo) VALUES (%s, %s, %s, %s, 'disp_abcdefg')"
    resumo = "a" * 64
    conexao.execute(sql, ("hub do quarto101", "controlador", cadastro["quarto"], resumo))
    with pytest.raises(errors.UniqueViolation):
        conexao.execute(sql, ("outra", "consulta", None, resumo))
    with pytest.raises(errors.CheckViolation):     # controlador sem quarto
        conexao.execute(sql, ("sem quarto", "controlador", None, "b" * 64))
    with pytest.raises(errors.CheckViolation):     # consulta presa a um quarto
        conexao.execute(sql, ("painel", "consulta", cadastro["quarto"], "c" * 64))
    with pytest.raises(errors.CheckViolation):     # a chave em si, e não o SHA-256
        conexao.execute(sql, ("vazada", "consulta", None, "disp_chave_em_texto"))
