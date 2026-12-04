"""
Consultas, resolução de alertas, ocupantes e relatórios contra um PostgreSQL de verdade (integração; pulados sem
TESTE_DATABASE_URL). Usa o cadastro inicial: ILPI butanta (quarto101 com dois residentes, quarto102 com um) e
vila_sonia, cada uma com três cuidadores.
"""

import uuid
from datetime import UTC, datetime, timedelta

import pytest


def instante(momento: datetime) -> str:
    return momento.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture(scope="module")
def ids(cliente, cabecalho):
    """ids do cadastro inicial: ILPIs pelo site, quartos pelo código, um cuidador de cada ILPI."""
    def get(url):
        return cliente.get(url, headers=cabecalho).get_json()

    ilpis = {i["site"]: i["id_ilpi"] for i in get("/ilpis")}
    quartos = {q["codigo"]: q["id_quarto"] for q in get(f"/quartos?id_ilpi={ilpis['butanta']}")}
    # só as duas do cadastro inicial: os testes de cadastro criam outras ILPIs, sem cuidadores
    cuidadores = {site: get(f"/cuidadores?id_ilpi={ilpis[site]}")[0]["id_cuidador"]
                  for site in ("butanta", "vila_sonia")}
    return {"ilpi": ilpis, "quarto": quartos, "cuidador": cuidadores}


def leitura(api, quarto="quarto101", quando=None, **campos):
    corpo = {"id_origem": str(uuid.uuid4()), "site": "butanta", "quarto": quarto, "tipo": "temperatura",
             "lugar": "quarto", "ocorrido_em": instante(quando or datetime.now(UTC)), "valor": 22.5} | campos
    resposta = api.post("/leituras", {c: v for c, v in corpo.items() if v is not None})
    assert resposta.status_code == 201, resposta.get_json()
    return resposta.get_json()


def alerta(api, quarto="quarto101", quando=None, **campos):
    corpo = {"id_origem": f"teste-{uuid.uuid4().hex[:8]}", "site": "butanta", "quarto": quarto, "tipo": "queda",
             "inicio": instante(quando or datetime.now(UTC) - timedelta(minutes=10))} | campos
    resposta = api.post("/alertas", corpo)
    assert resposta.status_code == 201, resposta.get_json()
    return resposta.get_json()


# --------------------------------------------------------------------------------------------------- leituras

def test_lista_de_leituras_com_filtros(api, ids):
    base = datetime(2030, 1, 1, tzinfo=UTC)                # no futuro: as mais novas da lista são estas
    antiga = leitura(api, quando=base)
    nova = leitura(api, quando=base + timedelta(minutes=5))
    porta = leitura(api, quando=base + timedelta(minutes=1), tipo="porta", lugar="banheiro", valor=None,
                    estado="aberta")
    outro_quarto = leitura(api, "quarto102", quando=base + timedelta(minutes=2))

    recentes = api.get("/leituras?limite=4").get_json()
    assert [l["id_leitura"] for l in recentes] == [nova["id_leitura"], outro_quarto["id_leitura"],
                                                   porta["id_leitura"], antiga["id_leitura"]]
    do_quarto = api.get(f"/leituras?id_quarto={ids['quarto']['quarto101']}&tipo=temperatura&desde="
                        f"{instante(base)}").get_json()
    assert [l["id_leitura"] for l in do_quarto] == [nova["id_leitura"], antiga["id_leitura"]]
    assert api.get(f"/leituras?id_sensor={porta['id_sensor']}&limite=1").get_json() == [porta]

    for consulta in ("tipo=umidade", "limite=0", "limite=1001", "desde=ontem", "id_quarto=x"):
        assert api.get(f"/leituras?{consulta}").status_code == 400, consulta


def test_leituras_do_quarto(api, ids):
    leitura(api, "quarto102", quando=datetime(2030, 1, 2, tzinfo=UTC))
    linhas = api.get(f"/quartos/{ids['quarto']['quarto102']}/leituras?limite=3").get_json()
    assert 1 <= len(linhas) <= 3 and {l["quarto"] for l in linhas} == {"quarto102"}
    assert linhas == sorted(linhas, key=lambda l: l["ocorrido_em"], reverse=True)
    assert api.get("/quartos/999999/leituras").status_code == 404


# ---------------------------------------------------------------------------------------------------- alertas

def test_lista_de_alertas_com_filtros(api, ids):
    ativo = alerta(api, tipo="inatividade")
    encerrado = alerta(api, tipo="inatividade", estado="resolvido",
                       inicio=instante(datetime.now(UTC) - timedelta(hours=1)), fim=instante(datetime.now(UTC)))
    filtrados = api.get(f"/alertas?tipo=inatividade&estado=ativo&id_quarto={ids['quarto']['quarto101']}"
                        "&limite=1000").get_json()
    assert ativo in filtrados and encerrado not in filtrados
    assert all((a["tipo"], a["estado"]) == ("inatividade", "ativo") for a in filtrados)
    assert api.get("/alertas?estado=aberto").status_code == 400


