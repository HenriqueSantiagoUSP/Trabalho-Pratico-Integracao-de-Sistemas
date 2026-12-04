"""
Laço do controlador simulado: a cada INTERVALO segundos, um passo da simulação do quarto (leituras e alertas) é
gravado no SQLite, e o que estiver pendente é enviado à API com o HTTPie.

Num banco local novo, o controlador primeiro gera HISTORICO_HORAS de histórico fictício (a mesma simulação, em
passos de 1 min, com o Faker), que é enviado aos poucos, LIMITE_POR_RODADA itens por rodada.

Uso:
    python -m hub                          # no contêiner (configuração pelas variáveis de ambiente)
    uv run python -m hub --uma-vez --banco controlador.db --ddl sql/controlador_sqlite.sql   # no host, da raiz

Variáveis de ambiente (os argumentos têm precedência):
    API_URL           endereço da API (no Compose: http://api:5000)
    API_KEY           chave de API (obrigatória)
    SITE, QUARTO      a ILPI e o quarto deste hub (têm de estar cadastrados na API)
    PULSEIRA          MAC da pulseira do residente (cadastrada na API); sem ela, nada de alertas da pulseira
    INTERVALO         segundos entre rodadas (padrão 10)
    HISTORICO_HORAS   horas de histórico fictício num banco novo (padrão 0)
    ALERTAS_POR_HORA  média de alertas sorteados por hora (padrão 6), além dos de temperatura
    LIMITE_POR_RODADA itens enviados por rodada, no máximo (padrão 50)
    SEMENTE           semente da simulação (reprodutível); sem ela, cada execução é diferente
    CAMINHO_BANCO     arquivo SQLite (padrão /data/controlador.db, no volume do contêiner)
    CAMINHO_DDL       estrutura do banco (padrão /app/sql/controlador_sqlite.sql, montado de sql/)
"""

import argparse
import logging
import os
import signal
import sys
import time
from datetime import UTC, datetime, timedelta

from . import banco_local, envio
from .simulacao import Quarto

registro = logging.getLogger("hub")

# os sensores deste hub: os mesmos do cadastro inicial da API (api/servidor/cadastro_inicial.py, SENSORES)
SENSORES = [
    ("porta", "quarto", "MC-38"),
    ("porta", "banheiro", "MC-38"),
    ("presenca", "quarto", "HC-SR501"),
    ("temperatura", "quarto", "LM35DZ"),
]
PASSO_HISTORICO = timedelta(minutes=1)


def ler_argumentos(argv=None) -> argparse.Namespace:
    def ambiente(nome, padrao=None):
        return os.environ.get(nome) or padrao     # variável vazia vale como ausente

    parser = argparse.ArgumentParser(description="Controlador simulado: hub de um quarto")
    parser.add_argument("--api", default=ambiente("API_URL", "http://api:5000"), help="endereço da API")
    parser.add_argument("--chave", default=ambiente("API_KEY", ""), help="chave de API (padrão: $API_KEY)")
    parser.add_argument("--site", default=ambiente("SITE", "butanta"))
    parser.add_argument("--quarto", default=ambiente("QUARTO", "quarto101"))
    parser.add_argument("--pulseira", default=ambiente("PULSEIRA"), help="MAC da pulseira do residente")
    parser.add_argument("--intervalo", type=float, default=float(ambiente("INTERVALO", 10)),
                        help="segundos entre rodadas")
    parser.add_argument("--historico", type=float, default=float(ambiente("HISTORICO_HORAS", 0)),
                        help="horas de histórico fictício num banco novo")
    parser.add_argument("--alertas-por-hora", type=float, default=float(ambiente("ALERTAS_POR_HORA", 6)))
    parser.add_argument("--limite", type=int, default=int(ambiente("LIMITE_POR_RODADA", 50)),
                        help="itens enviados por rodada, no máximo")
    parser.add_argument("--semente", type=int, default=int(ambiente("SEMENTE")) if ambiente("SEMENTE") else None,
                        help="semente da simulação (reprodutível)")
    parser.add_argument("--banco", default=ambiente("CAMINHO_BANCO", "/data/controlador.db"))
    parser.add_argument("--ddl", default=ambiente("CAMINHO_DDL", "/app/sql/controlador_sqlite.sql"))
    parser.add_argument("--uma-vez", action="store_true", help="uma rodada só (um passo e um envio)")
    return parser.parse_args(argv)


def gerar_historico(con, quarto: Quarto, ate: datetime) -> tuple[int, int]:
    """Passos de 1 min de quarto.agora até `ate`, gravados no SQLite. Devolve (leituras, mudanças de alertas)."""
    total_leituras = total_alertas = 0
    momento = quarto.agora + PASSO_HISTORICO
    while momento <= ate:
        leituras, alertas = quarto.passo(momento)
        banco_local.gravar(con, leituras, alertas)
        total_leituras += len(leituras)
        total_alertas += len(alertas)
        momento += PASSO_HISTORICO
    return total_leituras, total_alertas


def rodada(con, args, quarto: Quarto, espera: envio.Espera) -> None:
    leituras, alertas = quarto.passo(datetime.now(UTC))
    banco_local.gravar(con, leituras, alertas)
    for alerta in alertas:
        registro.info("alerta %s: %s %s (%s)", alerta.id_origem, alerta.tipo, alerta.estado, alerta.detalhe)
    if espera.pode_enviar():
        envio.enviar_pendentes(con, args.api, args.chave, limite=args.limite, espera=espera)
    else:
        registro.info("envio em espera depois de uma falha: próxima tentativa em %.0f s", espera.segundos_restantes())
    registro.info("rodada: %d leituras e %d alertas novos; pendentes: %d leituras, %d alertas",
                  len(leituras), len(alertas), banco_local.contagem(con, "leitura")["pendente"],
                  banco_local.contagem(con, "alerta")["pendente"])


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
    agora = datetime.now(UTC)
    com_historico = args.historico > 0 and banco_local.vazio(con)
    quarto = Quarto(agora - timedelta(hours=args.historico) if com_historico else agora, pulseira=args.pulseira,
                    semente=args.semente, alertas_por_hora=args.alertas_por_hora,
                    seq_inicial=banco_local.total_alertas(con))
    registro.info("hub %s/%s pronto (pulseira %s); API em %s; banco local %s", args.site, args.quarto,
                  args.pulseira or "nenhuma", args.api, args.banco)
    if com_historico:
        leituras, alertas = gerar_historico(con, quarto, agora)
        registro.info("histórico fictício de %g h gravado: %d leituras e %d mudanças de alertas", args.historico,
                      leituras, alertas)

    espera = envio.Espera()
    while True:
        rodada(con, args, quarto, espera)
        if args.uma_vez:
            return 0
        time.sleep(args.intervalo)


if __name__ == "__main__":
    sys.exit(main())
