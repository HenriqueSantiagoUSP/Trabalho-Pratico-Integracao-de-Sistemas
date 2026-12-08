"""
Alertas do hub: a ingestão (POST /alertas), usada pelo controlador; a consulta (lista, um alerta, os eventos); o
reconhecimento e o atendimento por um cuidador; quem estava no quarto; a exclusão.

POST /alertas cria ou atualiza o alerta identificado por (site, quarto, id_origem): é assim que o hub informa um
alerta novo e, depois, o encerramento dele. O hub só conhece ativo, resolvido e cancelado; "reconhecido" (um
cuidador viu e está a caminho) é marcado pela API. O atendimento do cuidador fica à parte do estado (atendido_em),
para contar também quando a condição acabou antes de ele chegar. Cada mudança vira uma linha de alerta_evento
(auditoria). Regras em docs/api.md (Ingestão e Consulta de leituras e alertas).
"""

from datetime import UTC, datetime

from flask import Blueprint, current_app, request, url_for

from ..autenticacao import conferir_quarto_da_chave
from ..banco import conexao
from ..daos import AlertaDAO, CuidadorDAO, PulseiraDAO, QuartoDAO
from ..dominio import ESTADOS_ALERTA, ESTADOS_DO_HUB, ESTADOS_EM_ABERTO, TIPOS_ALERTA
from ..validacao import (
    ErroRequisicao,
    buscar_ou_404,
    campo,
    campo_detalhe,
    campo_instante,
    campo_mac,
    campo_opcao,
    inteiro_da_query,
    ler_json,
    limite_da_query,
    opcao_da_query,
    referencia,
)

bp = Blueprint("alertas", __name__)


def _agora() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def validar_alerta(dados: dict) -> dict:
    """Confere o corpo de POST /alertas e devolve os campos convertidos."""
    alerta = {
        "id_origem": campo(dados, "id_origem", str),
        "site": campo(dados, "site", str),
        "quarto": campo(dados, "quarto", str),
        "tipo": campo_opcao(dados, "tipo", TIPOS_ALERTA),
        "estado": campo_opcao(dados, "estado", ESTADOS_DO_HUB, obrigatorio=False) or "ativo",
        "inicio": campo_instante(dados, "inicio"),
        "fim": campo_instante(dados, "fim", obrigatorio=False),
        "id_pulseira": campo_mac(dados, "id_pulseira", obrigatorio=False),
        "detalhe": campo_detalhe(dados),
    }
    if alerta["estado"] == "ativo" and alerta["fim"] is not None:
        raise ErroRequisicao(400, "alerta ativo não tem fim")
    if alerta["estado"] != "ativo" and alerta["fim"] is None:
        raise ErroRequisicao(400, f"alerta {alerta['estado']} precisa do campo fim")
    if alerta["fim"] is not None and alerta["fim"] < alerta["inicio"]:
        raise ErroRequisicao(400, "fim antes do início")
    return alerta


@bp.post("/alertas")
def receber_alerta():
    alerta = validar_alerta(ler_json())
    with conexao() as con:
        id_quarto = QuartoDAO(con).id_por_chave(alerta["site"], alerta["quarto"])
        if id_quarto is None:
            raise ErroRequisicao(400, f"quarto não cadastrado: {alerta['site']}/{alerta['quarto']}")
        conferir_quarto_da_chave(id_quarto)
        if alerta["id_pulseira"] is not None and not PulseiraDAO(con).existe(alerta["id_pulseira"]):
            raise ErroRequisicao(400, f"pulseira não cadastrada: {alerta['id_pulseira']}")
        dao = AlertaDAO(con)

        atual = dao.travar_por_origem(id_quarto, alerta["id_origem"])
        if atual is None:
            id_idoso = dao.idoso_do_alerta(id_quarto, alerta["id_pulseira"])
            novo = dao.inserir(alerta, id_quarto, id_idoso)
            if novo is not None:
                dao.registrar_evento(novo, "aberto", "hub", alerta["inicio"])
                if alerta["estado"] != "ativo":       # chegou já encerrado (o hub juntou as duas mudanças)
                    dao.registrar_evento(novo, alerta["estado"], "hub", alerta["fim"])
                return dao.buscar(novo), 201, {"Location": url_for("alertas.buscar_alerta", id_alerta=novo)}
            atual = dao.travar_por_origem(id_quarto, alerta["id_origem"])   # gravado por outra requisição agora

        if (atual["tipo"], atual["inicio"]) != (alerta["tipo"], alerta["inicio"]):
            raise ErroRequisicao(409, f"o alerta {alerta['id_origem']} já existe com outro tipo ou início")
        em_aberto = atual["estado"] in ESTADOS_EM_ABERTO
        if alerta["estado"] == atual["estado"] or (alerta["estado"] == "ativo" and em_aberto):
            return dao.buscar(atual["id_alerta"]), 200      # reenvio (o reconhecimento é da API): nada muda
        if not em_aberto:
            raise ErroRequisicao(409, "alerta já encerrado")
        dao.encerrar(atual["id_alerta"], alerta["estado"], alerta["fim"], alerta["detalhe"])
        dao.registrar_evento(atual["id_alerta"], alerta["estado"], "hub", alerta["fim"])
        return dao.buscar(atual["id_alerta"]), 200


