"""
Cadastro (CRUD) contra um PostgreSQL de verdade (integração; pulados sem TESTE_DATABASE_URL).

Cada teste cria a sua ILPI (fixture `ilpi`, com site aleatório), para não depender da ordem dos testes nem do
cadastro inicial.
"""

import uuid
from datetime import UTC, date, datetime


def mac_novo() -> str:
    return uuid.uuid4().hex[:6]


def criar(api, url, corpo) -> dict:
    resposta = api.post(url, corpo)
    assert resposta.status_code == 201, resposta.get_json()
    return resposta.get_json()


def quarto_em(api, ilpi, codigo="quarto1", capacidade=1) -> dict:
    return criar(api, "/quartos", {"id_ilpi": ilpi["id_ilpi"], "codigo": codigo, "capacidade": capacidade})


def idoso_em(api, quarto=None, nome="Maria Teste") -> dict:
    corpo = {"nome": nome, "data_nascimento": "1940-05-01"}
    if quarto is not None:
        corpo["id_quarto"] = quarto["id_quarto"]
    return criar(api, "/idosos", corpo)


# ------------------------------------------------------------------------------------------------------- ILPIs

def test_ilpi_crud(api):
    site = f"teste_{uuid.uuid4().hex[:8]}"
    resposta = api.post("/ilpis", {"nome": "Lar Teste", "site": site, "endereco": "Rua B, 2"})
    assert resposta.status_code == 201
    ilpi = resposta.get_json()
    assert resposta.headers["Location"] == f"/ilpis/{ilpi['id_ilpi']}"
    assert api.get(f"/ilpis/{ilpi['id_ilpi']}").get_json() == ilpi
    assert ilpi in api.get("/ilpis").get_json()

    alterada = api.put(f"/ilpis/{ilpi['id_ilpi']}", {"nome": "Lar Novo", "site": site, "endereco": "Rua C, 3"})
    assert alterada.status_code == 200 and alterada.get_json()["nome"] == "Lar Novo"

    assert api.delete(f"/ilpis/{ilpi['id_ilpi']}").status_code == 204
    assert api.get(f"/ilpis/{ilpi['id_ilpi']}").status_code == 404
    assert api.delete(f"/ilpis/{ilpi['id_ilpi']}").status_code == 404
    assert api.put(f"/ilpis/{ilpi['id_ilpi']}", {"nome": "X", "site": site, "endereco": "Y"}).status_code == 404


def test_ilpi_site_duplicado_ou_invalido(api, ilpi):
    duplicada = api.post("/ilpis", {"nome": "Outra", "site": ilpi["site"], "endereco": "Rua D"})
    assert duplicada.status_code == 409
    assert duplicada.get_json()["erro"].startswith("já existe um registro com esse valor")
    invalida = api.post("/ilpis", {"nome": "Outra", "site": "Vila Sônia", "endereco": "Rua D"})
    assert invalida.status_code == 400


def test_ilpi_em_uso_nao_e_apagada(api, ilpi):
    quarto_em(api, ilpi)
    resposta = api.delete(f"/ilpis/{ilpi['id_ilpi']}")
    assert resposta.status_code == 409
    assert resposta.get_json()["erro"].startswith("registro em uso")


# ----------------------------------------------------------------------------------------------------- quartos

def test_quarto_crud_e_filtro(api, ilpi):
    quarto = quarto_em(api, ilpi, "quarto1", capacidade=None)
    assert quarto["capacidade"] == 1                                    # padrão
    outro = quarto_em(api, ilpi, "quarto2", capacidade=2)
    assert {q["id_quarto"] for q in api.get(f"/quartos?id_ilpi={ilpi['id_ilpi']}").get_json()} == \
           {quarto["id_quarto"], outro["id_quarto"]}

    assert api.post("/quartos", {"id_ilpi": ilpi["id_ilpi"], "codigo": "quarto1"}).status_code == 409
    assert api.post("/quartos", {"id_ilpi": 999999, "codigo": "q"}).get_json() == {"erro": "id_ilpi 999999 não existe"}
    assert api.post("/quartos", {"id_ilpi": ilpi["id_ilpi"], "codigo": "q9", "capacidade": 0}).status_code == 400
    assert api.get("/quartos?id_ilpi=abc").status_code == 400

    alterado = api.put(f"/quartos/{quarto['id_quarto']}", {"id_ilpi": ilpi["id_ilpi"], "codigo": "quarto1",
                                                           "capacidade": 3})
    assert alterado.get_json()["capacidade"] == 3


