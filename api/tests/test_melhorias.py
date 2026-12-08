"""
O que a branch melhorias acrescentou à API, contra um PostgreSQL de verdade (integração; pulados sem
TESTE_DATABASE_URL), menos o fuso inválido, que é testado no PC:

- detalhe do alerta em JSONB; o hub só informa ativo, resolvido e cancelado;
- reconhecimento e atendimento por um cuidador, com auditoria (eventos), e o atendimento depois de o hub encerrar;
- filtro id_origem em GET /alertas;
- estado do hub e da pulseira;
- envio em lote;
- chaves de API por dispositivo, com revogação e a trava do quarto;
- o dia do histórico no fuso da ILPI; a retenção das leituras; a conferência do esquema.
"""

import uuid
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import psycopg
import pytest
from servidor import banco, criar_app
from servidor.dominio import MAXIMO_POR_LOTE


def instante(momento: datetime) -> str:
    return momento.strftime("%Y-%m-%dT%H:%M:%SZ")


def corpo_alerta(**campos) -> dict:
    return {"id_origem": f"m-{uuid.uuid4().hex[:8]}", "site": "butanta", "quarto": "quarto101", "tipo": "queda",
            "inicio": instante(datetime.now(UTC) - timedelta(minutes=20)), "id_pulseira": "a1b2c3",
            "detalhe": {"a2": 7.88, "prob": 0.97}} | campos


def corpo_leitura(quarto="quarto101", **campos) -> dict:
    return {"id_origem": str(uuid.uuid4()), "site": "butanta", "quarto": quarto, "tipo": "temperatura",
            "lugar": "quarto", "ocorrido_em": instante(datetime.now(UTC)), "valor": 22.5} | campos


@pytest.fixture(scope="module")
def ids(cliente, cabecalho):
    def get(url):
        return cliente.get(url, headers=cabecalho).get_json()

    ilpis = {i["site"]: i["id_ilpi"] for i in get("/ilpis")}
    quartos = {q["codigo"]: q["id_quarto"] for q in get(f"/quartos?id_ilpi={ilpis['butanta']}")}
    return {"ilpi": ilpis, "quarto": quartos}


@pytest.fixture
def cuidador(api, ids):
    """Um cuidador novo da ILPI butanta, só deste teste: o relatório de atendimentos conta exatamente o dele."""
    resposta = api.post("/cuidadores", {"id_ilpi": ids["ilpi"]["butanta"], "nome": f"Cuidador {uuid.uuid4().hex[:4]}"})
    assert resposta.status_code == 201
    return resposta.get_json()["id_cuidador"]


# ---------------------------------------------------------------------------------------- detalhe e estados do hub

def test_detalhe_em_jsonb(api):
    criado = api.post("/alertas", corpo_alerta())
    assert criado.status_code == 201 and criado.get_json()["detalhe"] == {"a2": 7.88, "prob": 0.97}
    texto = api.post("/alertas", corpo_alerta(detalhe="28,4 °C"))        # texto ainda é aceito
    assert texto.status_code == 201 and texto.get_json()["detalhe"] == "28,4 °C"
    lista = api.post("/alertas", corpo_alerta(detalhe=[1, 2]))
    assert lista.status_code == 400 and "objeto JSON" in lista.get_json()["erro"]


def test_o_hub_nao_informa_reconhecido(api):
    resposta = api.post("/alertas", corpo_alerta(estado="reconhecido"))
    assert resposta.status_code == 400


def test_filtro_id_origem(api):
    criado = api.post("/alertas", corpo_alerta()).get_json()
    achados = api.get(f"/alertas?id_origem={criado['id_origem']}").get_json()
    assert [a["id_alerta"] for a in achados] == [criado["id_alerta"]]
    assert api.get("/alertas?id_origem=nao-existe").get_json() == []


# ------------------------------------------------------------------------------- reconhecimento, atendimento, eventos

