"""
Envio com o HTTPie (hub/envio.py): montagem do comando, leitura do resultado e a rodada de envio (uma leitura por
requisição, lote=False, e em lote, o padrão).

Testes no PC: o subprocesso é trocado por um falso que devolve o que o HTTPie devolveria (--print=hb: linha de
status, cabeçalhos, linha em branco, corpo). O envio de verdade é verificado ponta a ponta no Compose.
"""

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest
from hub import banco_local, envio
from hub.__main__ import SENSORES
from hub.simulacao import Alerta, EstadoDispositivo

DDL = Path(__file__).resolve().parents[2] / "sql" / "controlador_sqlite.sql"
LEITURA = {"id_origem": "0b0f6c3e-6f1d-4c55-9a7e-2f1c9e8d7a10", "site": "butanta", "quarto": "quarto101",
           "tipo": "temperatura", "lugar": "quarto", "ocorrido_em": "2026-12-03T20:15:00Z", "estado": None,
           "valor": 23.5}
INICIO = datetime(2026, 12, 3, 20, 15, tzinfo=UTC)
ERRO_DE_REDE = ("http: error: ConnectionError: Connection refused while doing a POST request to URL: "
                "http://api:5000/leituras")
MUITAS_TENTATIVAS = "muitas tentativas com chave de API inválida: tente de novo mais tarde"


def resposta(status: int, razao: str, corpo: str = "{}") -> str:
    return f"HTTP/1.1 {status} {razao}\r\nServer: gunicorn\r\nContent-Type: application/json\r\n\r\n{corpo}\n"


def processo(codigo: int, saida: str = "", erros: str = ""):
    return lambda comando, **_: subprocess.CompletedProcess(comando, codigo, saida, erros)


class HttpieFalso:
    """Devolve, em ordem, um resultado por chamada e guarda os comandos recebidos."""

    def __init__(self, *resultados):
        self.resultados = list(resultados)
        self.comandos = []

    def __call__(self, comando, **_):
        self.comandos.append(comando)
        codigo, saida = self.resultados.pop(0)
        return subprocess.CompletedProcess(comando, codigo, saida, "")


@pytest.fixture
def con():
    conexao = banco_local.abrir(":memory:", DDL)
    banco_local.configurar(conexao, "butanta", "quarto101", SENSORES)
    yield conexao
    conexao.close()


def test_comando_temperatura():
    assert envio.comando_leitura("http://api:5000/", "segredo", LEITURA) == [
        "http", "--ignore-stdin", "--check-status", "--timeout=5", "--print=hb",
        "POST", "http://api:5000/leituras", "X-API-Key:segredo",
        "id_origem=0b0f6c3e-6f1d-4c55-9a7e-2f1c9e8d7a10", "site=butanta", "quarto=quarto101",
        "tipo=temperatura", "lugar=quarto", "ocorrido_em=2026-12-03T20:15:00Z", "valor:=23.5",
    ]


def test_comando_porta_manda_estado_e_nao_valor():
    comando = envio.comando_leitura("http://api:5000", "segredo", LEITURA | {"tipo": "porta", "lugar": "banheiro",
                                                                          "estado": "aberta", "valor": None})
    assert comando[-1] == "estado=aberta"
    assert not any(parte.startswith("valor") for parte in comando)


@pytest.mark.parametrize("codigo, saida, erros, esperado", [
    (0, resposta(201, "CREATED"), "", envio.Resultado("enviada", 201)),
    (0, resposta(200, "OK"), "", envio.Resultado("enviada", 200)),                       # reenvio
    (4, resposta(400, "BAD REQUEST", '{"erro": "sensor não cadastrado: x"}'), "",
     envio.Resultado("rejeitada", 400, "sensor não cadastrado: x")),
    (4, resposta(401, "UNAUTHORIZED", '{"erro": "chave de API ausente ou inválida"}'), "",
     envio.Resultado("configuracao", 401, "chave de API ausente ou inválida")),
    (4, resposta(429, "TOO MANY REQUESTS", f'{{"erro": "{MUITAS_TENTATIVAS}"}}'), "",              # tente depois
     envio.Resultado("falha", 429, MUITAS_TENTATIVAS)),
    (5, resposta(503, "SERVICE UNAVAILABLE", '{"erro": "banco indisponível"}'), "",
     envio.Resultado("falha", 503, "banco indisponível")),
    (2, "", "http: error: Request timed out (5.0s).", envio.Resultado("falha", None, "tempo esgotado esperando a API")),
    (1, "", "\n" + ERRO_DE_REDE, envio.Resultado("falha", None, ERRO_DE_REDE)),
])
def test_interpretar(codigo, saida, erros, esperado):
    assert envio.interpretar(codigo, saida, erros) == esperado


