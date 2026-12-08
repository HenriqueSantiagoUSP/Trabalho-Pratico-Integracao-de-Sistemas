"""
Estado do hub e da pulseira (online/offline, firmware, bateria, sinal, atividade), enviado pelo controlador como o
hub do projeto integrativo publica nos tópicos status e pulseira/<id>.

A API guarda só o último estado de cada dispositivo (o histórico fica no InfluxDB do projeto): um estado mais
antigo que o gravado, que chegou fora de ordem num reenvio, é ignorado, e a resposta traz o que está gravado.
"""

from flask import Blueprint, g

from ..autenticacao import conferir_quarto_da_chave
from ..banco import conexao
from ..daos import EstadoDAO, IdosoDAO, PulseiraDAO, QuartoDAO
from ..dominio import BATERIA_MAXIMA_MV, ESTADOS_DISPOSITIVO, RSSI_MAXIMO, RSSI_MINIMO
from ..validacao import (
    ErroRequisicao,
    campo,
    campo_instante,
    campo_inteiro_na_faixa,
    campo_mac,
    campo_numero,
    campo_opcao,
    ler_json,
)

bp = Blueprint("estados", __name__)


@bp.post("/estados/hub")
def receber_estado_hub():
    """O hub do quarto (site + quarto) está online ou offline (corpo: estado, ocorrido_em e, opcional, fw)."""
    dados = ler_json()
    site, quarto = campo(dados, "site", str), campo(dados, "quarto", str)
    estado = campo_opcao(dados, "estado", ESTADOS_DISPOSITIVO)
    fw = campo(dados, "fw", str, obrigatorio=False)
    ocorrido_em = campo_instante(dados, "ocorrido_em")
    with conexao() as con:
        id_quarto = QuartoDAO(con).id_por_chave(site, quarto)
        if id_quarto is None:
            raise ErroRequisicao(400, f"quarto não cadastrado: {site}/{quarto}")
        conferir_quarto_da_chave(id_quarto)
        dao = EstadoDAO(con)
        dao.gravar_hub(id_quarto, estado, fw, ocorrido_em)
        return dao.hub(id_quarto)


@bp.post("/estados/pulseira")
def receber_estado_pulseira():
    """
    Estado da pulseira (corpo: id_pulseira, estado, ocorrido_em e, no resumo de online, bateria_mv, rssi e
    atividade). Offline não traz os números: ficam os últimos conhecidos.
    """
    dados = ler_json()
    id_pulseira = campo_mac(dados, "id_pulseira")
    estado = campo_opcao(dados, "estado", ESTADOS_DISPOSITIVO)
    bateria_mv = campo_inteiro_na_faixa(dados, "bateria_mv", 0, BATERIA_MAXIMA_MV)
    rssi = campo_inteiro_na_faixa(dados, "rssi", RSSI_MINIMO, RSSI_MAXIMO)
    atividade = campo_numero(dados, "atividade", obrigatorio=False)
    if atividade is not None and atividade < 0:
        raise ErroRequisicao(400, "o campo atividade não pode ser negativo")
    ocorrido_em = campo_instante(dados, "ocorrido_em")
    with conexao() as con:
        pulseira = PulseiraDAO(con).buscar(id_pulseira)
        if pulseira is None:
            raise ErroRequisicao(400, f"pulseira não cadastrada: {id_pulseira}")
        if g.get("id_quarto_chave") is not None:      # chave de um hub: só a pulseira de quem mora no quarto
            dono = IdosoDAO(con).buscar(pulseira["id_idoso"]) if pulseira["id_idoso"] else None
            conferir_quarto_da_chave(dono["id_quarto"] if dono else -1)
        dao = EstadoDAO(con)
        dao.gravar_pulseira(id_pulseira, estado, bateria_mv, rssi, atividade, ocorrido_em)
        return dao.pulseira(id_pulseira)


@bp.get("/estados")
def listar_estados():
    """O último estado de cada hub e de cada pulseira, com o quarto e o idoso."""
    with conexao() as con:
        dao = EstadoDAO(con)
        return {"hubs": dao.hubs(), "pulseiras": dao.pulseiras()}