def test_atendimento_depois_de_o_hub_encerrar(api, cuidador):
    """O caso que motivou a mudança: antes, a resolução do cuidador dava 409 e o atendimento não contava."""
    corpo = corpo_alerta(tipo="banheiro_prolongado", id_origem=f"banheiro_prolongado-{uuid.uuid4().hex[:6]}",
                         id_pulseira=None, detalhe={"porta": "banheiro", "min": 40})
    criado = api.post("/alertas", corpo).get_json()
    url = f"/alertas/{criado['id_alerta']}"

    reconhecido = api.post(f"{url}/reconhecimento", {"id_cuidador": cuidador})
    assert reconhecido.status_code == 200
    dados = reconhecido.get_json()
    assert (dados["estado"], dados["id_cuidador"]) == ("reconhecido", cuidador) and dados["reconhecido_em"]
    assert api.post(f"{url}/reconhecimento", {"id_cuidador": cuidador}).status_code == 409

    reenvio = api.post("/alertas", corpo)                               # o hub reenvia o ativo: nada muda
    assert (reenvio.status_code, reenvio.get_json()["estado"]) == (200, "reconhecido")

    fim = instante(datetime.now(UTC))     # a condição acabou depois do reconhecimento (os eventos vão nessa ordem)
    encerrado = api.post("/alertas", corpo | {"estado": "resolvido", "fim": fim})
    assert encerrado.status_code == 200
    dados = encerrado.get_json()
    assert (dados["estado"], dados["fim"], dados["id_cuidador"], dados["atendido_em"]) == \
        ("resolvido", fim, cuidador, None)

    atendido = api.post(f"{url}/resolucao", {"id_cuidador": cuidador})
    assert atendido.status_code == 200
    dados = atendido.get_json()
    assert (dados["estado"], dados["fim"]) == ("resolvido", fim)        # o estado e o fim continuam os do hub
    assert dados["atendido_em"] >= fim
    assert api.post(f"{url}/resolucao", {"id_cuidador": cuidador}).get_json() == {"erro": "o alerta já foi atendido"}

    eventos = api.get(f"{url}/eventos").get_json()
    assert [(e["evento"], e["origem"]) for e in eventos] == [
        ("aberto", "hub"), ("reconhecido", "cuidador"), ("resolvido", "hub"), ("atendido", "cuidador")]
    assert eventos[1]["id_cuidador"] == cuidador and eventos[1]["cuidador"].startswith("Cuidador")

    (linha,) = [l for l in api.get("/relatorios/atendimentos").get_json() if l["id_cuidador"] == cuidador]
    assert linha["alertas"] == 1 and linha["minutos_em_media"] >= 19


def test_cuidador_resolve_alerta_reconhecido(api, cuidador):
    criado = api.post("/alertas", corpo_alerta()).get_json()
    url = f"/alertas/{criado['id_alerta']}"
    api.post(f"{url}/reconhecimento", {"id_cuidador": cuidador})
    (linha,) = [l for l in api.get("/relatorios/alertas-ativos").get_json() if l["id_alerta"] == criado["id_alerta"]]
    assert (linha["estado"], linha["cuidador"]) == ("reconhecido", api.get(f"/cuidadores/{cuidador}").get_json()["nome"])

    dados = api.post(f"{url}/resolucao", {"id_cuidador": cuidador}).get_json()
    assert dados["estado"] == "resolvido" and dados["fim"] == dados["atendido_em"]
    assert [e["evento"] for e in api.get(f"{url}/eventos").get_json()] == ["aberto", "reconhecido", "resolvido"]
    # o hub depois informa outro encerramento: recusado, como antes
    assert api.post("/alertas", {**corpo_alerta(id_origem=criado["id_origem"], inicio=criado["inicio"]),
                                 "estado": "cancelado", "fim": dados["fim"]}).status_code == 409


def test_alerta_que_chega_ja_encerrado_tem_dois_eventos(api):
    inicio = datetime.now(UTC) - timedelta(minutes=3)
    criado = api.post("/alertas", corpo_alerta(inicio=instante(inicio), estado="cancelado",
                                               fim=instante(inicio + timedelta(seconds=9)))).get_json()
    assert [e["evento"] for e in api.get(f"/alertas/{criado['id_alerta']}/eventos").get_json()] == \
        ["aberto", "cancelado"]
    assert api.get("/alertas/999999999/eventos").status_code == 404


