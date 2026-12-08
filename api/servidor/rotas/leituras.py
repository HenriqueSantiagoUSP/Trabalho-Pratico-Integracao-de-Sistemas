"""
Leituras de sensores: a ingestão (POST /leituras, uma por requisição, e POST /leituras/lote, várias), usada pelo
controlador, e a consulta (lista com filtros e uma leitura).

A ingestão é idempotente pelo id_origem (UUID gerado no controlador): o reenvio de uma leitura já gravada devolve
200 com a leitura existente, sem duplicar (docs/api.md, Ingestão).
"""

from flask import Blueprint, g, url_for
from psycopg import errors

from ..autenticacao import conferir_quarto_da_chave
from ..banco import conexao
from ..daos import LeituraDAO, QuartoDAO, SensorDAO
from ..dominio import ESTADOS_POR_TIPO, MAXIMO_POR_LOTE, TEMPERATURA_MAXIMA, TEMPERATURA_MINIMA, TIPOS_SENSOR
from ..erros import erro_de_integridade
from ..validacao import (
    ErroRequisicao,
    buscar_ou_404,
    campo,
    campo_instante,
    campo_lista,
    campo_numero,
    campo_opcao,
    campo_uuid,
    instante_da_query,
    inteiro_da_query,
    ler_json,
    limite_da_query,
    opcao_da_query,
)

bp = Blueprint("leituras", __name__)


def validar_leitura(dados: dict) -> dict:
    """
    Confere o corpo de POST /leituras e devolve os campos convertidos. A temperatura traz `valor` (°C) e não traz
    `estado`; porta e presença trazem `estado` (da lista do tipo) e não trazem `valor`.
    """
    leitura = {
        "id_origem": campo_uuid(dados, "id_origem"),
        "site": campo(dados, "site", str),
        "quarto": campo(dados, "quarto", str),
        "tipo": campo_opcao(dados, "tipo", TIPOS_SENSOR),
        "lugar": campo(dados, "lugar", str),
        "ocorrido_em": campo_instante(dados, "ocorrido_em"),
    }
    if leitura["tipo"] == "temperatura":
        if dados.get("estado") is not None:
            raise ErroRequisicao(400, "leitura de temperatura não tem estado")
        valor = campo_numero(dados, "valor")
        if not TEMPERATURA_MINIMA <= valor <= TEMPERATURA_MAXIMA:
            raise ErroRequisicao(400, f"valor fora da faixa do sensor ({TEMPERATURA_MINIMA:g} a "
                                      f"{TEMPERATURA_MAXIMA:g} °C)")
        leitura.update(estado=None, valor=valor)
    else:
        if dados.get("valor") is not None:
            raise ErroRequisicao(400, f"leitura de {leitura['tipo']} não tem valor, só estado")
        leitura.update(estado=campo_opcao(dados, "estado", ESTADOS_POR_TIPO[leitura["tipo"]]), valor=None)
    return leitura


def gravar_leitura(con, leitura: dict) -> tuple[dict, int]:
    """
    Grava uma leitura já validada: (a leitura gravada, 201) ou, se o id_origem já existia, (a existente, 200).
    A chave de um controlador por dispositivo só grava leituras do próprio quarto (403).
    """
    id_quarto = QuartoDAO(con).id_por_chave(leitura["site"], leitura["quarto"])
    if id_quarto is not None:
        conferir_quarto_da_chave(id_quarto)
    dao = LeituraDAO(con)
    existente = dao.buscar_por_origem(leitura["id_origem"])
    if existente:
        if g.get("id_quarto_chave") is not None and                 (existente["site"], existente["quarto"]) != (leitura["site"], leitura["quarto"]):
            raise ErroRequisicao(403, "a chave deste dispositivo não envia dados de outro quarto")
        return existente, 200
    id_sensor = SensorDAO(con).id_por_chave(leitura["site"], leitura["quarto"], leitura["tipo"], leitura["lugar"])
    if id_sensor is None:
        chave = "/".join(leitura[c] for c in ("site", "quarto", "tipo", "lugar"))
        raise ErroRequisicao(400, f"sensor não cadastrado: {chave}")
    id_leitura = dao.inserir(leitura["id_origem"], id_sensor, leitura["ocorrido_em"], leitura["estado"],
                             leitura["valor"])
    if id_leitura is None:   # o mesmo id_origem foi gravado por outra requisição entre a busca e o INSERT
        return dao.buscar_por_origem(leitura["id_origem"]), 200
    return dao.buscar(id_leitura), 201


@bp.post("/leituras")
def receber_leitura():
    leitura = validar_leitura(ler_json())
    with conexao() as con:
        gravada, status = gravar_leitura(con, leitura)
    if status == 200:
        return gravada, 200
    return gravada, 201, {"Location": url_for("leituras.buscar_leitura", id_leitura=gravada["id_leitura"])}


@bp.post("/leituras/lote")
def receber_lote():
    """
    Várias leituras numa requisição (corpo: {"leituras": [...]}, até MAXIMO_POR_LOTE), cada uma com os campos de
    POST /leituras. Cada leitura é gravada num savepoint próprio: uma recusada não desfaz as outras. Resposta 200
    com o resultado de cada uma, na ordem do corpo: {"resultados": [{"id_origem", "status", "id_leitura"} ou
    {"id_origem", "status", "erro"}]}, com o mesmo status que ela teria sozinha (201, 200, 400, 403).
    """
    itens = campo_lista(ler_json(), "leituras", MAXIMO_POR_LOTE)
    resultados = []
    with conexao() as con:
        for item in itens:
            id_origem = item.get("id_origem") if isinstance(item, dict) else None
            resultado = {"id_origem": id_origem if isinstance(id_origem, str) else None}
            try:
                if not isinstance(item, dict):
                    raise ErroRequisicao(400, "cada leitura deve ser um objeto JSON")
                leitura = validar_leitura(item)
                with con.transaction():            # savepoint: o erro de uma leitura não desfaz as outras
                    gravada, status = gravar_leitura(con, leitura)
                resultado.update(status=status, id_leitura=gravada["id_leitura"])
            except ErroRequisicao as erro:
                resultado.update(status=erro.status, erro=erro.mensagem)
            except errors.IntegrityError as erro:
                status, mensagem = erro_de_integridade(erro)
                resultado.update(status=status, erro=mensagem)
            resultados.append(resultado)
    return {"resultados": resultados}


@bp.get("/leituras")
def listar_leituras():
    """As mais novas primeiro. Filtros: id_quarto, id_sensor, tipo, desde (instante), limite (padrão 100)."""
    filtros = {"id_quarto": inteiro_da_query("id_quarto"), "id_sensor": inteiro_da_query("id_sensor"),
               "tipo": opcao_da_query("tipo", TIPOS_SENSOR), "desde": instante_da_query("desde"),
               "limite": limite_da_query(padrao=100)}
    with conexao() as con:
        return LeituraDAO(con).listar(**filtros)


@bp.get("/leituras/<int:id_leitura>")
def buscar_leitura(id_leitura: int):
    with conexao() as con:
        return buscar_ou_404(LeituraDAO(con).buscar(id_leitura), id_leitura, "leitura")
