"""
Envio das leituras, dos alertas e do estado dos dispositivos pendentes à API com o HTTPie (exigência do enunciado),
executado como subprocesso.

Cada comando é montado como lista de argumentos (sem shell, então nenhum valor é interpretado):

    http --ignore-stdin --check-status --timeout=5 --print=hb POST <API_URL>/leituras X-API-Key:<chave>
         id_origem=… site=… quarto=… tipo=… lugar=… ocorrido_em=… valor:=23.5   (ou estado=aberta)

`campo=texto` vira string JSON e `campo:=23.5` vira número JSON (`:=` também aceita um objeto ou uma lista JSON:
o detalhe do alerta e o lote de leituras). Com --check-status, o código de saída do HTTPie diz o que aconteceu
(0 = 2xx, 4 = 4xx, 5 = 5xx, 2 = tempo esgotado, 1 = erro de rede), e --print=hb põe a linha de status e o corpo da
resposta na saída, de onde saem o código HTTP, a mensagem de erro e o resultado de cada leitura do lote. Com TLS,
--verify=<ca> confere o certificado da API.

Em lote (o padrão), as leituras da rodada vão numa requisição só (POST /leituras/lote), e a resposta diz o que
aconteceu com cada uma. Os alertas e os estados vão um por um, antes das leituras.

O que fazer com cada resultado (docs/arquitetura.md, Fluxo do controlador):
- 2xx: enviada;
- 401/403: chave errada, um erro de configuração e não do dado: a leitura continua pendente e a rodada para;
- 429: muitas tentativas com chave errada vindas deste IP; a API pede para esperar, então é tratado como o 5xx;
- outros 4xx: rejeitada (o dado nunca será aceito, não adianta reenviar);
- 5xx, tempo esgotado, rede: continua pendente, e a rodada para (a API deve estar fora do ar).

Depois de uma falha, o envio inteiro espera (Espera): 10, 20, 40… até 300 s entre tentativas. A falha é da API, não
da linha, então a espera vale para tudo e a ordem dos envios se mantém. Os alertas vão antes de tudo.
"""

import json
import logging
import re
import subprocess
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from . import banco_local

registro = logging.getLogger(__name__)

TEMPO_LIMITE_HTTP = 5        # s, passado ao HTTPie
TEMPO_LIMITE_PROCESSO = 20   # s, para o subprocesso inteiro

_LINHA_STATUS = re.compile(r"^HTTP/[\d.]+ (\d{3})", re.MULTILINE)
MUITAS_TENTATIVAS = 429      # um 4xx que não é do dado: a API pede para esperar (Retry-After), e o item vai de novo


def _rejeicao(status) -> bool:
    """Um 4xx que diz que o dado nunca será aceito: não é da chave (401, 403) nem pedido de espera (429)."""
    return isinstance(status, int) and 400 <= status < 500 and status not in (401, 403, MUITAS_TENTATIVAS)


@dataclass(frozen=True)
class Resultado:
    situacao: str                # 'enviada', 'rejeitada', 'configuracao' ou 'falha'
    status_http: int | None
    erro: str | None = None

    @property
    def tentar_de_novo(self) -> bool:
        return self.situacao in ("configuracao", "falha")


def _inicio(api_url: str, rota: str, api_key: str, ca: str | None) -> list[str]:
    """O começo de todo comando: opções do HTTPie, POST na rota e a chave."""
    opcoes = ["http", "--ignore-stdin", "--check-status", f"--timeout={TEMPO_LIMITE_HTTP}", "--print=hb"]
    if ca:
        opcoes.append(f"--verify={ca}")
    return [*opcoes, "POST", f"{api_url.rstrip('/')}{rota}", f"X-API-Key:{api_key}"]


def comando_leitura(api_url: str, api_key: str, leitura, ca: str | None = None) -> list[str]:
    """Argumentos do HTTPie para enviar uma leitura (linha de banco_local.pendentes ou dicionário)."""
    comando = [
        *_inicio(api_url, "/leituras", api_key, ca),
        f"id_origem={leitura['id_origem']}",
        f"site={leitura['site']}",
        f"quarto={leitura['quarto']}",
        f"tipo={leitura['tipo']}",
        f"lugar={leitura['lugar']}",
        f"ocorrido_em={leitura['ocorrido_em']}",
    ]
    if leitura["valor"] is not None:
        comando.append(f"valor:={leitura['valor']}")     # := número JSON
    else:
        comando.append(f"estado={leitura['estado']}")
    return comando