# ----------------------------------------------------------------------------------------- estado dos dispositivos

def test_estado_do_hub(api):
    quando = datetime(2031, 1, 1, tzinfo=UTC)
    corpo = {"site": "butanta", "quarto": "quarto102", "estado": "online", "fw": "0.1.0", "ocorrido_em": instante(quando)}
    resposta = api.post("/estados/hub", corpo)
    assert resposta.status_code == 200
    assert {c: resposta.get_json()[c] for c in ("quarto", "estado", "fw")} == {"quarto": "quarto102", "estado": "online",
                                                                               "fw": "0.1.0"}
    antigo = api.post("/estados/hub", corpo | {"estado": "offline", "ocorrido_em": instante(quando - timedelta(hours=1))})
    assert antigo.get_json()["estado"] == "online"                      # chegou fora de ordem: ignorado
    assert api.post("/estados/hub", corpo | {"quarto": "quarto999"}).status_code == 400
    assert api.post("/estados/hub", corpo | {"estado": "dormindo"}).status_code == 400


def test_estado_da_pulseira(api):
    quando = datetime(2031, 1, 1, tzinfo=UTC)
    online = {"id_pulseira": "b2c3d4", "estado": "online", "bateria_mv": 3900, "rssi": -61, "atividade": 0.12,
              "ocorrido_em": instante(quando)}
    assert api.post("/estados/pulseira", online).status_code == 200
    offline = api.post("/estados/pulseira", {"id_pulseira": "b2c3d4", "estado": "offline",
                                             "ocorrido_em": instante(quando + timedelta(minutes=2))}).get_json()
    assert (offline["estado"], offline["bateria_mv"], offline["rssi"]) == ("offline", 3900, -61)   # ficam os últimos
    assert offline["quarto"] == "quarto101" and offline["idoso"]
    assert api.post("/estados/pulseira", online | {"rssi": 5}).status_code == 400
    assert api.post("/estados/pulseira", online | {"bateria_mv": 9000}).status_code == 400
    assert api.post("/estados/pulseira", online | {"atividade": -1}).status_code == 400
    assert api.post("/estados/pulseira", online | {"id_pulseira": "ffffff"}).status_code == 400

    estados = api.get("/estados").get_json()
    assert any(p["id_pulseira"] == "b2c3d4" and p["estado"] == "offline" for p in estados["pulseiras"])
    assert all(set(h) >= {"site", "quarto", "estado", "fw", "ocorrido_em"} for h in estados["hubs"])


# ---------------------------------------------------------------------------------------------------------- lote

def test_lote_de_leituras(api):
    boa = corpo_leitura()
    itens = [boa, boa, corpo_leitura(valor=200), "não é objeto", corpo_leitura(lugar="sotao"),
             corpo_leitura(tipo="porta", lugar="banheiro", valor=None, estado="aberta")]
    resposta = api.post("/leituras/lote", {"leituras": itens})
    assert resposta.status_code == 200
    resultados = resposta.get_json()["resultados"]
    assert [r["status"] for r in resultados] == [201, 200, 400, 400, 400, 201]
    assert resultados[0]["id_origem"] == boa["id_origem"] and resultados[0]["id_leitura"] == resultados[1]["id_leitura"]
    assert "faixa" in resultados[2]["erro"] and "sensor não cadastrado" in resultados[4]["erro"]
    assert resultados[3]["id_origem"] is None
    assert api.get(f"/leituras/{resultados[5]['id_leitura']}").get_json()["estado"] == "aberta"


@pytest.mark.parametrize("corpo", [{}, {"leituras": []}, {"leituras": "x"},
                                   {"leituras": [{}] * (MAXIMO_POR_LOTE + 1)}])
def test_lote_invalido(api, corpo):
    assert api.post("/leituras/lote", corpo).status_code == 400


# ------------------------------------------------------------------------------------------ chaves por dispositivo

