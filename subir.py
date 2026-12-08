"""
Sobe o sistema inteiro com o Docker Compose (script auxiliar de execução).

Uso, da raiz do repositório:
    python subir.py              # cria o .env se faltar, sobe tudo e espera a API ficar saudável
    python subir.py --do-zero    # apaga os dados antes (docker compose down -v): bancos novos, histórico novo
    python subir.py --tls        # com o docker-compose.tls.yml: API em HTTPS (antes: python gerar_certificados.py)

Sem .env, cria um a partir do .env-example: chaves de API e senha do banco aleatórias, nomes do banco "ilpi". Os
valores ficam só no .env, que não vai para o git. Com um .env já preenchido (por exemplo, o da entrega), usa ele.

Requisitos: Docker com Compose v2 e Python 3.10+ (só a biblioteca padrão).
"""

import argparse
import secrets
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ALEATORIOS = {"API_KEY", "API_KEY_CONTROLADOR", "API_KEY_CONSULTA", "POSTGRES_PASSWORD"}
PADROES = {"POSTGRES_DB": "ilpi", "POSTGRES_USER": "ilpi"}   # as outras variáveis ficam em branco (valem os padrões)


def criar_env(raiz: Path = RAIZ) -> Path:
    """Cria o .env com os nomes do .env-example: segredos aleatórios, nomes do banco padrão, o resto em branco."""
    nomes = [linha.strip()[:-1] for linha in (raiz / ".env-example").read_text(encoding="utf-8").splitlines()
             if linha.strip().endswith("=")]
    linhas = [f"{nome}={secrets.token_urlsafe(32) if nome in ALEATORIOS else PADROES.get(nome, '')}"
              for nome in nomes]
    destino = raiz / ".env"
    with open(destino, "w", encoding="utf-8", newline="\n") as arquivo:
        arquivo.write("\n".join(linhas) + "\n")
    return destino


ARQUIVOS = ["-f", "docker-compose.yml"]


def compose(*argumentos: str, **opcoes) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", "compose", *ARQUIVOS, *argumentos], cwd=RAIZ, check=False, **opcoes)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Sobe o sistema com o Docker Compose")
    parser.add_argument("--do-zero", action="store_true", help="apaga os volumes antes (dados perdidos)")
    parser.add_argument("--tls", action="store_true", help="API em HTTPS (docker-compose.tls.yml)")
    args = parser.parse_args(argv)
    if args.tls:
        if not (RAIZ / "certs" / "api.pem").exists():
            print("Faltam os certificados: rode antes 'python gerar_certificados.py'.")
            return 1
        ARQUIVOS.extend(["-f", "docker-compose.tls.yml"])

    if compose("version", capture_output=True).returncode != 0:
        print("Docker Compose não encontrado: instale o Docker (com o Compose v2) e tente de novo.")
        return 1
    if not (RAIZ / ".env").exists():
        criar_env()
        print(".env criado a partir do .env-example, com chaves e senha aleatórias.")
    if args.do_zero:
        print("Apagando os contêineres e os volumes (docker compose down -v)...", flush=True)
        compose("down", "-v")

    print("Construindo as imagens e subindo os contêineres (a primeira vez leva alguns minutos)...", flush=True)
    if compose("up", "--build", "-d", "--wait", "--wait-timeout", "180").returncode != 0:
        print("\nAlgo não subiu. Veja o estado com 'docker compose ps' e os logs com 'docker compose logs api'.")
        return 1

    compose("ps", "--format", "table {{.Service}}\t{{.Status}}\t{{.Ports}}")
    print("""
Tudo no ar. Próximos passos:
  python demonstrar.py                        demonstração da API com o HTTPie
  http://127.0.0.1:5002                       o painel de leitura, no navegador
  docker compose logs -f controlador-101      o controlador gravando no SQLite e enviando com o HTTPie
  python conferir.py                          compara o SQLite de cada controlador com o PostgreSQL
  python testar_postman.py                    testes da API com o Postman CLI (opcional)
  docker compose down                         para tudo (os dados ficam nos volumes)""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
