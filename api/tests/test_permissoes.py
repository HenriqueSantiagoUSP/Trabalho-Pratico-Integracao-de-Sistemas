"""
Chave de API e papéis em todas as rotas (docs/api.md, Autenticação), com a lista de rotas tirada da própria
aplicação: uma rota nova entra na verificação sem ninguém precisar lembrar dela.

- Testes no PC: sem chave e com chave errada → 401; papel sem permissão → 403. Nenhum desses chega ao banco.
- Integração (com TESTE_DATABASE_URL): papel com permissão passa da autenticação (nem 401 nem 403, e nada de 5xx).
  Os ids das URLs não existem, para nenhum teste apagar ou mudar o cadastro dos outros.
"""

import logging
import re
from pathlib import Path

import pytest
from servidor import autenticacao, criar_app
from servidor.autenticacao import ADMINISTRACAO, CONSULTA, CONTROLADOR, permitido

CHAVES = {ADMINISTRACAO: "chave-de-administracao-para-teste", CONTROLADOR: "chave-do-controlador-para-teste",
          CONSULTA: "chave-de-consulta-para-teste"}


def rotas(app) -> list[tuple[str, str, str]]:
    """(método, URL de exemplo, endpoint) de cada rota da aplicação, com ids que não existem."""
    saida = []
    for regra in app.url_map.iter_rules():
        if regra.endpoint == "static":
            continue
        url = re.sub(r"<int:\w+>", "999999999", regra.rule)
        url = re.sub(r"<\w+>", "ffffff", url)
        for metodo in sorted(regra.methods - {"HEAD", "OPTIONS"}):
            saida.append((metodo, url, regra.endpoint))
    return saida


def pedir(cliente, metodo, url, chave=None):
    cabecalho = {"X-API-Key": chave} if chave is not None else {}
    return cliente.open(url, method=metodo, json={} if metodo in ("POST", "PUT") else None, headers=cabecalho)


@pytest.fixture(scope="module")
def app_papeis(conninfo_sem_banco):
    app = criar_app(chaves=CHAVES, conninfo=conninfo_sem_banco)
    yield app
    app.extensions["pool"].close(timeout=0.5)


# --------------------------------------------------------------------------------------------- testes no PC

def test_a_lista_de_rotas_cobre_a_api(app_papeis):
    lista = rotas(app_papeis)
    assert len(lista) >= 35
    assert ("POST", "/alertas/999999999/resolucao", "alertas.resolver_alerta") in lista
    assert autenticacao.ROTAS_PUBLICAS == {"saude.saude"}       # só o healthcheck dispensa a chave


def chaves_erradas():
    """Sem chave, vazia, outra, a certa em maiúsculas, um pedaço do começo dela e ela com um caractere a mais."""
    certa = CHAVES[ADMINISTRACAO]
    return [None, "", "errada", certa.upper(), certa[:8], certa[:-1], certa + "x", " " + certa]


def test_toda_rota_exige_chave(app_papeis):
    cliente = app_papeis.test_client()
    for metodo, url, endpoint in rotas(app_papeis):
        if endpoint in autenticacao.ROTAS_PUBLICAS:
            continue
        for chave in chaves_erradas():
            resposta = pedir(cliente, metodo, url, chave)
            assert resposta.status_code == 401, (metodo, url, chave)
            assert resposta.get_json() == {"erro": "chave de API ausente ou inválida"}


def test_comparacao_em_tempo_constante():
    """A chave é comparada só com hmac.compare_digest (aula 11.1), nunca com == ou startswith."""
    fonte = Path(autenticacao.__file__).read_text(encoding="utf-8")
    funcao = fonte[fonte.index("def verificar_chave"):]
    assert "hmac.compare_digest(recebida, esperada)" in funcao
    assert not re.search(r"recebida\s*(==|!=|in\b)|startswith|endswith", funcao)


def test_papel_sem_permissao_recebe_403(app_papeis):
    cliente = app_papeis.test_client()
    negadas = 0
    for metodo, url, endpoint in rotas(app_papeis):
        for papel in (CONTROLADOR, CONSULTA):
            if endpoint in autenticacao.ROTAS_PUBLICAS or permitido(papel, metodo, endpoint):
                continue
            resposta = pedir(cliente, metodo, url, CHAVES[papel])
            assert resposta.status_code == 403, (papel, metodo, url)
            assert resposta.get_json() == {"erro": f"a chave de {papel} não permite esta operação"}
            negadas += 1
    assert negadas >= 40