def test_processo_que_nao_termina_e_falha():
    def demora(comando, **_):
        raise subprocess.TimeoutExpired(comando, 20)
    assert envio.executar(["http"], demora).situacao == "falha"


def test_rodada_envia_tudo(con):
    for valor in (21.0, 21.1):
        banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=valor)
    httpie = HttpieFalso((0, resposta(201, "CREATED")), (0, resposta(201, "CREATED")))
    assert envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie, lote=False)["enviada"] == 2
    assert banco_local.contagem(con) == {"pendente": 0, "enviada": 2, "rejeitada": 0}
    assert [comando[-1] for comando in httpie.comandos] == ["valor:=21.0", "valor:=21.1"]


def test_rejeitada_nao_bloqueia_as_seguintes(con):
    for valor in (21.0, 21.1):
        banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=valor)
    httpie = HttpieFalso((4, resposta(400, "BAD REQUEST", '{"erro": "x"}')), (0, resposta(201, "CREATED")))
    envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie, lote=False)
    assert banco_local.contagem(con) == {"pendente": 0, "enviada": 1, "rejeitada": 1}


@pytest.mark.parametrize("codigo, saida", [
    (5, resposta(503, "SERVICE UNAVAILABLE", '{"erro": "banco indisponível"}')),
    (1, ""),                                                    # API fora do ar
    (4, resposta(401, "UNAUTHORIZED", '{"erro": "chave de API ausente ou inválida"}')),
    (4, resposta(429, "TOO MANY REQUESTS", f'{{"erro": "{MUITAS_TENTATIVAS}"}}')),   # não é rejeição: tenta depois
])
def test_falha_ou_chave_errada_param_a_rodada_e_mantem_pendente(con, codigo, saida):
    for valor in (21.0, 21.1):
        banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=valor)
    httpie = HttpieFalso((codigo, saida))
    envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie, lote=False)
    assert len(httpie.comandos) == 1                            # não tentou a segunda
    tentativas = [linha["tentativas"] for linha in con.execute("SELECT tentativas FROM leitura ORDER BY id_leitura")]
    assert tentativas == [1, 0]
    assert banco_local.contagem(con)["pendente"] == 2


def test_log_nao_mostra_a_chave():
    assert "segredo" not in envio._sem_chave(envio.comando_leitura("http://api:5000", "segredo", LEITURA))


# --- alertas e espera ----------------------------------------------------------------------------------------------

ALERTA = {"id_origem": "a1b2c3-7", "site": "butanta", "quarto": "quarto101", "tipo": "queda", "estado": "cancelado",
          "inicio": "2026-12-03T20:15:00Z", "fim": "2026-12-03T20:15:09Z", "id_pulseira": "a1b2c3",
          "detalhe": '{"a2": 7.88, "prob": 0.97}'}       # como vem do SQLite: texto JSON


def test_comando_alerta():
    assert envio.comando_alerta("http://api:5000", "segredo", ALERTA) == [
        "http", "--ignore-stdin", "--check-status", "--timeout=5", "--print=hb",
        "POST", "http://api:5000/alertas", "X-API-Key:segredo",
        "id_origem=a1b2c3-7", "site=butanta", "quarto=quarto101", "tipo=queda", "estado=cancelado",
        "inicio=2026-12-03T20:15:00Z", "fim=2026-12-03T20:15:09Z", "id_pulseira=a1b2c3",
        'detalhe:={"a2": 7.88, "prob": 0.97}',      # := objeto JSON; um argumento só: não passa por shell
    ]


def test_comando_alerta_ativo_sem_campos_opcionais():
    comando = envio.comando_alerta("http://api:5000", "segredo",
                                   ALERTA | {"estado": "ativo", "fim": None, "id_pulseira": None, "detalhe": None})
    assert comando[-1] == "inicio=2026-12-03T20:15:00Z"


def test_espera_dobra_ate_o_maximo_e_zera_quando_funciona():
    tempo = [0.0]
    espera = envio.Espera(base=10, maximo=60, relogio=lambda: tempo[0])
    assert espera.pode_enviar()
    assert [espera.falhou() for _ in range(5)] == [10, 20, 40, 60, 60]
    assert not espera.pode_enviar()
    tempo[0] = 59.9
    assert not espera.pode_enviar()
    tempo[0] = 60.0
    assert espera.pode_enviar()
    espera.funcionou()
    assert espera.falhou() == 10


