"""
Conferências de segurança do repositório inteiro (testes no PC, sem Docker nem banco):

- SQL: nenhum comando montado com f-string, .format, % ou concatenação com algo que não seja constante, a não ser
  os da lista de permitidos (nomes de tabela vindos de uma lista fixa, como na aula 6.1). Os valores vão sempre
  como parâmetros.
- .env-example: só os nomes das variáveis, com valor em branco (enunciado §3), e todas as que o Compose usa.
- .env fora do git.
- Portas publicadas só em 127.0.0.1; contêineres da API e do controlador sem root.
"""

import ast
import re
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
CODIGO = [*sorted((RAIZ / "api" / "servidor").rglob("*.py")), *sorted((RAIZ / "controlador" / "hub").rglob("*.py"))]
METODOS_SQL = {"execute", "executemany", "executescript"}

# SQL com texto montado que é permitido: o nome da tabela vem de banco_local._TABELAS (lista fixa) e é conferido
# antes; os valores continuam como parâmetros
PERMITIDOS = {("controlador/hub/banco_local.py", "registrar_resultado"), ("controlador/hub/banco_local.py", "contagem")}

_CONSTANTE = re.compile(r"_?[A-Z][A-Z0-9_]*")


def _so_constantes(no: ast.AST) -> bool:
    """Texto feito só de literais e de constantes (NOMES_EM_MAIUSCULAS, como self._SELECT): nada vindo de fora."""
    if isinstance(no, ast.Constant):
        return isinstance(no.value, str)
    if isinstance(no, ast.Attribute):
        return bool(_CONSTANTE.fullmatch(no.attr))
    if isinstance(no, ast.Name):
        return bool(_CONSTANTE.fullmatch(no.id))
    return (isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add)
            and _so_constantes(no.left) and _so_constantes(no.right))


def _texto_montado(no: ast.AST) -> bool:
    """f-string, "…".format(…), "…" % … ou concatenação com algo que não é constante."""
    if isinstance(no, ast.JoinedStr):
        return True
    if isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute) and no.func.attr == "format":
        return True
    return isinstance(no, ast.BinOp) and isinstance(no.op, (ast.Mod, ast.Add)) and not _so_constantes(no)


def comandos_sql_montados(arquivos=None, raiz=RAIZ) -> set[tuple[str, str]]:
    """(arquivo, função) de cada execute cujo comando é texto montado."""
    achados = set()
    for arquivo in arquivos if arquivos is not None else CODIGO:
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        for funcao in (n for n in ast.walk(arvore) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
            for chamada in (n for n in ast.walk(funcao) if isinstance(n, ast.Call)):
                if (isinstance(chamada.func, ast.Attribute) and chamada.func.attr in METODOS_SQL
                        and chamada.args and _texto_montado(chamada.args[0])):
                    achados.add((arquivo.relative_to(raiz).as_posix(), funcao.name))
    return achados


def test_sql_so_com_parametros():
    assert comandos_sql_montados() == PERMITIDOS


FALSO = '''
SELECT = "SELECT * FROM idoso"

def com_fstring(con, nome):
    con.execute(f"SELECT * FROM idoso WHERE nome = '{nome}'")

def com_format(con, nome):
    con.execute("SELECT * FROM idoso WHERE nome = '{}'".format(nome))

def com_concatenacao(con, nome):
    con.execute("SELECT * FROM idoso WHERE nome = '" + nome + "'")

def com_percentual(con, nome):
    con.execute("SELECT * FROM idoso WHERE nome = '%s'" % nome)

def seguro(con, nome):
    con.execute(SELECT + " WHERE nome = %s", (nome,))
'''


def test_a_verificacao_de_sql_pega_um_comando_montado(tmp_path):
    """Erros plantados: cada forma de montar o comando com um valor de fora tem de aparecer; a segura, não."""
    falso = tmp_path / "falso.py"
    falso.write_text(FALSO, encoding="utf-8")
    assert comandos_sql_montados([falso], tmp_path) == {
        ("falso.py", "com_fstring"), ("falso.py", "com_format"), ("falso.py", "com_concatenacao"),
        ("falso.py", "com_percentual"),
    }


def test_env_example_so_com_nomes_e_completo():
    linhas = (RAIZ / ".env-example").read_text(encoding="utf-8").splitlines()
    assert linhas and all(re.fullmatch(r"[A-Z][A-Z0-9_]*=", linha) for linha in linhas), linhas
    nomes = {linha[:-1] for linha in linhas}
    usadas = set(re.findall(r"\$\{([A-Z][A-Z0-9_]*)", (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")))
    assert usadas <= nomes, f"faltam no .env-example: {usadas - nomes}"


def test_portas_publicadas_so_em_localhost():
    portas = []
    for arquivo in RAIZ.glob("docker-compose*.yml"):          # o principal e o do TLS
        compose = arquivo.read_text(encoding="utf-8")
        portas += re.findall(r'^\s*-\s*"([^"]*:\d+)"\s*$', compose, flags=re.MULTILINE)
    assert portas, "nenhuma porta encontrada"
    assert all(porta.startswith("127.0.0.1:") for porta in portas), portas


@pytest.mark.parametrize("aplicacao", ["api", "controlador", "painel"])
def test_conteiner_sem_root(aplicacao):
    assert re.search(r"^USER app$", (RAIZ / aplicacao / "Dockerfile").read_text(encoding="utf-8"), re.MULTILINE)


def test_env_fora_do_git():
    try:
        ignorado = subprocess.run(["git", "check-ignore", "-q", ".env"], cwd=RAIZ, check=False).returncode == 0
        versionado = subprocess.run(["git", "ls-files", "--", ".env"], cwd=RAIZ, capture_output=True, text=True,
                                    check=False).stdout.strip()
    except FileNotFoundError:
        pytest.skip("git não instalado")
    assert ignorado and not versionado