def test_quarto_ocupado_nao_diminui_nem_e_apagado(api, ilpi):
    quarto = quarto_em(api, ilpi, capacidade=2)
    idoso_em(api, quarto)
    idoso_em(api, quarto)
    menor = api.put(f"/quartos/{quarto['id_quarto']}", {"id_ilpi": ilpi["id_ilpi"], "codigo": "quarto1",
                                                        "capacidade": 1})
    assert menor.status_code == 409
    assert api.delete(f"/quartos/{quarto['id_quarto']}").status_code == 409


# ---------------------------------------------------------------------------------------------------- sensores

def test_sensor_crud_e_leituras_vao_junto(api, ilpi):
    quarto = quarto_em(api, ilpi)
    sensor = criar(api, "/sensores", {"id_quarto": quarto["id_quarto"], "tipo": "temperatura", "lugar": "quarto",
                                      "modelo": "LM35DZ"})
    assert api.get(f"/sensores?id_quarto={quarto['id_quarto']}").get_json() == [sensor]
    assert api.post("/sensores", {"id_quarto": quarto["id_quarto"], "tipo": "temperatura", "lugar": "quarto",
                                  "modelo": "LM35"}).status_code == 409
    assert api.post("/sensores", {"id_quarto": quarto["id_quarto"], "tipo": "umidade", "lugar": "quarto",
                                  "modelo": "DHT22"}).status_code == 400

    leitura = api.post("/leituras", {"id_origem": str(uuid.uuid4()), "site": ilpi["site"], "quarto": "quarto1",
                                     "tipo": "temperatura", "lugar": "quarto", "ocorrido_em": "2026-12-03T20:15:00Z",
                                     "valor": 22.0}).get_json()
    assert api.delete(f"/sensores/{sensor['id_sensor']}").status_code == 204
    assert api.get(f"/leituras/{leitura['id_leitura']}").status_code == 404      # ON DELETE CASCADE


# ------------------------------------------------------------------------------------------------------ idosos

def test_admissao_confere_vaga_e_abre_estadia(api, ilpi):
    quarto = quarto_em(api, ilpi, capacidade=1)
    idoso = idoso_em(api, quarto)
    assert idoso["id_quarto"] == quarto["id_quarto"]
    (estadia,) = api.get(f"/idosos/{idoso['id_idoso']}/historico").get_json()
    assert (estadia["quarto"], estadia["data_saida"]) == ("quarto1", None)
    assert estadia["data_entrada"] == datetime.now(UTC).date().isoformat()

    cheio = api.post("/idosos", {"nome": "José", "data_nascimento": "1938-01-01", "id_quarto": quarto["id_quarto"]})
    assert (cheio.status_code, cheio.get_json()) == (409, {"erro": "quarto1 está cheio (1 de 1)"})
    sem_quarto = idoso_em(api)
    assert sem_quarto["id_quarto"] is None
    assert api.post("/idosos", {"nome": "X", "data_nascimento": "1940-02-30"}).status_code == 400


def test_put_idoso_nao_troca_de_quarto(api, ilpi):
    quarto, outro = quarto_em(api, ilpi, "quarto1"), quarto_em(api, ilpi, "quarto2")
    idoso = idoso_em(api, quarto)
    url = f"/idosos/{idoso['id_idoso']}"
    trocar = api.put(url, {"nome": "Maria", "data_nascimento": "1940-05-01", "id_quarto": outro["id_quarto"]})
    assert trocar.status_code == 409 and "transferencia" in trocar.get_json()["erro"]
    mesmo = api.put(url, {"nome": "Maria Silva", "data_nascimento": "1940-05-01", "id_quarto": quarto["id_quarto"]})
    assert mesmo.status_code == 200
    assert (mesmo.get_json()["nome"], mesmo.get_json()["id_quarto"]) == ("Maria Silva", quarto["id_quarto"])


def test_transferencia(api, ilpi):
    a, b, cheio = quarto_em(api, ilpi, "quarto_a"), quarto_em(api, ilpi, "quarto_b"), quarto_em(api, ilpi, "quarto_c")
    idoso_em(api, cheio, nome="Ocupante")
    idoso = idoso_em(api, a)
    url = f"/idosos/{idoso['id_idoso']}/transferencia"

    antes_da_entrada = api.post(url, {"id_quarto": b["id_quarto"], "data": "2000-01-01"})
    assert antes_da_entrada.status_code == 400
    assert api.post(url, {"id_quarto": cheio["id_quarto"]}).status_code == 409
    assert api.post(url, {"id_quarto": a["id_quarto"]}).status_code == 409          # já está nele
    assert api.post(url, {"id_quarto": 999999}).status_code == 400
    assert api.post("/idosos/999999/transferencia", {"id_quarto": b["id_quarto"]}).status_code == 404

    hoje = datetime.now(UTC).date()
    feita = api.post(url, {"id_quarto": b["id_quarto"], "data": hoje.isoformat()})
    assert feita.status_code == 200 and feita.get_json()["id_quarto"] == b["id_quarto"]
    estadias = api.get(f"/idosos/{idoso['id_idoso']}/historico").get_json()
    assert [(e["quarto"], e["data_saida"]) for e in estadias] == [("quarto_b", None), ("quarto_a", hoje.isoformat())]


