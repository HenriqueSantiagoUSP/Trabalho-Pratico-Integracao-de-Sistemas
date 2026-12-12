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

Contra a força bruta na chave, um IP que erra a chave LIMITE_FALHAS_CHAVE vezes em um minuto recebe 429 (com
Retry-After) até a falha mais antiga sair da janela (LimiteDeFalhas). Desligado com 0 ou vazio.
"""

import hashlib
import hmac
import logging
import math
import secrets
import threading
import time
from collections import deque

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


class LimiteDeFalhas:
    """
    Limite de tentativas com chave errada, por IP: depois de `maximo` respostas 401 em `janela` segundos, o IP recebe
    429 em toda rota com chave até a falha mais antiga sair da janela. O bloqueio vale mesmo para a chave certa:
    senão, quem tenta adivinhar a chave continuaria tentando e só esperaria a resposta deixar de ser 429.

    O contador fica na memória do processo. Cada worker do gunicorn tem o seu, então o limite efetivo chega a
    `maximo` × workers; com vários processos ou máquinas, ele iria para um armazenamento compartilhado (Redis, por
    exemplo). `relogio` existe para os testes.
    """

    LIMPAR_ACIMA_DE = 1000   # IPs guardados: passando disso, os que já saíram da janela são esquecidos

    def __init__(self, maximo: int, janela: float = 60.0, relogio=time.monotonic):
        self.maximo, self.janela, self.relogio = maximo, janela, relogio
        self._falhas: dict[str, deque[float]] = {}
        self._trava = threading.Lock()                 # o servidor de desenvolvimento do Flask usa threads

    def _recentes(self, ip: str) -> deque[float] | None:
        """As falhas do IP ainda dentro da janela (as antigas saem), ou None."""
        falhas = self._falhas.get(ip)
        if falhas is None:
            return None
        inicio = self.relogio() - self.janela
        while falhas and falhas[0] <= inicio:
            falhas.popleft()
        if not falhas:
            del self._falhas[ip]
            return None
        return falhas

    def espera(self, ip: str) -> int:
        """Segundos até o IP poder tentar de novo (0: não está bloqueado)."""
        with self._trava:
            falhas = self._recentes(ip)
            if falhas is None or len(falhas) < self.maximo:
                return 0
            return max(1, math.ceil(falhas[0] + self.janela - self.relogio()))

    def falhou(self, ip: str) -> bool:
        """Registra uma falha do IP. Devolve True se, com ela, o IP passou a ficar bloqueado."""
        with self._trava:
            if len(self._falhas) > self.LIMPAR_ACIMA_DE:
                for outro in list(self._falhas):
                    self._recentes(outro)
            falhas = self._recentes(ip) or self._falhas.setdefault(ip, deque())
            falhas.append(self.relogio())
            return len(falhas) == self.maximo


def registrar(app: Flask, chaves: dict[str, str], limite_falhas: int = 0) -> None:
    """
    `chaves`: papel → chave (as vazias são ignoradas). A de administração é obrigatória: sem ela a API não sobe,
    o que é melhor do que aceitar qualquer requisição. Chaves repetidas entre papéis também impedem a partida.
    `limite_falhas`: chaves erradas por minuto, por IP, antes do 429 (0: sem limite).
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
    limite = LimiteDeFalhas(limite_falhas) if limite_falhas > 0 else None
    app.extensions["limite_falhas"] = limite

    @app.before_request
    def verificar_chave():
        if request.endpoint in ROTAS_PUBLICAS:
            return None
        ip = request.remote_addr or "desconhecido"
        if limite is not None:
            segundos = limite.espera(ip)
            if segundos:
                return ({"erro": "muitas tentativas com chave de API inválida: tente de novo mais tarde"}, 429,
                        {"Retry-After": str(segundos)})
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
            if limite is not None and limite.falhou(ip):
                registro.warning("o IP %s errou a chave %d vezes em um minuto: 429 até a janela passar", ip,
                                 limite.maximo)
            return {"erro": "chave de API ausente ou inválida"}, 401
        if not permitido(papel, request.method, request.endpoint):
            return {"erro": f"a chave de {papel} não permite esta operação"}, 403
        g.papel = papel
        g.id_chave = dispositivo["id_chave"] if dispositivo else None
        g.id_quarto_chave = dispositivo["id_quarto"] if dispositivo else None
        return None
