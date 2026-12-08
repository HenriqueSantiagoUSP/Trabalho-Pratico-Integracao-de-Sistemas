"""
Painel de leitura: uma página com os alertas em aberto, o estado dos hubs e das pulseiras, a temperatura de cada
quarto e os últimos alertas. É um cliente da API como outro qualquer, com a chave de consulta (só GET): não fala
com o banco.

criar_app() monta a aplicação; no contêiner, o gunicorn a sobe com "visor:criar_app()". Configuração por variáveis
de ambiente:
    API_URL        endereço da API (no Compose: http://api:5000)
    API_KEY        chave de API (a de consulta; no Compose, API_KEY_CONSULTA ou, sem ela, a de administração)
    API_CA         certificado da autoridade da API, quando ela usa HTTPS (TLS)
    FUSO_HORARIO   fuso em que os horários aparecem (padrão America/Sao_Paulo)
    ATUALIZAR_A_CADA  segundos entre as atualizações da página (padrão 10)

A chave fica no servidor do painel: a página não a mostra. O painel não tem login: publicado só em 127.0.0.1.
"""

import json
import os
import ssl
import urllib.error
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Flask, render_template

TEMPO_LIMITE = 5   # s por chamada à API


class ApiIndisponivel(Exception):
    """A API não respondeu, ou respondeu com erro."""


def cliente_da_api(api_url: str, api_key: str, ca: str | None = None):
    """Uma função caminho → JSON, que chama a API com a chave (GET)."""
    contexto = ssl.create_default_context(cafile=ca) if ca else None

    def buscar(caminho: str):
        pedido = urllib.request.Request(api_url.rstrip("/") + caminho, headers={"X-API-Key": api_key})
        try:
            with urllib.request.urlopen(pedido, timeout=TEMPO_LIMITE, context=contexto) as resposta:
                return json.load(resposta)
        except urllib.error.HTTPError as erro:
            try:
                mensagem = json.load(erro).get("erro", "")
            except (ValueError, AttributeError):
                mensagem = ""
            raise ApiIndisponivel(f"HTTP {erro.code} em {caminho}: {mensagem}".rstrip(": ")) from None
        except (OSError, ValueError) as erro:
            raise ApiIndisponivel(f"{caminho}: {erro}") from None

    return buscar


def _formatar_detalhe(detalhe) -> str:
    """{"a2": 7.88, "prob": 0.97} → 'a2 7.88, prob 0.97'; texto fica como está."""
    if isinstance(detalhe, dict):
        return ", ".join(f"{chave} {valor}" for chave, valor in detalhe.items())
    return detalhe or ""


def criar_app(buscar=None, fuso: str | None = None, atualizar_a_cada: int | None = None) -> Flask:
    """`buscar`: caminho → JSON (os testes passam um falso). Sem ele, chama a API das variáveis de ambiente."""
    app = Flask(__name__)
    if buscar is None:
        chave = os.environ.get("API_KEY", "")
        if not chave:
            raise RuntimeError("a variável de ambiente API_KEY não está definida")
        buscar = cliente_da_api(os.environ.get("API_URL", "http://api:5000"), chave, os.environ.get("API_CA") or None)
    zona = ZoneInfo(fuso or os.environ.get("FUSO_HORARIO") or "America/Sao_Paulo")
    segundos = atualizar_a_cada or int(os.environ.get("ATUALIZAR_A_CADA") or 10)

    @app.template_filter("hora")
    def hora(texto: str | None) -> str:
        """'2026-12-08T01:30:00Z' → '07/12 22:30' no fuso do painel."""
        if not texto:
            return ""
        return datetime.fromisoformat(texto).astimezone(zona).strftime("%d/%m %H:%M")

    app.add_template_filter(_formatar_detalhe, "detalhe")

    @app.get("/saude")
    def saude():
        return {"situacao": "ok"}

    @app.get("/")
    def painel():
        try:
            dados = {
                "ativos": buscar("/relatorios/alertas-ativos"),
                "estados": buscar("/estados"),
                "temperaturas": buscar("/relatorios/temperatura"),
                "recentes": buscar("/alertas?limite=15"),
            }
        except ApiIndisponivel as erro:
            return render_template("painel.html", erro=str(erro), segundos=segundos, fuso=zona.key), 503
        return render_template("painel.html", erro=None, segundos=segundos, fuso=zona.key, **dados)

    return app