def test_resolucao_por_cuidador(api, ids):
    criado = alerta(api)
    url = f"/alertas/{criado['id_alerta']}/resolucao"
    de_outra_ilpi = api.post(url, {"id_cuidador": ids["cuidador"]["vila_sonia"]})
    assert (de_outra_ilpi.status_code, de_outra_ilpi.get_json()) == (409, {"erro": "o cuidador é de outra ILPI"})
    assert api.post(url, {"id_cuidador": 999999}).status_code == 400
    assert api.post(url, {"id_cuidador": ids["cuidador"]["butanta"], "fim": "2000-01-01T00:00:00Z"}).status_code == 400
    assert api.post("/alertas/999999/resolucao", {"id_cuidador": ids["cuidador"]["butanta"]}).status_code == 404

    resolvido = api.post(url, {"id_cuidador": ids["cuidador"]["butanta"]})
    assert resolvido.status_code == 200
    dados = resolvido.get_json()
    assert (dados["estado"], dados["id_cuidador"]) == ("resolvido", ids["cuidador"]["butanta"])
    assert dados["fim"] >= dados["inicio"]
    de_novo = api.post(url, {"id_cuidador": ids["cuidador"]["butanta"]})
    assert (de_novo.status_code, de_novo.get_json()) == (409, {"erro": "o alerta já está resolvido"})

    # o hub, depois, informando o mesmo encerramento: nada muda
    reenvio = api.post("/alertas", {"id_origem": criado["id_origem"], "site": "butanta", "quarto": "quarto101",
                                    "tipo": "queda", "inicio": criado["inicio"], "estado": "resolvido",
                                    "fim": dados["fim"]})
    assert reenvio.status_code == 200 and reenvio.get_json()["id_cuidador"] == ids["cuidador"]["butanta"]


def test_ocupantes_do_alerta(api):
    hoje = alerta(api)
    nomes = [o["nome"] for o in api.get(f"/alertas/{hoje['id_alerta']}/ocupantes").get_json()]
    assert len(nomes) == 2 and nomes == sorted(nomes)                  # os dois residentes do quarto101
    antigo = alerta(api, quando=datetime(2020, 1, 1, tzinfo=UTC))      # antes de qualquer entrada
    assert api.get(f"/alertas/{antigo['id_alerta']}/ocupantes").get_json() == []
    assert api.get("/alertas/999999/ocupantes").status_code == 404


def test_excluir_alerta(api):
    criado = alerta(api)
    assert api.delete(f"/alertas/{criado['id_alerta']}").status_code == 204
    assert api.get(f"/alertas/{criado['id_alerta']}").status_code == 404
    assert api.delete(f"/alertas/{criado['id_alerta']}").status_code == 404


# ------------------------------------------------------------------------------------------------- relatórios

def test_relatorio_de_alertas_ativos(api):
    criado = alerta(api, tipo="banheiro_prolongado", quarto="quarto102")
    (linha,) = [l for l in api.get("/relatorios/alertas-ativos").get_json() if l["id_alerta"] == criado["id_alerta"]]
    assert (linha["ilpi"], linha["quarto"], linha["tipo"]) == ("ILPI Butantã", "quarto102", "banheiro_prolongado")
    assert linha["idoso"] is not None                                  # quarto102: um ocupante só
    assert isinstance(linha["minutos_aberto"], int) and linha["minutos_aberto"] >= 9


def test_relatorio_de_atendimentos(api, ids):
    criado = alerta(api, quando=datetime.now(UTC) - timedelta(minutes=30))
    api.post(f"/alertas/{criado['id_alerta']}/resolucao", {"id_cuidador": ids["cuidador"]["butanta"]})
    (linha,) = [l for l in api.get("/relatorios/atendimentos").get_json()
                if l["id_cuidador"] == ids["cuidador"]["butanta"]]
    assert linha["alertas"] >= 1 and linha["ilpi"] == "ILPI Butantã"
    assert isinstance(linha["minutos_em_media"], float) and linha["minutos_em_media"] > 0


def test_relatorio_de_temperatura(api):
    quando = datetime(2031, 1, 1, tzinfo=UTC)                          # a mais nova de todas
    leitura(api, "quarto102", quando=quando, valor=24.4)
    (linha,) = [l for l in api.get("/relatorios/temperatura").get_json()
                if (l["site"], l["quarto"]) == ("butanta", "quarto102")]
    assert (linha["ultima"], linha["ultima_em"]) == (24.4, instante(quando))
    assert linha["minima"] <= linha["media"] <= linha["maxima"] and linha["leituras"] >= 1
