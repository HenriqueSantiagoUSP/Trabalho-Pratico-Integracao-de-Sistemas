"""
Roda a coleção do Postman (postman/ilpi.postman_collection.json) contra a API (script auxiliar de execução).

Dois executores, com o mesmo resultado:
- o **Postman CLI**, se estiver instalado (`postman` no PATH): roda no host, contra http://127.0.0.1:5000;
- senão, o **Newman** (o executor de coleções de código aberto do Postman) num contêiner descartável da imagem
  oficial postman/newman, na rede do Compose, contra http://api:5000, como os controladores. Basta o Docker, como
  no resto do projeto. `--newman` usa o contêiner mesmo com o Postman CLI instalado.

As chaves vêm do .env e entram como variáveis do ambiente da coleção: não aparecem na saída nem vão para arquivo.
Nada vai para a nuvem do Postman (o Postman CLI roda com --no-report-events; o Newman não envia nada). A coleção
cria uma ILPI própria, faz tudo nela e a apaga no fim, sem tocar no cadastro inicial.

Uso, com o sistema no ar (python subir.py):
    python testar_postman.py                                  # a coleção inteira
    python testar_postman.py -i "03 Ingestão (chave do controlador)"   # só uma pasta
    python testar_postman.py --tls                            # API em HTTPS (python subir.py --tls)
    python testar_postman.py --newman                         # no contêiner do Newman
Código de saída: o do executor (0 = todas as asserções passaram).
"""

import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PASTA = RAIZ / "postman"
COLECAO = "ilpi.postman_collection.json"
CA = RAIZ / "certs" / "ca.pem"
IMAGEM_NEWMAN = "postman/newman:6-alpine"
NO_HOST = {False: "http://127.0.0.1:5000", True: "https://127.0.0.1:5000"}      # Postman CLI
NA_REDE = {False: "http://api:5000", True: "https://api:5000"}                  # Newman, na rede do Compose
FORMATO_REDES = "{{range $nome, $_ := .NetworkSettings.Networks}}{{$nome}} {{end}}"   # docker inspect


def ler_env() -> dict[str, str]:
    arquivo = RAIZ / ".env"
    if not arquivo.exists():
        sys.exit("Sem .env: suba o sistema com 'python subir.py', que o cria.")
    return {nome.strip(): valor.strip() for nome, _, valor in
            (linha.partition("=") for linha in arquivo.read_text(encoding="utf-8").splitlines()) if nome.strip()}


def variaveis(env: dict[str, str], endereco: str) -> dict[str, str]:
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


def com_variaveis(argumentos: list[str], valores: dict[str, str]) -> list[str]:
    for nome, valor in valores.items():
        argumentos += ["--env-var", f"{nome}={valor}"]
    return argumentos


def comando_postman_cli(postman: str, tls: bool, extras: list[str], valores: dict[str, str]) -> list[str]:
    argumentos = [postman, "collection", "run", str(PASTA / COLECAO), "--no-report-events", "--disable-unicode",
                  "--timeout-request", "10000", *extras]
    if tls:
        argumentos += ["--ssl-extra-ca-certs", str(CA)]
    return com_variaveis(argumentos, valores)


def comando_newman(rede: str, tls: bool, extras: list[str], valores: dict[str, str]) -> list[str]:
    """docker run do Newman na rede do Compose, com a pasta postman/ (e o certificado, com TLS) só para leitura."""
    argumentos = ["docker", "run", "--rm", "--network", rede,
                  "--mount", f"type=bind,source={PASTA},target=/etc/newman,readonly"]
    if tls:
        argumentos += ["--mount", f"type=bind,source={CA},target=/certs/ca.pem,readonly"]
    argumentos += [IMAGEM_NEWMAN, "run", COLECAO, "--disable-unicode", "--timeout-request", "10000"]
    if tls:
        argumentos += ["--ssl-extra-ca-certs", "/certs/ca.pem"]
    # -i "pasta" (do Postman CLI) é --folder "pasta" no Newman
    argumentos += ["--folder" if argumento == "-i" else argumento for argumento in extras]
    return com_variaveis(argumentos, valores)


def rede_da_api() -> str:
    """A rede do Compose em que está o contêiner da API (o nome depende do projeto: integracao-ilpi_default…)."""
    if shutil.which("docker") is None:
        sys.exit("Nem o Postman CLI nem o Docker foram encontrados: instale um dos dois.")
    ids = subprocess.run(["docker", "compose", "ps", "-q", "api"], cwd=RAIZ, capture_output=True, text=True,
                         check=False).stdout.split()
    if not ids:
        sys.exit("A API não está no ar: suba o sistema com 'python subir.py'.")
    redes = subprocess.run(["docker", "inspect", "-f", FORMATO_REDES, ids[0]], capture_output=True, text=True,
                           check=False).stdout.split()
    if not redes:
        sys.exit("Não consegui descobrir a rede do contêiner da API.")
    return redes[0]


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    tls, forcar_newman = "--tls" in argv, "--newman" in argv
    extras = [argumento for argumento in argv if argumento not in ("--tls", "--newman")]
    if tls and not CA.exists():
        sys.exit("Faltam os certificados do TLS: python gerar_certificados.py e python subir.py --tls.")
    env = ler_env()

    postman = None if forcar_newman else shutil.which("postman")
    if postman:
        print("Executor: Postman CLI, no host.", flush=True)
        argumentos = comando_postman_cli(postman, tls, extras, variaveis(env, NO_HOST[tls]))
    else:
        print(f"Executor: Newman, no contêiner {IMAGEM_NEWMAN}, na rede do Compose"
              + ("" if forcar_newman else " (o Postman CLI não está instalado)") + ".", flush=True)
        argumentos = comando_newman(rede_da_api(), tls, extras, variaveis(env, NA_REDE[tls]))
    return subprocess.run(argumentos, cwd=RAIZ, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