def test_idosos_da_ilpi_busca_por_nome_e_exclusao(api, ilpi):
    quarto = quarto_em(api, ilpi, capacidade=2)
    marcador = uuid.uuid4().hex[:8]
    idoso = idoso_em(api, quarto, nome=f"Joana {marcador} Souza")
    pulseira = criar(api, "/pulseiras", {"id_pulseira": mac_novo(), "id_idoso": idoso["id_idoso"]})

    (linha,) = api.get(f"/ilpis/{ilpi['id_ilpi']}/idosos").get_json()
    assert (linha["id_idoso"], linha["quarto"], linha["id_pulseira"]) == \
           (idoso["id_idoso"], "quarto1", pulseira["id_pulseira"])
    encontrados = api.get(f"/idosos?nome={marcador.upper()}").get_json()   # parte do nome, sem caixa
    assert [i["id_idoso"] for i in encontrados] == [idoso["id_idoso"]]
    assert api.get("/ilpis/999999/idosos").status_code == 404

    assert api.delete(f"/idosos/{idoso['id_idoso']}").status_code == 204
    assert api.get(f"/pulseiras/{pulseira['id_pulseira']}").get_json()["id_idoso"] is None   # virou reserva
    assert api.get(f"/idosos/{idoso['id_idoso']}/historico").status_code == 404


# -------------------------------------------------------------------------------------------- pulseiras e cuidadores

def test_pulseiras(api, ilpi):
    idoso = idoso_em(api)
    mac = mac_novo()
    pulseira = criar(api, "/pulseiras", {"id_pulseira": mac})
    assert pulseira == {"id_pulseira": mac, "id_idoso": None}
    assert pulseira in api.get("/pulseiras?reserva=true").get_json()
    assert api.get("/pulseiras?reserva=sim").status_code == 400
    assert api.post("/pulseiras", {"id_pulseira": mac}).status_code == 409
    assert api.post("/pulseiras", {"id_pulseira": "A1B2C3"}).status_code == 400

    entregue = api.put(f"/pulseiras/{mac}", {"id_idoso": idoso["id_idoso"]}).get_json()
    assert entregue["id_idoso"] == idoso["id_idoso"]
    assert entregue not in api.get("/pulseiras?reserva=true").get_json()
    segunda = api.post("/pulseiras", {"id_pulseira": mac_novo(), "id_idoso": idoso["id_idoso"]})
    assert segunda.status_code == 409                                     # uma pulseira por idoso
    assert api.put(f"/pulseiras/{mac}", {"id_idoso": None}).get_json()["id_idoso"] is None
    assert api.delete(f"/pulseiras/{mac}").status_code == 204
    assert api.get(f"/pulseiras/{mac}").status_code == 404


def test_cuidadores(api, ilpi):
    telegram = str(uuid.uuid4().int)[:9]
    cuidador = criar(api, "/cuidadores", {"id_ilpi": ilpi["id_ilpi"], "nome": "Ana", "telegram_id": telegram})
    assert api.get(f"/cuidadores?id_ilpi={ilpi['id_ilpi']}").get_json() == [cuidador]
    assert api.post("/cuidadores", {"id_ilpi": ilpi["id_ilpi"], "nome": "Bia",
                                    "telegram_id": telegram}).status_code == 409
    assert api.post("/cuidadores", {"id_ilpi": 999999, "nome": "Bia"}).status_code == 400
    alterado = api.put(f"/cuidadores/{cuidador['id_cuidador']}", {"id_ilpi": ilpi["id_ilpi"], "nome": "Ana Lima"})
    assert (alterado.get_json()["nome"], alterado.get_json()["telegram_id"]) == ("Ana Lima", None)
    assert api.delete(f"/cuidadores/{cuidador['id_cuidador']}").status_code == 204


def test_datas_saem_no_formato_iso(api, ilpi):
    idoso = idoso_em(api)
    assert date.fromisoformat(idoso["data_nascimento"]) == date(1940, 5, 1)
