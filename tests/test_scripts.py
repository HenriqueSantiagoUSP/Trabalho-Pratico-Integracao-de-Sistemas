"""Scripts auxiliares da raiz: o .env que o subir.py cria quando ele falta. Testes no PC."""

import importlib.util
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def carregar(nome: str):
    especificacao = importlib.util.spec_from_file_location(nome, RAIZ / f"{nome}.py")
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


def test_subir_cria_env_completo_com_segredos_aleatorios(tmp_path):
    subir = carregar("subir")
    shutil.copy(RAIZ / ".env-example", tmp_path / ".env-example")
    env = dict(linha.split("=", 1) for linha in subir.criar_env(tmp_path).read_text(encoding="utf-8").splitlines())

    nomes = [linha[:-1] for linha in (RAIZ / ".env-example").read_text(encoding="utf-8").splitlines()]
    assert list(env) == nomes                                        # todas as variáveis, na mesma ordem
    segredos = [env[nome] for nome in subir.ALEATORIOS]
    assert all(len(valor) >= 32 for valor in segredos)
    assert len(set(segredos)) == len(segredos)                       # chaves diferentes entre si (a API exige)
    assert (env["POSTGRES_DB"], env["POSTGRES_USER"]) == ("ilpi", "ilpi")
    assert env["INTERVALO"] == "" and env["HISTORICO_HORAS"] == ""   # opcionais: valem os padrões

    outro = dict(linha.split("=", 1) for linha in subir.criar_env(tmp_path).read_text(encoding="utf-8").splitlines())
    assert outro["API_KEY"] != env["API_KEY"]                        # aleatório a cada criação
