"""
Tentativas de injeção de SQL (aula 6.1) contra a API, com um PostgreSQL de verdade (integração).

Todo valor vai ao banco como parâmetro, então o texto malicioso é só um texto: a busca não acha nada, o nome é
gravado como veio, e o banco continua inteiro.
"""

import uuid

ATAQUES = ["' OR '1'='1", "%' OR 1=1 --", "x'; DROP TABLE idoso; --", "\\'; SELECT pg_sleep(5); --"]


def test_busca_por_nome_nao_injeta(api):
    total = len(api.get("/idosos").get_json())
    for ataque in ATAQUES:
        resposta = api.get(f"/idosos?nome={ataque}")
        assert (resposta.status_code, resposta.get_json()) == (200, []), ataque
    assert len(api.get("/idosos").get_json()) == total                 # a tabela continua lá, inteira


def test_texto_malicioso_e_gravado_como_veio(api):
    nome = "Lar'); DROP TABLE ilpi; --"
    criada = api.post("/ilpis", {"nome": nome, "site": f"teste_{uuid.uuid4().hex[:8]}", "endereco": "Rua ' OR 1=1"})
    assert criada.status_code == 201
    assert (criada.get_json()["nome"], criada.get_json()["endereco"]) == (nome, "Rua ' OR 1=1")
    assert api.get(f"/ilpis/{criada.get_json()['id_ilpi']}").get_json()["nome"] == nome


def test_campos_com_formato_recusam_o_ataque(api):
    assert api.get("/leituras?tipo=temperatura' OR '1'='1").status_code == 400
    assert api.get("/leituras?id_quarto=1 OR 1=1").status_code == 400
    assert api.get("/alertas/1 OR 1=1").status_code == 404             # não casa com <int:id_alerta>
    assert api.post("/ilpis", {"nome": "X", "site": "a'; DROP TABLE ilpi; --", "endereco": "Y"}).status_code == 400
