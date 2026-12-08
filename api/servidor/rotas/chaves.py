"""
Chaves de API por dispositivo (só a chave de administração): criar, listar, ver e revogar.

A chave é gerada aqui e mostrada uma vez só, na resposta da criação; o banco guarda o SHA-256 dela e o começo
(prefixo), para reconhecê-la na lista. A de papel controlador fica presa a um quarto: só envia dados dele. Revogar
(DELETE) não apaga a linha, para a auditoria: preenche revogada_em, e a chave passa a receber 401.
"""

from flask import Blueprint, url_for

from ..autenticacao import nova_chave_de_dispositivo
from ..banco import conexao
from ..daos import ChaveDAO, QuartoDAO
from ..dominio import PAPEIS_DE_DISPOSITIVO
from ..validacao import ErroRequisicao, buscar_ou_404, campo, campo_opcao, ler_json, referencia

bp = Blueprint("chaves", __name__)


@bp.post("/chaves")
def criar_chave():
    """Corpo: nome, papel (controlador ou consulta) e, para o controlador, id_quarto."""
    dados = ler_json()
    nome = campo(dados, "nome", str)
    papel = campo_opcao(dados, "papel", PAPEIS_DE_DISPOSITIVO)
    with conexao() as con:
        id_quarto = referencia(QuartoDAO(con), dados, "id_quarto", obrigatorio=papel == "controlador")
        if papel == "consulta" and id_quarto is not None:
            raise ErroRequisicao(400, "só a chave de controlador fica presa a um quarto")
        chave, resumo, prefixo = nova_chave_de_dispositivo()
        dao = ChaveDAO(con)
        id_chave = dao.inserir(nome, papel, id_quarto, resumo, prefixo)
        corpo = dao.buscar(id_chave) | {"chave": chave}
    return corpo, 201, {"Location": url_for(".buscar_chave", id_chave=id_chave), "Cache-Control": "no-store"}


@bp.get("/chaves")
def listar_chaves():
    with conexao() as con:
        return ChaveDAO(con).listar()


@bp.get("/chaves/<int:id_chave>")
def buscar_chave(id_chave: int):
    with conexao() as con:
        return buscar_ou_404(ChaveDAO(con).buscar(id_chave), id_chave, "chave")


@bp.delete("/chaves/<int:id_chave>")
def revogar_chave(id_chave: int):
    with conexao() as con:
        if ChaveDAO(con).revogar(id_chave) == 0:
            raise ErroRequisicao(404, f"chave {id_chave} não existe")
    return "", 204