@bp.get("/alertas/<int:id_alerta>")
def buscar_alerta(id_alerta: int):
    with conexao() as con:
        return buscar_ou_404(AlertaDAO(con).buscar(id_alerta), id_alerta, "alerta")


@bp.get("/alertas")
def listar_alertas():
    """Os mais novos primeiro. Filtros: estado, id_quarto, tipo, id_origem, limite (padrão 100)."""
    filtros = {"estado": opcao_da_query("estado", ESTADOS_ALERTA), "id_quarto": inteiro_da_query("id_quarto"),
               "tipo": opcao_da_query("tipo", TIPOS_ALERTA), "id_origem": request.args.get("id_origem"),
               "limite": limite_da_query(padrao=100)}
    with conexao() as con:
        return AlertaDAO(con).listar(**filtros)


@bp.delete("/alertas/<int:id_alerta>")
def excluir_alerta(id_alerta: int):
    """Os eventos do alerta vão junto (CASCADE)."""
    with conexao() as con:
        if AlertaDAO(con).excluir(id_alerta) == 0:
            raise ErroRequisicao(404, f"alerta {id_alerta} não existe")
    return "", 204


def _cuidador_da_ilpi(con, dados: dict, alerta: dict) -> int:
    """O id_cuidador do corpo: 400 se não existir, 409 se for de outra ILPI."""
    id_cuidador = referencia(CuidadorDAO(con), dados, "id_cuidador")
    if CuidadorDAO(con).buscar(id_cuidador)["id_ilpi"] != alerta["id_ilpi"]:
        raise ErroRequisicao(409, "o cuidador é de outra ILPI")
    return id_cuidador


@bp.post("/alertas/<int:id_alerta>/reconhecimento")
def reconhecer_alerta(id_alerta: int):
    """Um cuidador da mesma ILPI viu o alerta e está a caminho: ativo → reconhecido (corpo: id_cuidador)."""
    dados = ler_json()
    with conexao() as con:
        dao = AlertaDAO(con)
        alerta = buscar_ou_404(dao.travar(id_alerta), id_alerta, "alerta")
        id_cuidador = _cuidador_da_ilpi(con, dados, alerta)
        if alerta["estado"] != "ativo":
            raise ErroRequisicao(409, f"o alerta está {alerta['estado']}: só um alerta ativo pode ser reconhecido")
        agora = _agora()
        dao.reconhecer(id_alerta, id_cuidador, agora)
        dao.registrar_evento(id_alerta, "reconhecido", "cuidador", agora, id_cuidador)
        return dao.buscar(id_alerta)


@bp.post("/alertas/<int:id_alerta>/resolucao")
def resolver_alerta(id_alerta: int):
    """
    Um cuidador da mesma ILPI atende o alerta (corpo: id_cuidador e, opcional, fim; sem fim, agora):
    - em aberto (ativo ou reconhecido): ele o encerra (resolvido), e o fim é o atendimento;
    - já encerrado pelo hub, sem atendimento: o atendimento é registrado, e o estado e o fim continuam os do hub;
    - já atendido: 409.
    """
    dados = ler_json()
    with conexao() as con:
        dao = AlertaDAO(con)
        alerta = buscar_ou_404(dao.travar(id_alerta), id_alerta, "alerta")
        id_cuidador = _cuidador_da_ilpi(con, dados, alerta)
        fim = campo_instante(dados, "fim", obrigatorio=False) or _agora()
        if alerta["atendido_em"] is not None:
            raise ErroRequisicao(409, "o alerta já foi atendido")
        if fim < alerta["inicio"]:
            raise ErroRequisicao(400, "fim antes do início do alerta")
        if alerta["estado"] in ESTADOS_EM_ABERTO:
            dao.resolver_pelo_cuidador(id_alerta, id_cuidador, fim)
            dao.registrar_evento(id_alerta, "resolvido", "cuidador", fim, id_cuidador)
        else:
            dao.registrar_atendimento(id_alerta, id_cuidador, fim)
            dao.registrar_evento(id_alerta, "atendido", "cuidador", fim, id_cuidador)
        return dao.buscar(id_alerta)


@bp.get("/alertas/<int:id_alerta>/eventos")
def eventos_do_alerta(id_alerta: int):
    """Auditoria: cada mudança do alerta (aberto, reconhecido, atendido, resolvido, cancelado), de quem e quando."""
    with conexao() as con:
        buscar_ou_404(AlertaDAO(con).buscar(id_alerta), id_alerta, "alerta")
        return AlertaDAO(con).eventos(id_alerta)


@bp.get("/alertas/<int:id_alerta>/ocupantes")
def ocupantes_do_alerta(id_alerta: int):
    """JOIN com o histórico: quem estava no quarto no dia (no fuso da ILPI) do início do alerta."""
    with conexao() as con:
        buscar_ou_404(AlertaDAO(con).buscar(id_alerta), id_alerta, "alerta")
        return AlertaDAO(con).ocupantes(id_alerta, current_app.config["FUSO_HORARIO"])
