"""Painel de leitura (painel/visor): a página montada com uma API falsa. Testes no PC."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from visor import ApiIndisponivel, cliente_da_api, criar_app

RESPOSTAS = {
    "/relatorios/alertas-ativos": [
        {"id_alerta": 7, "tipo": "queda", "estado": "reconhecido", "inicio": "2026-12-08T01:30:00Z",
         "ilpi": "ILPI Butantã", "quarto": "quarto101", "idoso": "<script>alert(1)</script>", "id_pulseira": "a1b2c3",
         "detalhe": {"a2": 7.88, "prob": 0.97}, "cuidador": "Ana", "reconhecido_em": "2026-12-08T01:31:00Z",
         "minutos_aberto": 12},
    ],
    "/estados": {
        "hubs": [{"site": "butanta", "quarto": "quarto101", "id_quarto": 1, "estado": "online", "fw": "0.1.0",
                  "ocorrido_em": "2026-12-08T01:00:00Z", "recebido_em": "2026-12-08T01:00:01Z"}],
        "pulseiras": [{"id_pulseira": "a1b2c3", "id_idoso": 3, "idoso": "Maria", "quarto": "quarto101",
                       "estado": "offline", "bateria_mv": 3900, "rssi": -61, "atividade": 0.12,
                       "ocorrido_em": "2026-12-08T01:20:00Z", "recebido_em": "2026-12-08T01:20:01Z"}],
    },
    "/relatorios/temperatura": [
        {"site": "butanta", "quarto": "quarto101", "leituras": 10, "media": 23.1, "minima": 22.0, "maxima": 24.4,
         "ultima": 23.5, "ultima_em": "2026-12-08T01:29:00Z"},
    ],
    "/alertas?limite=15": [
        {"id_alerta": 6, "id_origem": "temperatura-1", "site": "butanta", "quarto": "quarto102", "tipo": "temperatura",
         "estado": "resolvido", "inicio": "2026-12-08T00:00:00Z", "fim": "2026-12-08T00:05:00Z",
         "atendido_em": None},
    ],
}


def falso(caminho):
    return RESPOSTAS[caminho]


def test_pagina_com_os_dados_da_api():
    resposta = criar_app(buscar=falso, fuso="America/Sao_Paulo").test_client().get("/")
    assert resposta.status_code == 200
    html = resposta.get_data(as_text=True)
    assert "Alertas em aberto (1)" in html and "reconhecido" in html and "Ana" in html
    assert "07/12 22:30" in html                       # 01h30 UTC de 8/12 em São Paulo
    assert "a2 7.88, prob 0.97" in html
    assert "3900 mV" in html and "-61 dBm" in html and 'class="offline"' in html
    assert "23.5 °C" in html and "butanta/quarto102" in html


def test_texto_da_api_e_escapado():
    html = criar_app(buscar=falso).test_client().get("/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html


def test_api_fora_do_ar():
    def fora(caminho):
        raise ApiIndisponivel(f"{caminho}: conexão recusada")

    resposta = criar_app(buscar=fora).test_client().get("/")
    assert resposta.status_code == 503 and "A API não respondeu" in resposta.get_data(as_text=True)


def test_saude_e_sem_chave_nao_sobe(monkeypatch):
    assert criar_app(buscar=falso).test_client().get("/saude").get_json() == {"situacao": "ok"}
    monkeypatch.delenv("API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="API_KEY"):
        criar_app()


class _ApiDeTeste(BaseHTTPRequestHandler):
    """API mínima: confere a chave e devolve JSON (ou um erro), para testar o cliente HTTP de verdade."""

    def do_GET(self):
        if self.headers.get("X-API-Key") != "chave-de-consulta":
            corpo, status = {"erro": "chave de API ausente ou inválida"}, 401
        else:
            corpo, status = {"caminho": self.path}, 200
        dados = json.dumps(corpo).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def log_message(self, *_):
        pass


@pytest.fixture
def api_de_teste():
    servidor = HTTPServer(("127.0.0.1", 0), _ApiDeTeste)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}"
    servidor.shutdown()


def test_cliente_manda_a_chave_e_le_o_erro(api_de_teste):
    assert cliente_da_api(api_de_teste, "chave-de-consulta")("/estados") == {"caminho": "/estados"}
    with pytest.raises(ApiIndisponivel, match="HTTP 401 em /estados: chave de API ausente ou inválida"):
        cliente_da_api(api_de_teste, "errada")("/estados")
    with pytest.raises(ApiIndisponivel):
        cliente_da_api("http://127.0.0.1:9", "x")("/estados")      # porta 9: conexão recusada