def comando_alerta(api_url: str, api_key: str, alerta, ca: str | None = None) -> list[str]:
    """
    Argumentos do HTTPie para enviar um alerta (linha de banco_local.alertas_pendentes ou dicionário). O detalhe
    vem do SQLite como texto JSON e vai com `:=`, para chegar como objeto.
    """
    comando = [
        *_inicio(api_url, "/alertas", api_key, ca),
        f"id_origem={alerta['id_origem']}",
        f"site={alerta['site']}",
        f"quarto={alerta['quarto']}",
        f"tipo={alerta['tipo']}",
        f"estado={alerta['estado']}",
        f"inicio={alerta['inicio']}",
    ]
    for campo in ("fim", "id_pulseira"):
        if alerta[campo] is not None:
            comando.append(f"{campo}={alerta[campo]}")
    if alerta["detalhe"] is not None:
        comando.append(f"detalhe:={alerta['detalhe']}")       # := objeto JSON
    return comando


def comando_estado(api_url: str, api_key: str, estado, ca: str | None = None) -> list[str]:
    """Argumentos do HTTPie para enviar o estado do hub (POST /estados/hub) ou da pulseira (/estados/pulseira)."""
    if estado["dispositivo"] == "hub":
        comando = [*_inicio(api_url, "/estados/hub", api_key, ca), f"site={estado['site']}",
                   f"quarto={estado['quarto']}"]
        if estado["fw"] is not None:
            comando.append(f"fw={estado['fw']}")
    else:
        comando = [*_inicio(api_url, "/estados/pulseira", api_key, ca), f"id_pulseira={estado['id_pulseira']}"]
        for campo in ("bateria_mv", "rssi", "atividade"):
            if estado[campo] is not None:
                comando.append(f"{campo}:={estado[campo]}")    # := número JSON
    return [*comando, f"estado={estado['estado']}", f"ocorrido_em={estado['ocorrido_em']}"]


def corpo_da_leitura(leitura) -> dict:
    """A leitura como objeto JSON, para o lote (os mesmos campos de comando_leitura)."""
    corpo = {campo: leitura[campo] for campo in ("id_origem", "site", "quarto", "tipo", "lugar", "ocorrido_em")}
    if leitura["valor"] is not None:
        corpo["valor"] = leitura["valor"]
    else:
        corpo["estado"] = leitura["estado"]
    return corpo


def comando_lote(api_url: str, api_key: str, leituras, ca: str | None = None) -> list[str]:
    """Argumentos do HTTPie para enviar várias leituras numa requisição (POST /leituras/lote)."""
    lista = json.dumps([corpo_da_leitura(leitura) for leitura in leituras], ensure_ascii=False,
                       separators=(",", ":"))
    return [*_inicio(api_url, "/leituras/lote", api_key, ca), f"leituras:={lista}"]


class Espera:
    """
    Espera exponencial do envio depois de falhas da API: 10, 20, 40… até `maximo` segundos. Um envio que funciona
    zera a contagem. `relogio` existe para os testes.
    """

    def __init__(self, base: float = 10, maximo: float = 300, relogio=time.monotonic):
        self.base, self.maximo, self.relogio = base, maximo, relogio
        self.falhas = 0
        self.liberado_em: float | None = None

    def pode_enviar(self) -> bool:
        return self.liberado_em is None or self.relogio() >= self.liberado_em

    def segundos_restantes(self) -> float:
        return 0.0 if self.pode_enviar() else self.liberado_em - self.relogio()

    def falhou(self) -> float:
        """Registra uma falha e devolve quantos segundos esperar até a próxima tentativa."""
        self.falhas += 1
        segundos = min(self.base * 2 ** (self.falhas - 1), self.maximo)
        self.liberado_em = self.relogio() + segundos
        return segundos

    def funcionou(self) -> None:
        self.falhas = 0
        self.liberado_em = None


def _corpo(saida: str) -> str:
    """O corpo da resposta: o que vem depois da linha em branco que separa cabeçalhos e corpo."""
    return saida.replace("\r\n", "\n").partition("\n\n")[2].strip()


def _mensagem_da_resposta(saida: str) -> str | None:
    """O campo "erro" do corpo JSON, ou o corpo cru."""
    corpo = _corpo(saida)
    if not corpo:
        return None
    try:
        return json.loads(corpo).get("erro") or corpo[:200]
    except (ValueError, AttributeError):
        return corpo[:200]


