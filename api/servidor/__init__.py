"""
API REST do monitoramento de idosos em ILPI (Flask + PostgreSQL). Contrato em docs/api.md.

criar_app() monta a aplicação: formato do JSON, chave de API, pool de conexões, tratadores de erro, blueprints e o
comando `flask popular` (cadastro inicial). No contêiner, o gunicorn a sobe com "servidor:criar_app()"; cada
worker cria a sua.

Configuração por variáveis de ambiente: API_KEY e POSTGRES_HOST/PORT/DB/USER/PASSWORD. Os testes passam a chave e
a conexão como argumentos.
"""

import logging
import os

import click
from flask import Flask

from . import autenticacao, banco, erros
from .cadastro_inicial import popular
from .formato import ProvedorJSON
from .rotas import alertas, cadastro, idosos, leituras, relatorios, saude


def criar_app(api_key: str | None = None, conninfo: str | None = None) -> Flask:
    app = Flask(__name__)
    app.json = ProvedorJSON(app)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    autenticacao.registrar(app, api_key if api_key is not None else os.environ.get("API_KEY", ""))
    app.extensions["pool"] = banco.criar_pool(conninfo or banco.conninfo_do_ambiente())
    erros.registrar(app)

    app.register_blueprint(saude.bp)
    app.register_blueprint(leituras.bp)
    app.register_blueprint(alertas.bp)
    app.register_blueprint(cadastro.bp)
    app.register_blueprint(idosos.bp)
    app.register_blueprint(relatorios.bp)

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
        """Cadastro inicial idempotente (ILPI, quartos, sensores, idosos e pulseiras)."""
        pool = app.extensions["pool"]
        try:
            with pool.connection(timeout=30) as con:
                novos = popular(con)
        finally:
            pool.close()
        click.echo(f"cadastro inicial: {novos}")

    return app
