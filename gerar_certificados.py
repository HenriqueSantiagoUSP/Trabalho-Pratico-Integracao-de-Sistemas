"""
Gera os certificados do TLS opcional (docker-compose.tls.yml) em certs/, fora do git (script auxiliar de execução).

Cria uma autoridade certificadora local (ca.pem, ca-chave.pem) e o certificado da API (api.pem, api-chave.pem),
assinado por ela, válido para os nomes api (dentro do Compose), localhost e 127.0.0.1 (no host). Os controladores
e o painel confiam só nessa autoridade (API_CA).

Uso, da raiz do repositório:
    python gerar_certificados.py            # não sobrescreve certificados que já existem
    python gerar_certificados.py --de-novo  # gera tudo de novo

Requisitos: o openssl no PATH (vem com o Git para Windows, o macOS e as distribuições Linux) e Python 3.10+ (só a
biblioteca padrão). São certificados de desenvolvimento: as chaves ficam legíveis para o contêiner (que roda com
outro usuário), e a autoridade não deve ser instalada como confiável no sistema.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PASTA = RAIZ / "certs"
DIAS = 365
NOMES = "DNS:api,DNS:localhost,IP:127.0.0.1"


def openssl(*argumentos: str) -> None:
    processo = subprocess.run(["openssl", *argumentos], cwd=PASTA, capture_output=True, text=True, check=False)
    if processo.returncode != 0:
        sys.exit(f"openssl {argumentos[0]} falhou:\n{processo.stderr.strip()}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Gera os certificados do TLS opcional em certs/")
    parser.add_argument("--de-novo", action="store_true", help="sobrescreve os certificados existentes")
    args = parser.parse_args(argv)

    if shutil.which("openssl") is None:
        print("openssl não encontrado no PATH. No Windows, rode pelo Git Bash (o Git traz o openssl).")
        return 1
    if (PASTA / "api.pem").exists() and not args.de_novo:
        print("certs/ já tem os certificados (use --de-novo para gerar outros).")
        return 0
    PASTA.mkdir(exist_ok=True)

    # autoridade local
    openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", str(DIAS), "-keyout", "ca-chave.pem",
            "-out", "ca.pem", "-subj", "/CN=Autoridade local do monitoramento de ILPI",
            "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign")
    # certificado da API, assinado pela autoridade
    (PASTA / "api.ext").write_text(f"subjectAltName={NOMES}\nbasicConstraints=CA:FALSE\n"
                                   "keyUsage=critical,digitalSignature,keyEncipherment\n"
                                   "extendedKeyUsage=serverAuth\n", encoding="utf-8")
    openssl("req", "-newkey", "rsa:2048", "-nodes", "-keyout", "api-chave.pem", "-out", "api.csr", "-subj", "/CN=api")
    openssl("x509", "-req", "-in", "api.csr", "-CA", "ca.pem", "-CAkey", "ca-chave.pem", "-CAcreateserial",
            "-days", str(DIAS), "-out", "api.pem", "-extfile", "api.ext")
    for sobra in ("api.csr", "api.ext", "ca.srl"):
        (PASTA / sobra).unlink(missing_ok=True)
    for arquivo in ("ca.pem", "api.pem", "api-chave.pem"):
        (PASTA / arquivo).chmod(0o644)     # o contêiner roda com outro usuário e precisa ler

    print(f"certs/ pronta (validade de {DIAS} dias): ca.pem, api.pem, api-chave.pem. Suba com: python subir.py --tls")
    return 0


if __name__ == "__main__":
    sys.exit(main())
