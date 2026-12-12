"""
Limite de tentativas com chave errada (autenticacao.LimiteDeFalhas; docs/api.md, Autenticação). Testes no PC: nada
aqui chega ao banco. O relógio é trocado por um falso, para a janela passar sem esperar.
"""

import logging

import pytest
from servidor import criar_app
from servidor.autenticacao import ADMINISTRACAO, LimiteDeFalhas

CERTA = "chave-de-administracao-para-teste"
IP_A, IP_B = "10.0.0.1", "10.0.0.2"


class Relogio:
    def __init__(self):
        self.agora = 1000.0

    def __call__(self):
        return self.agora


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def app_limitado(conninfo_sem_banco, relogio):
    app = criar_app(chaves={ADMINISTRACAO: CERTA}, conninfo=conninfo_sem_banco, limite_falhas=3)
    app.extensions["limite_falhas"].relogio = relogio
    yield app
    app.extensions["pool"].close(timeout=0.5)


def pedir(app, chave, ip=IP_A, url="/"):
    cabecalho = {"X-API-Key": chave} if chave is not None else {}
    return app.test_client().get(url, headers=cabecalho, environ_base={"REMOTE_ADDR": ip})


# ------------------------------------------------------------------------------------------- a classe sozinha

def test_bloqueia_na_falha_de_numero_maximo_e_libera_quando_a_janela_passa(relogio):
    limite = LimiteDeFalhas(3, janela=60, relogio=relogio)
    assert limite.falhou(IP_A) is False
    relogio.agora += 10
    assert limite.falhou(IP_A) is False
    assert limite.espera(IP_A) == 0
    assert limite.falhou(IP_A) is True                 # a terceira bloqueia
    assert limite.espera(IP_A) == 50                   # a primeira sai da janela em 60 - 10 s
    relogio.agora += 50
    assert limite.espera(IP_A) == 0                    # saiu a primeira: duas na janela, abaixo do limite


def test_cada_ip_tem_a_sua_contagem(relogio):
    limite = LimiteDeFalhas(2, relogio=relogio)
    limite.falhou(IP_A)
    limite.falhou(IP_A)
    assert limite.espera(IP_A) > 0
    assert limite.espera(IP_B) == 0


def test_ips_antigos_sao_esquecidos(relogio):
    limite = LimiteDeFalhas(5, relogio=relogio)
    for numero in range(LimiteDeFalhas.LIMPAR_ACIMA_DE + 1):
        limite.falhou(f"10.1.{numero // 256}.{numero % 256}")
    relogio.agora += 61
    limite.falhou(IP_A)                                # passou do tamanho: os que saíram da janela vão embora
    assert set(limite._falhas) == {IP_A}


# ---------------------------------------------------------------------------------------------- pela API

def test_429_depois_do_limite_com_retry_after(app_limitado):
    for _ in range(3):
        assert pedir(app_limitado, "errada").status_code == 401
    resposta = pedir(app_limitado, "errada")
    assert resposta.status_code == 429
    assert resposta.get_json() == {"erro": "muitas tentativas com chave de API inválida: tente de novo mais tarde"}
    assert resposta.headers["Retry-After"] == "60"


def test_sem_chave_tambem_conta(app_limitado):
    for _ in range(3):
        assert pedir(app_limitado, None).status_code == 401
    assert pedir(app_limitado, None).status_code == 429


def test_bloqueado_nem_a_chave_certa_entra(app_limitado):
    """Senão, a força bruta seguiria: bastaria esperar a resposta deixar de ser 429."""
    assert pedir(app_limitado, CERTA).status_code == 200
    for _ in range(3):
        pedir(app_limitado, "errada")
    assert pedir(app_limitado, CERTA).status_code == 429


def test_outro_ip_nao_e_afetado(app_limitado):
    for _ in range(3):
        pedir(app_limitado, "errada", IP_A)
    assert pedir(app_limitado, "errada", IP_A).status_code == 429
    assert pedir(app_limitado, "errada", IP_B).status_code == 401
    assert pedir(app_limitado, CERTA, IP_B).status_code == 200


def test_libera_quando_a_janela_passa(app_limitado, relogio):
    for _ in range(3):
        pedir(app_limitado, "errada")
    assert pedir(app_limitado, CERTA).status_code == 429
    relogio.agora += 60
    assert pedir(app_limitado, CERTA).status_code == 200


def test_o_healthcheck_nao_e_limitado(app_limitado):
    for _ in range(3):
        pedir(app_limitado, "errada")
    assert pedir(app_limitado, None, url="/saude").status_code == 503   # sem banco: 503, mas nunca 429


def test_avisa_no_log_uma_vez_por_bloqueio(app_limitado, caplog):
    with caplog.at_level(logging.WARNING, logger="servidor.autenticacao"):
        for _ in range(5):
            pedir(app_limitado, "errada")
    avisos = [r.getMessage() for r in caplog.records if "errou a chave" in r.getMessage()]
    assert avisos == [f"o IP {IP_A} errou a chave 3 vezes em um minuto: 429 até a janela passar"]


# ------------------------------------------------------------------------------------------- configuração

def test_sem_limite_por_padrao(conninfo_sem_banco, monkeypatch):
    monkeypatch.delenv("LIMITE_FALHAS_CHAVE", raising=False)
    app = criar_app(chaves={ADMINISTRACAO: CERTA}, conninfo=conninfo_sem_banco)
    try:
        assert app.extensions["limite_falhas"] is None
        assert all(pedir(app, "errada").status_code == 401 for _ in range(50))
    finally:
        app.extensions["pool"].close(timeout=0.5)


def test_limite_pela_variavel_de_ambiente(conninfo_sem_banco, monkeypatch):
    monkeypatch.setenv("LIMITE_FALHAS_CHAVE", "7")
    app = criar_app(chaves={ADMINISTRACAO: CERTA}, conninfo=conninfo_sem_banco)
    try:
        assert app.extensions["limite_falhas"].maximo == 7
    finally:
        app.extensions["pool"].close(timeout=0.5)


@pytest.mark.parametrize("valor", ["vinte", "-1", "2.5", "²"])
def test_variavel_invalida_nao_sobe(conninfo_sem_banco, monkeypatch, valor):
    monkeypatch.setenv("LIMITE_FALHAS_CHAVE", valor)
    with pytest.raises(RuntimeError, match="LIMITE_FALHAS_CHAVE"):
        criar_app(chaves={ADMINISTRACAO: CERTA}, conninfo=conninfo_sem_banco)
