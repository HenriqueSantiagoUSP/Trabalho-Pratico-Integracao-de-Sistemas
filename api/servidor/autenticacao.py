"""
Chave de API obrigatória, com papéis (docs/api.md, Autenticação), no padrão da aula 11.1 (slides 28–33).

Toda requisição precisa do cabeçalho X-API-Key, exceto as rotas de ROTAS_PUBLICAS. A conferência é global, num
before_request, e compara em tempo constante (hmac.compare_digest), para o tempo de resposta não revelar quantos
caracteres da chave estão certos. Cada chave configurada tem um papel, e cada papel pode um conjunto de operações
(a matriz de permissões do slide 33):

| Papel        | Variável              | Pode                                                              |
|--------------|-----------------------|-------------------------------------------------------------------|
| administração| API_KEY (obrigatória) | tudo                                                              |
| controlador  | API_KEY_CONTROLADOR   | só enviar: POST /leituras, /leituras/lote, /alertas e /estados/…  |
| consulta     | API_KEY_CONSULTA      | só ler: GET em qualquer rota, menos a lista de chaves             |

Chave ausente ou desconhecida → 401. Chave conhecida, mas sem permissão para a operação → 403. As chaves de
controlador e de consulta do .env são opcionais: sem elas, só a de administração existe (e pode tudo).

Além das três do .env, a administração cria chaves por dispositivo (POST /chaves), com o papel de controlador
(presa a um quarto) ou de consulta, e as revoga (DELETE /chaves/<id>). Elas começam com PREFIXO_CHAVE_DISPOSITIVO,
e só essas vão ao banco: lá fica o SHA-256 da chave, nunca a chave. A de um controlador só envia dados do próprio
quarto (conferir_quarto_da_chave, chamada pelas rotas de envio).
"""

import hashlib
import hmac
import logging
import secrets

from flask import Flask, g, request

from .banco import conexao
from .daos import ChaveDAO
from .dominio import PREFIXO_CHAVE_DISPOSITIVO
from .validacao import ErroRequisicao

registro = logging.getLogger(__name__)

CABECALHO = "X-API-Key"
ROTAS_PUBLICAS = {"saude.saude"}   # endpoints (blueprint.função): só o healthcheck
TAMANHO_MINIMO_RECOMENDADO = 16

ADMINISTRACAO, CONTROLADOR, CONSULTA = "administracao", "controlador", "consulta"
VARIAVEIS = {ADMINISTRACAO: "API_KEY", CONTROLADOR: "API_KEY_CONTROLADOR", CONSULTA: "API_KEY_CONSULTA"}

# o que o controlador pode: as rotas de envio
_ENVIO = {("POST", "leituras.receber_leitura"), ("POST", "leituras.receber_lote"), ("POST", "alertas.receber_alerta"),
          ("POST", "estados.receber_estado_hub"), ("POST", "estados.receber_estado_pulseira")}
# leituras que nem a consulta pode: a lista de chaves é só da administração
_SO_ADMINISTRACAO = {"chaves.listar_chaves", "chaves.buscar_chave"}


def permitido(papel: str, metodo: str, endpoint: str | None) -> bool:
    """A matriz de permissões: o papel pode fazer `metodo` em `endpoint`?"""
    if papel == ADMINISTRACAO:
        return True
    if papel == CONTROLADOR:
        return (metodo, endpoint) in _ENVIO
    if papel == CONSULTA:
        return metodo in ("GET", "HEAD") and endpoint not in _SO_ADMINISTRACAO
    return False


def resumo(chave: str | bytes) -> str:
    """SHA-256 da chave, em hexadecimal: o que o banco guarda de uma chave de dispositivo."""
    return hashlib.sha256(chave.encode("utf-8") if isinstance(chave, str) else chave).hexdigest()


def nova_chave_de_dispositivo() -> tuple[str, str, str]:
    """(chave, resumo, prefixo) de uma chave nova: o prefixo de dispositivo + 32 bytes aleatórios."""
    chave = PREFIXO_CHAVE_DISPOSITIVO + secrets.token_urlsafe(32)
    return chave, resumo(chave), chave[:12]


def _chave_de_dispositivo(recebida: bytes) -> dict | None:
    """
    A chave de dispositivo válida (não revogada) com esse valor, ou None. Só uma chave com o prefixo de dispositivo
    vai ao banco: o prefixo é público, e o banco procura pelo SHA-256, não pela chave.
    """
    if not recebida.startswith(PREFIXO_CHAVE_DISPOSITIVO.encode("utf-8")):
        return None
    with conexao() as con:
        return ChaveDAO(con).valida(resumo(recebida))


def conferir_quarto_da_chave(id_quarto: int) -> None:
    """A chave de um controlador por dispositivo só envia dados do próprio quarto: 403 para outro."""
    restrito = g.get("id_quarto_chave")
    if restrito is not None and restrito != id_quarto:
        raise ErroRequisicao(403, "a chave deste dispositivo não envia dados de outro quarto")


def registrar(app: Flask, chaves: dict[str, str]) -> None:
    """
    `chaves`: papel → chave (as vazias são ignoradas). A de administração é obrigatória: sem ela a API não sobe,
    o que é melhor do que aceitar qualquer requisição. Chaves repetidas entre papéis também impedem a partida.
    """
    configuradas = {papel: chave for papel, chave in chaves.items() if chave}
    if ADMINISTRACAO not in configuradas:
        raise RuntimeError("a variável de ambiente API_KEY não está definida")
    if len(set(configuradas.values())) < len(configuradas):
        raise RuntimeError("as chaves de API dos papéis têm de ser diferentes entre si")
    for papel, chave in configuradas.items():
        if len(chave) < TAMANHO_MINIMO_RECOMENDADO:
            registro.warning("a chave do papel %s (%s) tem menos de %d caracteres: use uma chave longa e aleatória",
                             papel, VARIAVEIS[papel], TAMANHO_MINIMO_RECOMENDADO)
    esperadas = [(papel, chave.encode("utf-8")) for papel, chave in configuradas.items()]

    @app.before_request
    def verificar_chave():
        if request.endpoint in ROTAS_PUBLICAS:
            return None
        recebida = request.headers.get(CABECALHO, "").encode("utf-8")
        papel = None
        for nome, esperada in esperadas:              # compara com todas, sem parar na primeira
            if hmac.compare_digest(recebida, esperada):
                papel = nome
        dispositivo = None
        if papel is None:
            dispositivo = _chave_de_dispositivo(recebida)
            papel = dispositivo["papel"] if dispositivo else None
        if papel is None:
            return {"erro": "chave de API ausente ou inválida"}, 401
        if not permitido(papel, request.method, request.endpoint):
            return {"erro": f"a chave de {papel} não permite esta operação"}, 403
        g.papel = papel
        g.id_chave = dispositivo["id_chave"] if dispositivo else None
        g.id_quarto_chave = dispositivo["id_quarto"] if dispositivo else None
        return None
