"""
Ingestão e consulta de leituras contra um PostgreSQL de verdade (integração; pulados sem TESTE_DATABASE_URL).

O schema temporário tem o cadastro inicial (servidor/cadastro_inicial.py): ILPI butanta, quartos quarto101 e
quarto102, cada um com os quatro sensores do hub.
"""

import uuid

import pytest


def leitura(**campos):
    base = {"id_origem": str(uuid.uuid4()), "site": "butanta", "quarto": "quarto101", "tipo": "temperatura",
            "lugar": "quarto", "ocorrido_em": "2026-12-03T20:15:00Z", "valor": 23.5}
    base.update(campos)
    return {nome: valor for nome, valor in base.items() if valor is not ...}


@pytest.fixture
def enviar(cliente, cabecalho):
    return lambda corpo: cliente.post("/leituras", json=corpo, headers=cabecalho)


def test_saude_ok(cliente):
    resposta = cliente.get("/saude")
    assert resposta.status_code == 200
    assert resposta.get_json() == {"situacao": "ok"}


def test_cria_leitura_de_temperatura(enviar):
    corpo = leitura()
    resposta = enviar(corpo)
    assert resposta.status_code == 201
    gravada = resposta.get_json()
    assert resposta.headers["Location"] == f"/leituras/{gravada['id_leitura']}"
    assert {c: gravada[c] for c in ("id_origem", "site", "quarto", "tipo", "lugar", "ocorrido_em", "valor")} == \
           {c: corpo[c] for c in ("id_origem", "site", "quarto", "tipo", "lugar", "ocorrido_em", "valor")}
    assert gravada["estado"] is None
    assert gravada["recebido_em"].endswith("Z")


def test_reenvio_devolve_200_sem_duplicar(enviar):
    corpo = leitura()
    primeira = enviar(corpo)
    segunda = enviar(corpo)
    assert (primeira.status_code, segunda.status_code) == (201, 200)
    assert segunda.get_json()["id_leitura"] == primeira.get_json()["id_leitura"]


def test_porta_e_presenca(enviar):
    porta = enviar(leitura(tipo="porta", lugar="banheiro", estado="aberta", valor=...))
    presenca = enviar(leitura(tipo="presenca", estado="detectada", valor=..., quarto="quarto102"))
    assert (porta.status_code, presenca.status_code) == (201, 201)
    assert (porta.get_json()["estado"], porta.get_json()["valor"]) == ("aberta", None)
    assert presenca.get_json()["quarto"] == "quarto102"


def test_instante_com_deslocamento_gravado_em_utc(enviar):
    resposta = enviar(leitura(ocorrido_em="2026-12-03T17:15:00-03:00"))
    assert resposta.get_json()["ocorrido_em"] == "2026-12-03T20:15:00Z"


def test_sensor_nao_cadastrado_400(enviar):
    resposta = enviar(leitura(quarto="quarto999"))
    assert resposta.status_code == 400
    assert resposta.get_json() == {"erro": "sensor não cadastrado: butanta/quarto999/temperatura/quarto"}


def test_corpo_que_nao_e_json_400(cliente, cabecalho):
    resposta = cliente.post("/leituras", data="temperatura=23", headers=cabecalho)
    assert resposta.status_code == 400


def test_buscar_leitura(cliente, cabecalho, enviar):
    criada = enviar(leitura()).get_json()
    resposta = cliente.get(f"/leituras/{criada['id_leitura']}", headers=cabecalho)
    assert resposta.status_code == 200
    assert resposta.get_json() == criada
    nao_existe = cliente.get("/leituras/999999999", headers=cabecalho)
    assert nao_existe.status_code == 404
    assert nao_existe.get_json() == {"erro": "leitura 999999999 não existe"}


def test_lista_de_rotas(cliente, cabecalho):
    rotas = {item["rota"] for item in cliente.get("/", headers=cabecalho).get_json()["rotas"]}
    assert {"/saude", "/leituras", "/leituras/<int:id_leitura>"} <= rotas