def test_alertas_vao_antes_das_leituras(con):
    banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=21.0)
    banco_local.gravar(con, [], [Alerta("a1b2c3-1", "queda", "ativo", INICIO, id_pulseira="a1b2c3")])
    httpie = HttpieFalso((0, resposta(201, "CREATED")), (0, resposta(201, "CREATED")))
    envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie, lote=False)
    assert [comando[6] for comando in httpie.comandos] == ["http://api:5000/alertas", "http://api:5000/leituras"]
    assert banco_local.contagem(con, "alerta")["enviada"] == banco_local.contagem(con, "leitura")["enviada"] == 1


def test_limite_por_rodada(con):
    for valor in (21.0, 21.1, 21.2):
        banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=valor)
    httpie = HttpieFalso(*[(0, resposta(201, "CREATED"))] * 2)
    envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie, limite=2, lote=False)
    assert banco_local.contagem(con)["pendente"] == 1


def test_falha_aciona_a_espera_e_anota_a_proxima_tentativa(con):
    banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=21.0)
    espera = envio.Espera(base=10, relogio=lambda: 0.0)
    envio.enviar_pendentes(con, "http://api:5000", "segredo", HttpieFalso((1, "")), espera=espera)
    assert not espera.pode_enviar() and espera.falhas == 1
    linha = con.execute("SELECT situacao, proxima_tentativa_em FROM leitura").fetchone()
    assert linha["situacao"] == "pendente" and linha["proxima_tentativa_em"] is not None


# --- estado dos dispositivos, lote e TLS (branch melhorias) ----------------------------------------------------------

ESTADO_HUB = {"site": "butanta", "quarto": "quarto101", "dispositivo": "hub", "id_pulseira": None, "estado": "online",
              "fw": "0.1.0", "bateria_mv": None, "rssi": None, "atividade": None,
              "ocorrido_em": "2026-12-03T20:15:00Z"}


def test_comando_estado_do_hub_e_da_pulseira():
    assert envio.comando_estado("http://api:5000", "segredo", ESTADO_HUB)[5:] == [
        "POST", "http://api:5000/estados/hub", "X-API-Key:segredo", "site=butanta", "quarto=quarto101", "fw=0.1.0",
        "estado=online", "ocorrido_em=2026-12-03T20:15:00Z"]
    pulseira = ESTADO_HUB | {"dispositivo": "pulseira", "id_pulseira": "a1b2c3", "fw": None, "bateria_mv": 3900,
                             "rssi": -61, "atividade": 0.12}
    assert envio.comando_estado("http://api:5000", "segredo", pulseira)[5:] == [
        "POST", "http://api:5000/estados/pulseira", "X-API-Key:segredo", "id_pulseira=a1b2c3", "bateria_mv:=3900",
        "rssi:=-61", "atividade:=0.12", "estado=online", "ocorrido_em=2026-12-03T20:15:00Z"]
    offline = pulseira | {"estado": "offline", "bateria_mv": None, "rssi": None, "atividade": None}
    assert not any(":=" in parte for parte in envio.comando_estado("http://api:5000", "segredo", offline))


def test_comando_com_certificado_da_api():
    comando = envio.comando_leitura("https://api:5000", "segredo", LEITURA, ca="/certs/ca.pem")
    assert comando[5:8] == ["--verify=/certs/ca.pem", "POST", "https://api:5000/leituras"]


def test_comando_lote():
    porta = LEITURA | {"id_origem": "5c1d" + "0" * 32, "tipo": "porta", "lugar": "banheiro", "estado": "aberta",
                       "valor": None}
    comando = envio.comando_lote("http://api:5000", "segredo", [LEITURA, porta])
    assert comando[5:8] == ["POST", "http://api:5000/leituras/lote", "X-API-Key:segredo"]
    assert comando[-1].startswith("leituras:=")
    corpo = json.loads(comando[-1].removeprefix("leituras:="))
    assert corpo[0] == {campo: LEITURA[campo] for campo in ("id_origem", "site", "quarto", "tipo", "lugar",
                                                            "ocorrido_em", "valor")}
    assert corpo[1]["estado"] == "aberta" and "valor" not in corpo[1]


def _tres_leituras(con):
    for valor in (21.0, 21.1, 21.2):
        banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=valor)


