"""
Laço do controlador simulado: a cada INTERVALO segundos, lê os sensores (simulados), grava no SQLite e envia o
que estiver pendente à API com o HTTPie.

Uso:
    python -m hub                          # no contêiner (configuração pelas variáveis de ambiente)
    uv run python -m hub --uma-vez --banco controlador.db --ddl sql/controlador_sqlite.sql   # no host, da raiz

Variáveis de ambiente (os argumentos têm precedência):
    API_URL         endereço da API (no Compose: http://api:5000)
    API_KEY         chave de API (obrigatória)
    SITE, QUARTO    a ILPI e o quarto deste hub (têm de estar cadastrados na API)
    INTERVALO       segundos entre rodadas (padrão 10)
    CAMINHO_BANCO   arquivo SQLite (padrão /data/controlador.db, no volume do contêiner)
    CAMINHO_DDL     estrutura do banco (padrão /app/sql/controlador_sqlite.sql, montado de sql/)
"""

import argparse
import logging
import os
import signal
import sys
import time

from . import banco_local, envio
from .simulacao import Temperatura

registro = logging.getLogger("hub")

# os sensores deste hub: os mesmos do cadastro inicial da API (api/servidor/cadastro_inicial.py, SENSORES)
SENSORES = [
    ("porta", "quarto", "MC-38"),
    ("porta", "banheiro", "MC-38"),
    ("presenca", "quarto", "HC-SR501"),
    ("temperatura", "quarto", "LM35DZ"),
]


def ler_argumentos(argv=None) -> argparse.Namespace:
    ambiente = os.environ.get
    parser = argparse.ArgumentParser(description="Controlador simulado: hub de um quarto")
    parser.add_argument("--api", default=ambiente("API_URL", "http://api:5000"), help="endereço da API")
    parser.add_argument("--chave", default=ambiente("API_KEY", ""), help="chave de API (padrão: $API_KEY)")
    parser.add_argument("--site", default=ambiente("SITE", "butanta"))
    parser.add_argument("--quarto", default=ambiente("QUARTO", "quarto101"))
    parser.add_argument("--intervalo", type=float, default=float(ambiente("INTERVALO") or 10),
                        help="segundos entre rodadas")
    parser.add_argument("--banco", default=ambiente("CAMINHO_BANCO", "/data/controlador.db"))
    parser.add_argument("--ddl", default=ambiente("CAMINHO_DDL", "/app/sql/controlador_sqlite.sql"))
    parser.add_argument("--uma-vez", action="store_true", help="uma rodada só (uma leitura e um envio)")
    parser.add_argument("--semente", type=int, default=None, help="semente da simulação (reprodutível)")
    return parser.parse_args(argv)


def rodada(con, args, temperatura: Temperatura) -> None:
    valor = temperatura.proxima()
    banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=valor)
    feitas = envio.enviar_pendentes(con, args.api, args.chave)
    registro.info("rodada: temperatura %.1f °C; enviadas %d, rejeitadas %d; no banco local: %s",
                  valor, feitas["enviada"], feitas["rejeitada"], banco_local.contagem(con))


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = ler_argumentos(argv)
    if not args.chave:
        registro.error("defina a chave de API (variável API_KEY ou --chave)")
        return 2
    # no contêiner o processo é o PID 1, que ignora o SIGTERM sem tratador: sem isto, o docker stop esperaria 10 s
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

    con = banco_local.abrir(args.banco, args.ddl)
    banco_local.configurar(con, args.site, args.quarto, SENSORES)
    registro.info("hub %s/%s pronto; API em %s; banco local %s", args.site, args.quarto, args.api, args.banco)

    temperatura = Temperatura(semente=args.semente)
    while True:
        rodada(con, args, temperatura)
        if args.uma_vez:
            return 0
        time.sleep(args.intervalo)


if __name__ == "__main__":
    sys.exit(main())
