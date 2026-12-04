"""
Chave de API obrigatória (docs/api.md, Autenticação), no padrão da aula 11.1 (slides 28–33).

Toda requisição precisa do cabeçalho X-API-Key igual à variável de ambiente API_KEY. A conferência é global,
num before_request, e compara em tempo constante (hmac.compare_digest), para o tempo de resposta não revelar
quantos caracteres da chave estão certos. Só as rotas de ROTAS_PUBLICAS dispensam a chave.
"""

import hmac

from flask import Flask, request

CABECALHO = "X-API-Key"
ROTAS_PUBLICAS = {"saude.saude"}   # endpoints (blueprint.função): só o healthcheck


def registrar(app: Flask, chave: str) -> None:
    if not chave:
        # sem chave definida, a API não sobe: melhor do que aceitar qualquer requisição
        raise RuntimeError("a variável de ambiente API_KEY não está definida")
    esperada = chave.encode("utf-8")

    @app.before_request
    def verificar_chave():
        if request.endpoint in ROTAS_PUBLICAS:
            return None
        recebida = request.headers.get(CABECALHO, "").encode("utf-8")
        if not hmac.compare_digest(recebida, esperada):
            return {"erro": "chave de API ausente ou inválida"}, 401
        return None
