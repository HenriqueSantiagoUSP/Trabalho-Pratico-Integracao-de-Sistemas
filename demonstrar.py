"""
Demonstração guiada da API REST com o HTTPie (script auxiliar de execução).

Cada passo é uma requisição HTTPie feita de dentro do contêiner controlador-101, que já tem o HTTPie: basta o
Docker, sem instalar nada na máquina. O script mostra o comando (com a chave escondida), o código de resposta e o
corpo. As chaves vêm do .env.

Uso, com o sistema no ar (python subir.py):
    python demonstrar.py
"""

import json
import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CONTEINER = "controlador-101"
API = "http://api:5000"
LINHAS_DO_CORPO = 18


def ler_env() -> dict[str, str]:
    caminho = RAIZ / ".env"
    if not caminho.exists():
        sys.exit("Falta o .env: rode antes 'python subir.py'.")
    return dict(linha.split("=", 1) for linha in caminho.read_text(encoding="utf-8").splitlines() if "=" in linha)


def http(metodo: str, rota: str, chave: str | None, campos: list[str] = ()) -> tuple[int | None, object, str]:
    """Roda o HTTPie no contêiner. Devolve (código HTTP, corpo JSON ou texto, comando para mostrar)."""
    argumentos = ["http", "--ignore-stdin", "--pretty=none", "--print=hb", metodo, API + rota]
    if chave:
        argumentos.append(f"X-API-Key:{chave}")
    argumentos += list(campos)
    mostrado = " ".join("X-API-Key:***" if a.startswith("X-API-Key:") else
                        (f"'{a}'" if " " in a else a) for a in argumentos)
    processo = subprocess.run(["docker", "compose", "exec", "-T", CONTEINER, *argumentos], cwd=RAIZ,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    saida = processo.stdout.replace("\r\n", "\n")
    if not saida.startswith("HTTP/"):
        sys.exit(f"O HTTPie não respondeu (o sistema está no ar? python subir.py):\n{processo.stderr.strip()}")
    cabecalhos, _, corpo = saida.partition("\n\n")
    status = int(cabecalhos.split()[1])
    try:
        return status, json.loads(corpo), mostrado
    except ValueError:
        return status, corpo.strip(), mostrado


def passo(numero: int, titulo: str, metodo: str, rota: str, chave: str | None, campos: list[str] = (),
          esperado: int | None = None):
    status, corpo, mostrado = http(metodo, rota, chave, campos)
    print(f"\n{numero}. {titulo}")
    print(f"   $ {mostrado}")
    marca = "" if esperado is None else ("   (esperado)" if status == esperado else f"   (ESPERADO {esperado})")
    print(f"   -> HTTP {status}{marca}")
    texto = json.dumps(corpo, ensure_ascii=False, indent=2) if not isinstance(corpo, str) else corpo
    linhas = texto.splitlines()
    for linha in linhas[:LINHAS_DO_CORPO]:
        print(f"      {linha}")
    if len(linhas) > LINHAS_DO_CORPO:
        print(f"      ... (mais {len(linhas) - LINHAS_DO_CORPO} linhas)")
    return status, corpo


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    env = ler_env()
    administracao = env.get("API_KEY", "")
    controlador = env.get("API_KEY_CONTROLADOR") or administracao
    consulta = env.get("API_KEY_CONSULTA") or administracao
    papeis = bool(env.get("API_KEY_CONTROLADOR")) and bool(env.get("API_KEY_CONSULTA"))
    agora = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    leitura = [f"id_origem={uuid.uuid4()}", "site=butanta", "quarto=quarto101", "tipo=temperatura", "lugar=quarto",
               f"ocorrido_em={agora}", "valor:=23.4"]

    print("Demonstração da API REST com o HTTPie (de dentro do contêiner controlador-101).")
    n = iter(range(1, 100))
    passo(next(n), "Rota pública de saúde, sem chave", "GET", "/saude", None, esperado=200)
    passo(next(n), "Qualquer outra rota sem a chave: 401", "GET", "/ilpis", None, esperado=401)
    passo(next(n), "Chave errada: 401", "GET", "/ilpis", "chave-errada", esperado=401)
    passo(next(n), "ILPIs cadastradas (chave de administração)", "GET", "/ilpis", administracao, esperado=200)
    passo(next(n), "Residentes da ILPI 1, com quarto e pulseira", "GET", "/ilpis/1/idosos", consulta, esperado=200)
    passo(next(n), "Últimas leituras do quarto 1, enviadas pelo controlador (chave de consulta)", "GET",
          "/leituras?id_quarto=1&limite=4", consulta, esperado=200)
    passo(next(n), "Uma leitura nova, com a chave do controlador: 201", "POST", "/leituras", controlador, leitura,
          esperado=201)
    passo(next(n), "A mesma leitura de novo (reenvio): 200, sem duplicar", "POST", "/leituras", controlador, leitura,
          esperado=200)
    passo(next(n), "Sensor que não existe: 400", "POST", "/leituras", controlador,
          [f"id_origem={uuid.uuid4()}", *leitura[1:2], "quarto=quarto999", *leitura[3:]], esperado=400)
    if papeis:
        passo(next(n), "A chave de consulta não envia: 403", "POST", "/leituras", consulta, leitura, esperado=403)
        passo(next(n), "A chave do controlador não lê: 403", "GET", "/ilpis", controlador, esperado=403)

    _, ativos = passo(next(n), "Alertas ativos (relatório)", "GET", "/relatorios/alertas-ativos", consulta,
                      esperado=200)
    if isinstance(ativos, list) and ativos:
        alerta = ativos[0]
        _, dados, _ = http("GET", f"/alertas/{alerta['id_alerta']}", consulta)
        _, quarto, _ = http("GET", f"/quartos/{dados['id_quarto']}", consulta)
        _, cuidadores, _ = http("GET", f"/cuidadores?id_ilpi={quarto['id_ilpi']}", consulta)
        passo(next(n), f"Uma cuidadora resolve o alerta {alerta['id_alerta']} ({alerta['tipo']})", "POST",
              f"/alertas/{alerta['id_alerta']}/resolucao", administracao,
              [f"id_cuidador:={cuidadores[0]['id_cuidador']}"], esperado=200)
        passo(next(n), "Resolver de novo: 409", "POST", f"/alertas/{alerta['id_alerta']}/resolucao", administracao,
              [f"id_cuidador:={cuidadores[0]['id_cuidador']}"], esperado=409)
    else:
        print("\n   (nenhum alerta ativo agora: a resolução fica para a próxima execução)")
    passo(next(n), "Temperatura por quarto (relatório)", "GET", "/relatorios/temperatura", consulta, esperado=200)
    passo(next(n), "Atendimentos por cuidador (relatório)", "GET", "/relatorios/atendimentos", consulta, esperado=200)
    print("\nFim. Todas as rotas estão em docs/api.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