def test_chave_de_dispositivo(cliente, api, ids):
    criada = api.post("/chaves", {"nome": "hub do quarto101", "papel": "controlador",
                                  "id_quarto": ids["quarto"]["quarto101"]})
    assert criada.status_code == 201 and criada.headers["Cache-Control"] == "no-store"
    dados = criada.get_json()
    chave = dados["chave"]
    assert chave.startswith("disp_") and len(chave) > 40 and dados["prefixo"] == chave[:12]
    assert (dados["papel"], dados["quarto"], dados["revogada_em"]) == ("controlador", "quarto101", None)
    listada = [c for c in api.get("/chaves").get_json() if c["id_chave"] == dados["id_chave"]]
    assert listada and "chave" not in listada[0] and "hash" not in listada[0]

    def com_a_chave(metodo, url, corpo=None, valor=chave):
        return cliente.open(url, method=metodo, json=corpo, headers={"X-API-Key": valor})

    assert com_a_chave("POST", "/leituras", corpo_leitura()).status_code == 201
    outro = com_a_chave("POST", "/leituras", corpo_leitura("quarto102"))
    assert (outro.status_code, outro.get_json()) == (403, {"erro": "a chave deste dispositivo não envia dados de "
                                                                  "outro quarto"})
    assert com_a_chave("POST", "/alertas", corpo_alerta(quarto="quarto102", id_pulseira=None)).status_code == 403
    assert com_a_chave("POST", "/estados/hub", {"site": "butanta", "quarto": "quarto102", "estado": "online",
                                                "ocorrido_em": instante(datetime.now(UTC))}).status_code == 403
    assert com_a_chave("POST", "/estados/pulseira", {"id_pulseira": "d4e5f6", "estado": "online",
                                                     "ocorrido_em": instante(datetime.now(UTC))}).status_code == 403
    lote = com_a_chave("POST", "/leituras/lote", {"leituras": [corpo_leitura(), corpo_leitura("quarto102")]})
    assert [r["status"] for r in lote.get_json()["resultados"]] == [201, 403]
    assert com_a_chave("GET", "/leituras").status_code == 403           # o papel de controlador só envia

    assert api.delete(f"/chaves/{dados['id_chave']}").status_code == 204
    assert com_a_chave("POST", "/leituras", corpo_leitura()).status_code == 401
    assert api.get(f"/chaves/{dados['id_chave']}").get_json()["revogada_em"] is not None
    assert api.delete("/chaves/999999999").status_code == 404
    assert com_a_chave("GET", "/leituras", valor="disp_" + "x" * 43).status_code == 401


def test_chave_de_consulta(cliente, api, ids):
    assert api.post("/chaves", {"nome": "painel", "papel": "consulta",
                                "id_quarto": ids["quarto"]["quarto101"]}).status_code == 400
    assert api.post("/chaves", {"nome": "hub", "papel": "controlador"}).status_code == 400
    assert api.post("/chaves", {"nome": "x", "papel": "administracao"}).status_code == 400
    chave = api.post("/chaves", {"nome": "painel", "papel": "consulta"}).get_json()["chave"]
    cabecalho = {"X-API-Key": chave}
    assert cliente.get("/alertas", headers=cabecalho).status_code == 200
    assert cliente.post("/ilpis", json={}, headers=cabecalho).status_code == 403
    assert cliente.get("/chaves", headers=cabecalho).status_code == 403   # nem a consulta vê as chaves


# ------------------------------------------------------------------------------------------ fuso, retenção, esquema

def test_fuso_invalido_nao_sobe(conninfo_sem_banco):
    with pytest.raises(RuntimeError, match="FUSO_HORARIO"):
        criar_app(api_key="chave-de-teste-comprida", conninfo=conninfo_sem_banco, fuso="Nao/Existe")


