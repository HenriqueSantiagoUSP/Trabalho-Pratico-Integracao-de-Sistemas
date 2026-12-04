"""Chave de API (docs/api.md, Autenticação). Testes no PC: nenhum destes precisa do banco."""

import pytest
from servidor import criar_app

ERRO_CHAVE = {"erro": "chave de API ausente ou inválida"}


def test_sem_chave_401(cliente_sem_banco):
    resposta = cliente_sem_banco.post("/leituras", json={})
    assert resposta.status_code == 401
    assert resposta.get_json() == ERRO_CHAVE


@pytest.mark.parametrize("trocar", [lambda c: "errada", lambda c: c + " ", lambda c: c.upper(), lambda c: ""])
def test_chave_errada_401(cliente_sem_banco, chave, trocar):
    resposta = cliente_sem_banco.post("/leituras", json={}, headers={"X-API-Key": trocar(chave)})
    assert resposta.status_code == 401
    assert resposta.get_json() == ERRO_CHAVE


def test_chave_certa_passa_para_a_rota(cliente_sem_banco, cabecalho):
    # corpo vazio: quem responde é a validação da rota (400), não a autenticação
    resposta = cliente_sem_banco.post("/leituras", json={}, headers=cabecalho)
    assert resposta.status_code == 400
    assert resposta.get_json() == {"erro": "campo obrigatório ausente: id_origem"}


def test_rota_inexistente_sem_chave_401_e_com_chave_404(cliente_sem_banco, cabecalho):
    assert cliente_sem_banco.get("/nada").status_code == 401          # sem chave, não revela quais rotas existem
    resposta = cliente_sem_banco.get("/nada", headers=cabecalho)
    assert resposta.status_code == 404
    assert resposta.get_json() == {"erro": "rota não encontrada"}


def test_metodo_nao_permitido_405_em_json(cliente_sem_banco, cabecalho):
    resposta = cliente_sem_banco.delete("/leituras/1", headers=cabecalho)
    assert resposta.status_code == 405
    assert resposta.get_json() == {"erro": "método não permitido nesta rota"}
    assert "GET" in resposta.headers["Allow"]


def test_saude_dispensa_chave_e_responde_503_sem_banco(cliente_sem_banco):
    resposta = cliente_sem_banco.get("/saude")
    assert resposta.status_code == 503
    assert resposta.get_json() == {"erro": "banco indisponível"}


def test_api_nao_sobe_sem_chave(conninfo_sem_banco):
    with pytest.raises(RuntimeError, match="API_KEY"):
        criar_app(api_key="", conninfo=conninfo_sem_banco)