def test_matriz_de_permissoes(app_papeis):
    lista = rotas(app_papeis)
    do_controlador = {(m, e) for m, _, e in lista if permitido(CONTROLADOR, m, e)}
    assert do_controlador == {("POST", "leituras.receber_leitura"), ("POST", "leituras.receber_lote"),
                              ("POST", "alertas.receber_alerta"), ("POST", "estados.receber_estado_hub"),
                              ("POST", "estados.receber_estado_pulseira")}
    da_consulta = {(m, e) for m, _, e in lista if permitido(CONSULTA, m, e)}
    # todo GET, menos as chaves de dispositivo: só a administração as vê
    assert da_consulta == {(m, e) for m, _, e in lista if m == "GET" and not e.startswith("chaves.")}
    assert all(permitido(ADMINISTRACAO, m, e) for m, _, e in lista)


def test_rota_inexistente(app_papeis):
    cliente = app_papeis.test_client()
    assert pedir(cliente, "GET", "/nada", CHAVES[CONSULTA]).status_code == 404
    assert pedir(cliente, "GET", "/nada", CHAVES[CONTROLADOR]).status_code == 403


def test_chaves_repetidas_ou_sem_administracao_nao_sobem(conninfo_sem_banco):
    with pytest.raises(RuntimeError, match="diferentes"):
        criar_app(chaves={ADMINISTRACAO: "a" * 20, CONSULTA: "a" * 20}, conninfo=conninfo_sem_banco)
    with pytest.raises(RuntimeError, match="API_KEY"):
        criar_app(chaves={ADMINISTRACAO: "", CONTROLADOR: "b" * 20}, conninfo=conninfo_sem_banco)


def test_chave_curta_gera_aviso(conninfo_sem_banco, caplog):
    with caplog.at_level(logging.WARNING, logger="servidor.autenticacao"):
        app = criar_app(chaves={ADMINISTRACAO: "1234"}, conninfo=conninfo_sem_banco)
    app.extensions["pool"].close(timeout=0.5)
    assert "API_KEY" in caplog.text and "menos de 16" in caplog.text


def test_corpo_grande_demais_413(app_papeis):
    resposta = app_papeis.test_client().post("/leituras", data="x" * (65 * 1024), content_type="application/json",
                                              headers={"X-API-Key": CHAVES[CONTROLADOR]})
    assert (resposta.status_code, resposta.get_json()) == (413, {"erro": "corpo da requisição grande demais"})


def test_erro_inesperado_nao_mostra_detalhes(conninfo_sem_banco):
    app = criar_app(api_key="chave-de-teste-comprida", conninfo=conninfo_sem_banco)

    @app.get("/explode")
    def explode():
        raise RuntimeError("detalhe interno que não pode vazar")

    resposta = app.test_client().get("/explode", headers={"X-API-Key": "chave-de-teste-comprida"})
    app.extensions["pool"].close(timeout=0.5)
    assert (resposta.status_code, resposta.get_json()) == (500, {"erro": "erro interno"})


# --------------------------------------------------------------------------------------------- integração

@pytest.fixture(scope="module")
def cliente_papeis(conninfo_teste):
    app = criar_app(chaves=CHAVES, conninfo=conninfo_teste)
    yield app.test_client(), rotas(app)
    app.extensions["pool"].close()


def test_papel_com_permissao_passa_da_autenticacao(cliente_papeis):
    cliente, lista = cliente_papeis
    verificadas = 0
    for metodo, url, endpoint in lista:
        for papel in (ADMINISTRACAO, CONTROLADOR, CONSULTA):
            if not permitido(papel, metodo, endpoint):
                continue
            resposta = pedir(cliente, metodo, url, CHAVES[papel])
            assert resposta.status_code not in (401, 403), (papel, metodo, url, resposta.get_json())
            assert resposta.status_code < 500, (papel, metodo, url, resposta.get_json())
            verificadas += 1
    assert verificadas >= 60
