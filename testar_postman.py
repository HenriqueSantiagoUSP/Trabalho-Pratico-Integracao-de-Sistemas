"""
Roda a coleção do Postman (postman/ilpi.postman_collection.json) contra a API, com o Postman CLI (script auxiliar
de execução).

As chaves vêm do .env e entram como variáveis do ambiente da coleção: não aparecem na saída nem vão para arquivo.
A execução fica só na máquina (--no-report-events: nada é enviado à nuvem do Postman). A coleção cria uma ILPI
própria, faz tudo nela e a apaga no fim, sem tocar no cadastro inicial.

Uso, com o sistema no ar (python subir.py):
    python testar_postman.py                                  # a coleção inteira
    python testar_postman.py -i "03 Ingestão (chave do controlador)"   # só uma pasta
    python testar_postman.py --tls                            # API em HTTPS (python subir.py --tls)
Argumentos a mais vão para o "postman collection run". Código de saída: o do Postman CLI (0 = todas as asserções
passaram). Precisa do Postman CLI instalado (https://learning.postman.com/docs/postman-cli/postman-cli-installation/).
"""

import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
COLECAO = RAIZ / "postman" / "ilpi.postman_collection.json"
ENDERECO = "http://127.0.0.1:5000"
ENDERECO_TLS = "https://127.0.0.1:5000"
CA = RAIZ / "certs" / "ca.pem"


def ler_env() -> dict[str, str]:
    arquivo = RAIZ / ".env"
    if not arquivo.exists():
        sys.exit("Sem .env: suba o sistema com 'python subir.py', que o cria.")
    return {nome.strip(): valor.strip() for nome, _, valor in
            (linha.partition("=") for linha in arquivo.read_text(encoding="utf-8").splitlines()) if nome.strip()}


def variaveis(env: dict[str, str], endereco: str = ENDERECO) -> dict[str, str]:
    """As variáveis da coleção. Sem as chaves opcionais, a API só tem a de administração, que pode tudo; os testes de
    403 falham nesse caso, e é o esperado: eles conferem os papéis."""
    if not env.get("API_KEY"):
        sys.exit("API_KEY vazia no .env.")
    return {
        "base_url": endereco,
        "chave_admin": env["API_KEY"],
        "chave_controlador": env.get("API_KEY_CONTROLADOR") or env["API_KEY"],
        "chave_consulta": env.get("API_KEY_CONSULTA") or env["API_KEY"],
    }


def main() -> int:
    postman = shutil.which("postman")
    if postman is None:
        sys.exit("Postman CLI não encontrado. Instale: "
                 "https://learning.postman.com/docs/postman-cli/postman-cli-installation/")
    extras = [argumento for argumento in sys.argv[1:] if argumento != "--tls"]
    tls = len(extras) < len(sys.argv) - 1
    argumentos = [postman, "collection", "run", str(COLECAO), "--no-report-events", "--disable-unicode",
                  "--timeout-request", "10000", *extras]
    if tls:
        if not CA.exists():
            sys.exit("Faltam os certificados do TLS: python gerar_certificados.py e python subir.py --tls.")
        argumentos += ["--ssl-extra-ca-certs", str(CA)]
    for nome, valor in variaveis(ler_env(), ENDERECO_TLS if tls else ENDERECO).items():
        argumentos += ["--env-var", f"{nome}={valor}"]
    return subprocess.run(argumentos, cwd=RAIZ, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
