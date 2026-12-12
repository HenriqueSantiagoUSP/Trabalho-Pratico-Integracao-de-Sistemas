"""
Os requirements: o de cada aplicação (o que os contêineres instalam) e o requirements-dev.txt da raiz (o ambiente de
desenvolvimento para quem usa pip em vez do uv). Todos saem do uv.lock por `uv export` (docs/desenvolvimento.md).
Aqui se confere, sem precisar do uv, que as versões fixadas neles são as do uv.lock e que o de desenvolvimento tem
tudo o que as aplicações e os testes usam: com pip ou com uv, o ambiente é o mesmo.
"""

import re
import tomllib
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
DAS_APLICACOES = ["api/requirements.txt", "controlador/requirements.txt", "painel/requirements.txt"]
DE_DESENVOLVIMENTO = "requirements-dev.txt"
_FIXADO = re.compile(r"^([A-Za-z0-9._-]+)==([^\s;]+)")


def _nome(pacote: str) -> str:
    """Nome normalizado (PEP 503): psycopg_binary, Psycopg-Binary e psycopg.binary são o mesmo pacote."""
    return re.sub(r"[-_.]+", "-", pacote).lower()


def fixados(arquivo: str) -> dict[str, str]:
    """Pacote → versão, das linhas `pacote==versão` (com ou sem marcador de ambiente) do arquivo."""
    pacotes = {}
    for linha in (RAIZ / arquivo).read_text(encoding="utf-8").splitlines():
        achado = _FIXADO.match(linha)
        if achado:
            pacotes[_nome(achado.group(1))] = achado.group(2)
    return pacotes


def do_lock() -> dict[str, set[str]]:
    """Pacote → versões no uv.lock (um conjunto: o lock pode ter mais de uma versão de um pacote)."""
    lock = tomllib.loads((RAIZ / "uv.lock").read_text(encoding="utf-8"))
    versoes: dict[str, set[str]] = {}
    for pacote in lock["package"]:
        if "version" in pacote:
            versoes.setdefault(_nome(pacote["name"]), set()).add(pacote["version"])
    return versoes


@pytest.mark.parametrize("arquivo", [*DAS_APLICACOES, DE_DESENVOLVIMENTO])
def test_versoes_iguais_as_do_uv_lock(arquivo):
    lock = do_lock()
    pacotes = fixados(arquivo)
    assert pacotes, f"{arquivo} sem nenhum pacote fixado"
    fora = {nome: versao for nome, versao in pacotes.items() if versao not in lock.get(nome, set())}
    assert not fora, f"{arquivo} fora do uv.lock (regenere com uv export, docs/desenvolvimento.md): {fora}"


@pytest.mark.parametrize("arquivo", DAS_APLICACOES)
def test_o_de_desenvolvimento_tem_tudo_de_cada_aplicacao(arquivo):
    faltando = fixados(arquivo).keys() - fixados(DE_DESENVOLVIMENTO).keys()
    assert not faltando, f"{DE_DESENVOLVIMENTO} sem pacotes de {arquivo}: {sorted(faltando)}"


def test_o_de_desenvolvimento_tem_as_ferramentas():
    assert {"pytest", "ruff", "httpie"} <= fixados(DE_DESENVOLVIMENTO).keys()