def test_lote_anota_o_resultado_de_cada_leitura(con):
    _tres_leituras(con)
    corpo = json.dumps({"resultados": [{"status": 201, "id_leitura": 1},
                                       {"status": 400, "erro": "valor fora da faixa"},
                                       {"status": 200, "id_leitura": 9}]})
    httpie = HttpieFalso((0, resposta(200, "OK", corpo)))
    feitas = envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie)
    assert len(httpie.comandos) == 1 and httpie.comandos[0][6] == "http://api:5000/leituras/lote"
    assert (feitas["enviada"], feitas["rejeitada"]) == (2, 1)
    assert banco_local.contagem(con) == {"pendente": 0, "enviada": 2, "rejeitada": 1}
    erro = con.execute("SELECT ultimo_erro FROM leitura WHERE situacao = 'rejeitada'").fetchone()[0]
    assert erro == "valor fora da faixa"


def test_lote_sem_o_resultado_de_uma_leitura_a_mantem_pendente(con):
    _tres_leituras(con)
    corpo = json.dumps({"resultados": [{"status": 201}, {"status": 201}]})      # faltou a terceira
    envio.enviar_pendentes(con, "http://api:5000", "segredo", HttpieFalso((0, resposta(200, "OK", corpo))))
    assert banco_local.contagem(con) == {"pendente": 1, "enviada": 2, "rejeitada": 0}


def test_lote_com_a_api_fora_do_ar_mantem_todas_pendentes(con):
    _tres_leituras(con)
    espera = envio.Espera(base=10, relogio=lambda: 0.0)
    envio.enviar_pendentes(con, "http://api:5000", "segredo", HttpieFalso((1, "")), espera=espera)
    tentativas = [linha[0] for linha in con.execute("SELECT tentativas FROM leitura ORDER BY id_leitura")]
    assert tentativas == [1, 1, 1] and espera.falhas == 1
    assert banco_local.contagem(con)["pendente"] == 3


def test_lote_com_429_mantem_todas_pendentes_e_nao_vai_uma_por_uma(con):
    """O 429 pede para esperar: mandar uma por uma só daria mais 429, e cada leitura seria perdida como rejeitada."""
    _tres_leituras(con)
    espera = envio.Espera(base=10, relogio=lambda: 0.0)
    httpie = HttpieFalso((4, resposta(429, "TOO MANY REQUESTS", f'{{"erro": "{MUITAS_TENTATIVAS}"}}')))
    feitas = envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie, espera=espera)
    assert len(httpie.comandos) == 1 and feitas["falha"] == 3 and espera.falhas == 1
    assert banco_local.contagem(con) == {"pendente": 3, "enviada": 0, "rejeitada": 0}


def test_item_do_lote_com_429_continua_pendente(con):
    _tres_leituras(con)
    corpo = json.dumps({"resultados": [{"status": 201}, {"status": 429, "erro": MUITAS_TENTATIVAS}, {"status": 201}]})
    envio.enviar_pendentes(con, "http://api:5000", "segredo", HttpieFalso((0, resposta(200, "OK", corpo))))
    assert banco_local.contagem(con) == {"pendente": 1, "enviada": 2, "rejeitada": 0}


def test_lote_recusado_inteiro_vai_uma_por_uma(con):
    _tres_leituras(con)
    httpie = HttpieFalso((4, resposta(413, "REQUEST ENTITY TOO LARGE", '{"erro": "corpo grande demais"}')),
                         *[(0, resposta(201, "CREATED"))] * 3)
    envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie)
    assert [comando[6] for comando in httpie.comandos] == ["http://api:5000/leituras/lote"] + \
        ["http://api:5000/leituras"] * 3
    assert banco_local.contagem(con) == {"pendente": 0, "enviada": 3, "rejeitada": 0}


def test_ordem_alertas_estados_e_leituras(con):
    banco_local.inserir_leitura(con, "temperatura", "quarto", banco_local.agora(), valor=21.0)
    banco_local.gravar(con, [], [Alerta("a1b2c3-1", "queda", "ativo", INICIO, id_pulseira="a1b2c3")],
                       [EstadoDispositivo("hub", "online", INICIO, fw="0.1.0")])
    corpo = json.dumps({"resultados": [{"status": 201}]})
    httpie = HttpieFalso((0, resposta(201, "CREATED")), (0, resposta(200, "OK")), (0, resposta(200, "OK", corpo)))
    envio.enviar_pendentes(con, "http://api:5000", "segredo", httpie)
    assert [comando[6] for comando in httpie.comandos] == [
        "http://api:5000/alertas", "http://api:5000/estados/hub", "http://api:5000/leituras/lote"]
    assert all(banco_local.contagem(con, tabela)["enviada"] == 1 for tabela in ("alerta", "estado", "leitura"))