def interpretar(codigo_saida: int, saida: str, erros: str) -> Resultado:
    """Resultado de uma execução do HTTPie, pelo código de saída e pela linha de status da resposta."""
    achado = _LINHA_STATUS.search(saida)
    status = int(achado.group(1)) if achado else None
    if codigo_saida == 0 and status is not None and 200 <= status < 300:
        return Resultado("enviada", status)
    if status in (401, 403):
        return Resultado("configuracao", status, _mensagem_da_resposta(saida))
    if _rejeicao(status):
        return Resultado("rejeitada", status, _mensagem_da_resposta(saida))
    if status is not None:
        return Resultado("falha", status, _mensagem_da_resposta(saida) or f"HTTP {status}")
    if codigo_saida == 2:
        return Resultado("falha", None, "tempo esgotado esperando a API")
    ultima_linha = erros.strip().splitlines()[-1] if erros.strip() else f"HTTPie saiu com código {codigo_saida}"
    return Resultado("falha", None, ultima_linha)


def executar_com_saida(comando: list[str], rodar=subprocess.run) -> tuple[Resultado, str]:
    """Roda o HTTPie e devolve o resultado e a saída (cabeçalhos e corpo). `rodar`: um falso, nos testes."""
    try:
        processo = rodar(comando, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         timeout=TEMPO_LIMITE_PROCESSO)
    except subprocess.TimeoutExpired:
        return Resultado("falha", None, f"o HTTPie não terminou em {TEMPO_LIMITE_PROCESSO} s"), ""
    saida = processo.stdout or ""
    return interpretar(processo.returncode, saida, processo.stderr or ""), saida


def executar(comando: list[str], rodar=subprocess.run) -> Resultado:
    """Roda o HTTPie. `rodar` existe para os testes trocarem o subprocesso por um falso."""
    return executar_com_saida(comando, rodar)[0]


def resultados_do_lote(saida: str, quantidade: int) -> list[Resultado]:
    """
    O resultado de cada leitura de um lote aceito (200), pelo corpo {"resultados": [...]}, na ordem do envio.
    Faltando o corpo ou um item, o item fica como falha (continua pendente e vai de novo).
    """
    try:
        itens = json.loads(_corpo(saida))["resultados"]
    except (ValueError, KeyError, TypeError):
        itens = []
    resultados = []
    for posicao in range(quantidade):
        item = itens[posicao] if posicao < len(itens) and isinstance(itens[posicao], dict) else {}
        status = item.get("status")
        if isinstance(status, int) and 200 <= status < 300:
            resultados.append(Resultado("enviada", status))
        elif status in (401, 403):
            resultados.append(Resultado("configuracao", status, item.get("erro")))
        elif _rejeicao(status):
            resultados.append(Resultado("rejeitada", status, item.get("erro")))
        elif status == MUITAS_TENTATIVAS:
            resultados.append(Resultado("falha", status, item.get("erro") or "HTTP 429"))
        else:
            resultados.append(Resultado("falha", status, "o lote não trouxe o resultado desta leitura"))
    return resultados


def _sem_chave(comando: list[str]) -> str:
    """O comando para o log, com a chave escondida."""
    return " ".join("X-API-Key:***" if parte.startswith("X-API-Key:") else parte for parte in comando)


_FINAL = {"leitura": "a", "alerta": "o", "estado": "o"}   # concordância: leitura enviada, alerta enviado


def _rotulo(tabela: str, item) -> str:
    if tabela == "alerta":
        return f"alerta {item['id_origem']} ({item['tipo']}, {item['estado']})"
    if tabela == "estado":
        quem = "do hub" if item["dispositivo"] == "hub" else f"da pulseira {item['id_pulseira']}"
        return f"estado {quem} ({item['estado']})"
    return f"leitura {item['id_origem'][:8]} ({item['tipo']}/{item['lugar']})"


def _anotar(con, tabela: str, item, resultado: Resultado, espera: Espera | None, comando: list[str]) -> bool:
    """
    Anota no banco local o resultado do envio de um item e registra no log. Devolve False se o envio deve parar
    (API fora do ar ou chave recusada: os seguintes falhariam pelo mesmo motivo).
    """
    identificador = item[banco_local._TABELAS[tabela]]
    rotulo = _rotulo(tabela, item)
    if resultado.tentar_de_novo:
        segundos = espera.falhou() if espera else 0
        proxima = banco_local.instante(datetime.now(UTC) + timedelta(seconds=segundos))
        banco_local.registrar_resultado(con, tabela, identificador, "pendente", resultado.status_http,
                                        resultado.erro, proxima)
        if resultado.situacao == "configuracao":
            registro.error("chave de API recusada (HTTP %s): %s. Confira API_KEY no .env. Comando: %s",
                           resultado.status_http, resultado.erro, _sem_chave(comando))
        else:
            registro.warning("%s não enviad%s: %s. Nova tentativa em %.0f s", rotulo, _FINAL[tabela], resultado.erro,
                             segundos)
        return False
    if espera:
        espera.funcionou()
    banco_local.registrar_resultado(con, tabela, identificador, resultado.situacao, resultado.status_http,
                                    resultado.erro)
    if resultado.situacao == "enviada":
        registro.info("%s enviad%s (HTTP %s)", rotulo, _FINAL[tabela], resultado.status_http)
    else:
        registro.warning("%s rejeitad%s (HTTP %s): %s", rotulo, _FINAL[tabela], resultado.status_http, resultado.erro)
    return True


