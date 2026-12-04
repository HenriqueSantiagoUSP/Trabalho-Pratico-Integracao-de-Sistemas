"""
Leitura e validação do que chega na requisição (corpo JSON e parâmetros da URL).

Porte do validacao.py da tarefa python sql. Todo problema vira um ErroRequisicao, que o tratador registrado em
erros.py transforma numa resposta {"erro": "..."} com o código HTTP certo. Mudanças em relação à tarefa: instantes
em ISO 8601 com fuso (docs/api.md) e os campos de número, UUID e lista de opções.
"""

import uuid
from datetime import UTC, date, datetime

from flask import request

_NOMES_TIPO = {str: "um texto", int: "um número inteiro"}


class ErroRequisicao(Exception):
    """Erro que vira resposta JSON: status HTTP (400, 404, 409...) e mensagem."""

    def __init__(self, status: int, mensagem: str):
        super().__init__(mensagem)
        self.status = status
        self.mensagem = mensagem


def ler_json() -> dict:
    """O corpo da requisição como dicionário. 400 se não vier um objeto JSON."""
    dados = request.get_json(silent=True)   # silent: JSON malformado vira None em vez de exceção
    if not isinstance(dados, dict):
        raise ErroRequisicao(400, "o corpo deve ser um objeto JSON (Content-Type: application/json)")
    return dados


def campo(dados: dict, nome: str, tipo: type, obrigatorio: bool = True):
    """
    Valor do campo `nome`, conferindo o tipo (type(x) is int recusa true/false, que em Python são int).
    Campo opcional ausente ou null devolve None.
    """
    valor = dados.get(nome)
    if valor is None:
        if obrigatorio:
            raise ErroRequisicao(400, f"campo obrigatório ausente: {nome}")
        return None
    if type(valor) is not tipo:
        raise ErroRequisicao(400, f"o campo {nome} deve ser {_NOMES_TIPO[tipo]}")
    if tipo is str and not valor.strip():
        raise ErroRequisicao(400, f"o campo {nome} não pode ser vazio")
    return valor


def campo_numero(dados: dict, nome: str, obrigatorio: bool = True) -> float | None:
    """Número JSON (inteiro ou com casas decimais; true/false não) → float."""
    valor = dados.get(nome)
    if valor is None:
        if obrigatorio:
            raise ErroRequisicao(400, f"campo obrigatório ausente: {nome}")
        return None
    if type(valor) not in (int, float):
        raise ErroRequisicao(400, f"o campo {nome} deve ser um número")
    return float(valor)


def campo_opcao(dados: dict, nome: str, opcoes, obrigatorio: bool = True) -> str | None:
    """Texto que tem de ser um dos valores de `opcoes`."""
    valor = campo(dados, nome, str, obrigatorio)
    if valor is not None and valor not in opcoes:
        raise ErroRequisicao(400, f"o campo {nome} deve ser um de: {', '.join(opcoes)}")
    return valor


def campo_uuid(dados: dict, nome: str, obrigatorio: bool = True) -> uuid.UUID | None:
    texto = campo(dados, nome, str, obrigatorio)
    if texto is None:
        return None
    try:
        return uuid.UUID(texto)
    except ValueError:
        raise ErroRequisicao(400, f"o campo {nome} deve ser um UUID") from None


def texto_para_instante(texto: str) -> datetime:
    """
    Instante ISO 8601 com fuso ('2026-12-03T20:15:00Z' ou '...-03:00') → datetime em UTC.
    ValueError se o formato for outro ou faltar o fuso.
    """
    instante = datetime.fromisoformat(texto)
    if instante.tzinfo is None:
        raise ValueError("instante sem fuso")
    return instante.astimezone(UTC)


def campo_instante(dados: dict, nome: str, obrigatorio: bool = True) -> datetime | None:
    texto = campo(dados, nome, str, obrigatorio)
    if texto is None:
        return None
    try:
        return texto_para_instante(texto)
    except ValueError:
        raise ErroRequisicao(400, f"o campo {nome} deve ser um instante ISO 8601 com fuso, "
                                  "ex.: 2026-12-03T20:15:00Z") from None


def campo_data(dados: dict, nome: str, obrigatorio: bool = True) -> date | None:
    """Data no formato 'AAAA-MM-DD' → date."""
    texto = campo(dados, nome, str, obrigatorio)
    if texto is None:
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise ErroRequisicao(400, f"o campo {nome} deve ser uma data 'AAAA-MM-DD'") from None


def inteiro_da_query(nome: str, padrao: int | None = None) -> int | None:
    """Parâmetro inteiro da URL (?nome=10). 400 se não for um inteiro."""
    texto = request.args.get(nome)
    if texto is None:
        return padrao
    try:
        return int(texto)
    except ValueError:
        raise ErroRequisicao(400, f"o parâmetro {nome} deve ser um número inteiro") from None


def buscar_ou_404(objeto, identificador, recurso: str):
    """O registro buscado, ou 404 se ele não existir (o recurso da URL)."""
    if objeto is None:
        raise ErroRequisicao(404, f"{recurso} {identificador} não existe")
    return objeto