def test_ocupantes_pelo_dia_no_fuso_da_ilpi(api, conninfo_teste, chave):
    """Alerta às 22h30 de 7/12 em São Paulo (01h30 UTC de 8/12): quem entrou no quarto em 8/12 não estava lá."""
    ilpi = api.post("/ilpis", {"nome": "ILPI fuso", "site": f"fuso_{uuid.uuid4().hex[:6]}", "endereco": "Rua F, 1"})
    ilpi = ilpi.get_json()
    quarto = api.post("/quartos", {"id_ilpi": ilpi["id_ilpi"], "codigo": "quarto1", "capacidade": 2}).get_json()
    idoso = api.post("/idosos", {"nome": "Recém-chegada", "data_nascimento": "1940-01-01"}).get_json()
    assert api.post(f"/idosos/{idoso['id_idoso']}/transferencia",
                    {"id_quarto": quarto["id_quarto"], "data": "2026-12-08"}).status_code == 200
    alerta = api.post("/alertas", corpo_alerta(site=ilpi["site"], quarto="quarto1", id_pulseira=None,
                                               inicio="2026-12-08T01:30:00Z")).get_json()
    assert api.get(f"/alertas/{alerta['id_alerta']}/ocupantes").get_json() == []          # 7/12 em São Paulo

    app_utc = criar_app(api_key=chave, conninfo=conninfo_teste, fuso="UTC")
    try:
        em_utc = app_utc.test_client().get(f"/alertas/{alerta['id_alerta']}/ocupantes", headers={"X-API-Key": chave})
        assert [o["id_idoso"] for o in em_utc.get_json()] == [idoso["id_idoso"]]          # 8/12 em UTC
    finally:
        app_utc.extensions["pool"].close()


def test_entrada_no_quarto_usa_o_dia_do_fuso(conninfo_teste, chave, ids):
    fuso = "Etc/GMT-14"                    # UTC+14: quase sempre já é o dia seguinte ao de UTC
    app = criar_app(api_key=chave, conninfo=conninfo_teste, fuso=fuso)
    cliente = app.test_client()
    try:
        cabecalho = {"X-API-Key": chave}
        quarto = cliente.post("/quartos", json={"id_ilpi": ids["ilpi"]["butanta"],
                                                "codigo": f"q{uuid.uuid4().hex[:6]}"}, headers=cabecalho).get_json()
        idoso = cliente.post("/idosos", json={"nome": "Fuso", "data_nascimento": "1940-01-01",
                                              "id_quarto": quarto["id_quarto"]}, headers=cabecalho).get_json()
        (estadia,) = cliente.get(f"/idosos/{idoso['id_idoso']}/historico", headers=cabecalho).get_json()
        assert estadia["data_entrada"] == datetime.now(ZoneInfo(fuso)).date().isoformat()
    finally:
        app.extensions["pool"].close()


def test_retencao_das_leituras(api, conninfo_teste, chave, monkeypatch):
    antiga = api.post("/leituras", corpo_leitura(ocorrido_em="2001-01-01T00:00:00Z")).get_json()
    recente = api.post("/leituras", corpo_leitura()).get_json()

    def rodar(*argumentos):
        app = criar_app(api_key=chave, conninfo=conninfo_teste)   # o comando fecha o pool: um app só para ele
        return app.test_cli_runner().invoke(args=["expurgar", *argumentos])

    monkeypatch.setenv("RETENCAO_LEITURAS_DIAS", "")
    assert "desligada" in rodar().output
    monkeypatch.setenv("RETENCAO_LEITURAS_DIAS", "zero")
    assert rodar().exit_code != 0
    monkeypatch.setenv("RETENCAO_LEITURAS_DIAS", "3650")
    saida = rodar().output
    assert "retenção das leituras (3650 dias)" in saida
    assert api.get(f"/leituras/{antiga['id_leitura']}").status_code == 404
    assert api.get(f"/leituras/{recente['id_leitura']}").status_code == 200


def test_conferencia_do_esquema(conninfo_teste):
    with psycopg.connect(conninfo_teste) as con:
        assert banco.faltas_no_esquema(con) == []
    url = conninfo_teste
    schema = f"velho_{uuid.uuid4().hex[:6]}"
    with psycopg.connect(url, autocommit=True) as con:
        con.execute(f"CREATE SCHEMA {schema}")
        try:
            con.execute(f"SET search_path TO {schema}")
            con.execute("CREATE TABLE alerta (id_alerta int, detalhe text)")     # como num volume de antes
            faltas = banco.faltas_no_esquema(con)
        finally:
            con.execute(f"DROP SCHEMA {schema} CASCADE")
    assert "tabela chave_api" in faltas and "alerta.detalhe em JSONB" in faltas