def _enviar_um(con, tabela, item, api_url, api_key, rodar, espera, ca, feitas) -> bool:
    construtor = {"alerta": comando_alerta, "estado": comando_estado, "leitura": comando_leitura}[tabela]
    comando = construtor(api_url, api_key, item, ca)
    resultado = executar(comando, rodar)
    feitas[resultado.situacao] += 1
    return _anotar(con, tabela, item, resultado, espera, comando)


def _enviar_lote(con, leituras, api_url, api_key, rodar, espera, ca, feitas) -> bool:
    """
    As leituras numa requisição só. Lote recusado por inteiro (4xx que não é da chave, ex.: corpo grande demais):
    vão uma por uma, para cada leitura ter o próprio resultado e nenhuma ser rejeitada pelo erro do lote.
    """
    comando = comando_lote(api_url, api_key, leituras, ca)
    para_o_log = [*comando[:-1], f"leituras:=[{len(leituras)} leituras]"]
    resultado, saida = executar_com_saida(comando, rodar)
    if resultado.situacao == "rejeitada":
        registro.warning("lote de %d leituras recusado (HTTP %s: %s): enviando uma por uma", len(leituras),
                         resultado.status_http, resultado.erro)
        return all(_enviar_um(con, "leitura", leitura, api_url, api_key, rodar, espera, ca, feitas)
                   for leitura in leituras)
    if resultado.tentar_de_novo:                     # API fora do ar ou chave recusada: o lote todo fica
        feitas[resultado.situacao] += len(leituras)
        segundos = espera.falhou() if espera else 0
        proxima = banco_local.instante(datetime.now(UTC) + timedelta(seconds=segundos))
        for leitura in leituras:
            banco_local.registrar_resultado(con, "leitura", leitura["id_leitura"], "pendente", resultado.status_http,
                                            resultado.erro, proxima)
        if resultado.situacao == "configuracao":
            registro.error("chave de API recusada (HTTP %s): %s. Confira API_KEY no .env. Comando: %s",
                           resultado.status_http, resultado.erro, _sem_chave(para_o_log))
        else:
            registro.warning("lote de %d leituras não enviado: %s. Nova tentativa em %.0f s", len(leituras),
                             resultado.erro, segundos)
        return False
    continuar = True
    resultados = resultados_do_lote(saida, len(leituras))
    for leitura, do_item in zip(leituras, resultados, strict=True):
        feitas[do_item.situacao] += 1
        continuar = _anotar(con, "leitura", leitura, do_item, None, para_o_log) and continuar
    if espera and continuar:
        espera.funcionou()
    registro.info("lote de %d leituras: %d enviadas", len(leituras),
                  sum(do_item.situacao == "enviada" for do_item in resultados))
    return continuar


def enviar_pendentes(con, api_url: str, api_key: str, rodar=subprocess.run, limite: int = 50,
                     espera: Espera | None = None, lote: bool = True, ca: str | None = None) -> dict[str, int]:
    """
    Envia até `limite` itens pendentes (primeiro os alertas, depois os estados dos dispositivos, por fim as leituras,
    cada grupo do mais antigo para o mais novo) e anota cada resultado no banco local. Com `lote`, as leituras vão
    numa requisição só. Para no primeiro que precisar ser tentado de novo (API fora do ar ou chave errada): os
    seguintes falhariam pelo mesmo motivo. Devolve quantos ficaram em cada situação.
    """
    feitas = {"enviada": 0, "rejeitada": 0, "configuracao": 0, "falha": 0}
    um_por_um = [("alerta", item) for item in banco_local.alertas_pendentes(con, limite)]
    um_por_um += [("estado", item) for item in banco_local.estados_pendentes(con, limite)]
    for tabela, item in um_por_um[:limite]:
        if not _enviar_um(con, tabela, item, api_url, api_key, rodar, espera, ca, feitas):
            return feitas
    restante = limite - min(len(um_por_um), limite)
    leituras = banco_local.leituras_pendentes(con, restante) if restante > 0 else []
    if leituras and lote:
        _enviar_lote(con, leituras, api_url, api_key, rodar, espera, ca, feitas)
    else:
        for leitura in leituras:
            if not _enviar_um(con, "leitura", leitura, api_url, api_key, rodar, espera, ca, feitas):
                break
    return feitas
