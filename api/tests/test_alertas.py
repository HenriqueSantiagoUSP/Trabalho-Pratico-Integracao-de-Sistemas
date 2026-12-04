"""
Ingestão e consulta de alertas, e o cadastro inicial, contra um PostgreSQL de verdade (integração; pulados sem
TESTE_DATABASE_URL).

Cadastro do schema de teste (servidor/cadastro_inicial.py), na ILPI butanta: quarto101 com dois residentes
(pulseiras a1b2c3 e b2c3d4) e quarto102 com um (pulseira d4e5f6).
"""

import uuid

import psycopg
import pytest
from servidor.cadastro_inicial import popular


def alerta(**campos):
    base = {"id_origem": f"a1b2c3-{uuid.uuid4().hex[:6]}", "site": "butanta", "quarto": "quarto101", "tipo": "queda",
            "inicio": "2026-12-03T20:15:00Z", "id_pulseira": "a1b2c3", "detalhe": "impacto de 3,2 g"}
    base.update(campos)
    return {nome: valor for nome, valor in base.items() if valor is not ...}


@pytest.fixture
def enviar(cliente, cabecalho):
    return lambda corpo: cliente.post("/alertas", json=corpo, headers=cabecalho)


@pytest.fixture(scope="module")
def ids_idosos(conninfo_teste):
    """id do dono de cada pulseira do cadastro."""
    with psycopg.connect(conninfo_teste) as con:
        return dict(con.execute("SELECT id_pulseira, id_idoso FROM pulseira").fetchall())


def test_cadastro_inicial_e_idempotente(conninfo_teste):
    with psycopg.connect(conninfo_teste) as con:
        assert popular(con) == {"ilpi": 0, "quarto": 0, "sensor": 0, "idoso": 0, "pulseira": 0, "cuidador": 0}
        contagem = {tabela: con.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]
                    for tabela in ("ilpi", "quarto", "sensor", "idoso", "pulseira", "historico_quarto", "cuidador")}
    assert contagem == {"ilpi": 2, "quarto": 4, "sensor": 16, "idoso": 6, "pulseira": 6, "historico_quarto": 6,
                        "cuidador": 6}


def test_alerta_novo_201(enviar, ids_idosos):
    corpo = alerta()
    resposta = enviar(corpo)
    assert resposta.status_code == 201
    criado = resposta.get_json()
    assert resposta.headers["Location"] == f"/alertas/{criado['id_alerta']}"
    assert {c: criado[c] for c in ("id_origem", "site", "quarto", "tipo", "inicio", "id_pulseira", "detalhe")} == \
           {c: corpo[c] for c in ("id_origem", "site", "quarto", "tipo", "inicio", "id_pulseira", "detalhe")}
    assert (criado["estado"], criado["fim"], criado["id_cuidador"]) == ("ativo", None, None)
    assert criado["id_idoso"] == ids_idosos["a1b2c3"]            # o dono da pulseira


def test_reenvio_e_encerramento(enviar):
    corpo = alerta()
    primeiro = enviar(corpo).get_json()
    reenvio = enviar(corpo)
    assert reenvio.status_code == 200 and reenvio.get_json()["id_alerta"] == primeiro["id_alerta"]

    cancelado = enviar(corpo | {"estado": "cancelado", "fim": "2026-12-03T20:15:09Z", "detalhe": None})
    assert cancelado.status_code == 200
    dados = cancelado.get_json()
    assert (dados["estado"], dados["fim"], dados["detalhe"]) == ("cancelado", "2026-12-03T20:15:09Z",
                                                                 "impacto de 3,2 g")
    assert dados["atualizado_em"] >= primeiro["atualizado_em"]

    de_novo = enviar(corpo | {"estado": "cancelado", "fim": "2026-12-03T20:15:09Z"})
    assert de_novo.status_code == 200                               # reenvio do encerramento
    reabrir = enviar(corpo)
    assert (reabrir.status_code, reabrir.get_json()) == (409, {"erro": "alerta já encerrado"})
    outro_fim = enviar(corpo | {"estado": "resolvido", "fim": "2026-12-03T20:30:00Z"})
    assert outro_fim.status_code == 409


def test_alerta_ja_encerrado_na_primeira_vez(enviar):
    resposta = enviar(alerta(tipo="bateria_baixa", estado="resolvido", inicio="2026-12-03T10:00:00Z",
                             fim="2026-12-03T10:03:00Z"))
    assert resposta.status_code == 201 and resposta.get_json()["estado"] == "resolvido"


def test_mesmo_id_com_outro_tipo_409(enviar):
    corpo = alerta()
    enviar(corpo)
    resposta = enviar(corpo | {"tipo": "ajuda"})
    assert resposta.status_code == 409
    assert "outro tipo ou início" in resposta.get_json()["erro"]


def test_mesmo_id_em_outro_quarto_e_outro_alerta(enviar):
    id_origem = f"temperatura-{uuid.uuid4().int % 10**9}"
    um = enviar(alerta(id_origem=id_origem, tipo="temperatura", id_pulseira=...))
    outro = enviar(alerta(id_origem=id_origem, tipo="temperatura", id_pulseira=..., quarto="quarto102"))
    assert (um.status_code, outro.status_code) == (201, 201)
    assert um.get_json()["id_alerta"] != outro.get_json()["id_alerta"]


def test_idoso_deduzido_pelo_quarto(enviar, ids_idosos):
    unico = enviar(alerta(tipo="saida_noturna", id_pulseira=..., quarto="quarto102")).get_json()
    assert unico["id_idoso"] == ids_idosos["d4e5f6"]                # quarto102: um ocupante só
    duplo = enviar(alerta(tipo="saida_noturna", id_pulseira=...)).get_json()
    assert duplo["id_idoso"] is None                                # quarto101: dois ocupantes


@pytest.mark.parametrize("campos, mensagem", [
    ({"quarto": "quarto999"}, "quarto não cadastrado: butanta/quarto999"),
    ({"id_pulseira": "ffffff"}, "pulseira não cadastrada: ffffff"),
])
def test_referencia_inexistente_400(enviar, campos, mensagem):
    resposta = enviar(alerta(**campos))
    assert (resposta.status_code, resposta.get_json()) == (400, {"erro": mensagem})


def test_buscar_alerta(cliente, cabecalho, enviar):
    criado = enviar(alerta()).get_json()
    resposta = cliente.get(f"/alertas/{criado['id_alerta']}", headers=cabecalho)
    assert (resposta.status_code, resposta.get_json()) == (200, criado)
    assert cliente.get("/alertas/999999999", headers=cabecalho).status_code == 404
