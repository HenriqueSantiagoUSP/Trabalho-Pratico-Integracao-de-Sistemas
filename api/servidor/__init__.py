"""
API REST do monitoramento de idosos em ILPI (Flask + PostgreSQL). Contrato em docs/api.md.

criar_app() monta a aplicação: formato do JSON, chave de API, pool de conexões, tratadores de erro, blueprints e os
comandos `flask popular` (cadastro inicial) e `flask expurgar` (retenção das leituras). No contêiner, o gunicorn a
sobe com "servidor:criar_app()"; cada worker cria a sua.

Configuração por variáveis de ambiente: API_KEY (obrigatória), API_KEY_CONTROLADOR e API_KEY_CONSULTA (opcionais;
papéis em autenticacao.py), POSTGRES_HOST/PORT/DB/USER/PASSWORD, FUSO_HORARIO (o dia do histórico de quarto;
padrão America/Sao_Paulo), RETENCAO_LEITURAS_DIAS (para o `flask expurgar`; vazio: guarda tudo) e LIMITE_FALHAS_CHAVE
(chaves erradas por minuto, por IP, antes do 429; vazio ou 0: sem limite). Os testes passam as chaves, a conexão, o
fuso e o limite como argumentos.
"""

import logging
import os
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import click
from flask import Flask

from . import autenticacao, banco, erros
from .cadastro_inicial import popular
from .daos import LeituraDAO
from .dominio import FUSO_PADRAO
from .formato import ProvedorJSON
from .rotas import alertas, cadastro, estados, idosos, leituras, relatorios, saude
from .rotas import chaves as rotas_chaves  # o nome chaves é o do argumento de criar_app

TAMANHO_MAXIMO_DO_CORPO = 64 * 1024   # bytes: o maior corpo esperado (um alerta) tem algumas centenas


def _chaves_do_ambiente() -> dict[str, str]:
    return {papel: os.environ.get(variavel, "") for papel, variavel in autenticacao.VARIAVEIS.items()}


def _fuso(fuso: str | None) -> str:
    """O fuso da ILPI (argumento, FUSO_HORARIO ou o padrão), conferido na partida: um nome errado não sobe."""
    nome = fuso or os.environ.get("FUSO_HORARIO") or FUSO_PADRAO
    try:
        ZoneInfo(nome)
    except (ZoneInfoNotFoundError, ValueError):
        raise RuntimeError(f"FUSO_HORARIO inválido: {nome!r} (ex.: America/Sao_Paulo)") from None
    return nome


def _limite_falhas(limite: int | None) -> int:
    """O limite de chaves erradas por minuto (argumento ou LIMITE_FALHAS_CHAVE), conferido na partida."""
    if limite is not None:
        return limite
    texto = os.environ.get("LIMITE_FALHAS_CHAVE", "").strip()
    if not texto:
        return 0
    if not (texto.isascii() and texto.isdigit()):          # "²".isdigit() também é True
        raise RuntimeError(f"LIMITE_FALHAS_CHAVE inválido: {texto!r} (um inteiro; 0 desliga)")
    return int(texto)


def criar_app(api_key: str | None = None, conninfo: str | None = None,
              chaves: dict[str, str] | None = None, fuso: str | None = None,
              limite_falhas: int | None = None) -> Flask:
    """
    `api_key`: só a chave de administração (atalho dos testes). `chaves`: papel → chave (autenticacao.VARIAVEIS).
    Sem nenhum dos dois, as chaves vêm das variáveis de ambiente. `fuso`: o da ILPI (padrão: FUSO_HORARIO).
    `limite_falhas`: chaves erradas por minuto, por IP, antes do 429 (padrão: LIMITE_FALHAS_CHAVE; 0: sem limite).
    """
    app = Flask(__name__)
    app.json = ProvedorJSON(app)
    app.config["MAX_CONTENT_LENGTH"] = TAMANHO_MAXIMO_DO_CORPO          # corpo maior: 413
    app.config["FUSO_HORARIO"] = _fuso(fuso)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if chaves is None:
        chaves = {autenticacao.ADMINISTRACAO: api_key} if api_key is not None else _chaves_do_ambiente()
    autenticacao.registrar(app, chaves, _limite_falhas(limite_falhas))
    app.extensions["pool"] = banco.criar_pool(conninfo or banco.conninfo_do_ambiente())
    erros.registrar(app)

    for modulo in (saude, leituras, alertas, estados, cadastro, idosos, relatorios, rotas_chaves):
        app.register_blueprint(modulo.bp)

    @app.get("/")
    def inicio():
        """Lista as rotas da API."""
        metodos_por_rota = {}
        for regra in app.url_map.iter_rules():
            if regra.endpoint != "static":
                metodos_por_rota.setdefault(regra.rule, set()).update(regra.methods - {"HEAD", "OPTIONS"})
        ordem = ["GET", "POST", "PUT", "DELETE"]
        rotas = [{"rota": rota, "metodos": sorted(metodos, key=ordem.index)}
                 for rota, metodos in sorted(metodos_por_rota.items())]
        return {"api": "Monitoramento de idosos em ILPI", "rotas": rotas}

    @app.cli.command("popular")
    def comando_popular():
        """Confere o esquema e faz o cadastro inicial idempotente (ILPI, quartos, sensores, idosos e pulseiras)."""
        pool = app.extensions["pool"]
        try:
            with pool.connection(timeout=30) as con:
                faltas = banco.faltas_no_esquema(con)
                if faltas:
                    raise click.ClickException(
                        f"o banco foi criado por uma versão anterior de sql/api_postgres.sql (falta: "
                        f"{', '.join(faltas)}). Recrie o volume: python subir.py --do-zero")
                novos = popular(con)
        finally:
            pool.close()
        click.echo(f"cadastro inicial: {novos}")

    @app.cli.command("expurgar")
    @click.option("--dias", type=click.IntRange(min=1), default=None,
                  help="apaga as leituras mais antigas que isso (padrão: RETENCAO_LEITURAS_DIAS)")
    def comando_expurgar(dias):
        """Retenção das leituras: apaga as ocorridas há mais de N dias. Sem N, não faz nada."""
        pool = app.extensions["pool"]
        try:                                  # o pool fecha em todo caminho, também quando não há nada a fazer
            texto = os.environ.get("RETENCAO_LEITURAS_DIAS", "").strip()
            if dias is None and texto:
                if not texto.isdigit() or int(texto) < 1:
                    raise click.ClickException(f"RETENCAO_LEITURAS_DIAS inválida: {texto!r} "
                                               "(um inteiro a partir de 1)")
                dias = int(texto)
            if dias is None:
                click.echo("retenção das leituras desligada (RETENCAO_LEITURAS_DIAS vazia): nada apagado")
                return
            with pool.connection(timeout=30) as con:
                apagadas = LeituraDAO(con).expurgar(dias)
        finally:
            pool.close()
        click.echo(f"retenção das leituras ({dias} dias): {apagadas} apagadas")

    return app
