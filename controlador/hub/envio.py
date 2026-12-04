"""
Envio das leituras pendentes à API com o HTTPie (exigência do enunciado), executado como subprocesso.

Para cada leitura, o comando é montado como lista de argumentos (sem shell, então nenhum valor é interpretado):

    http --ignore-stdin --check-status --timeout=5 --print=hb POST <API_URL>/leituras X-API-Key:<chave>
         id_origem=… site=… quarto=… tipo=… lugar=… ocorrido_em=… valor:=23.5   (ou estado=aberta)

`campo=texto` vira string JSON e `campo:=23.5` vira número JSON. Com --check-status, o código de saída do HTTPie
diz o que aconteceu (0 = 2xx, 4 = 4xx, 5 = 5xx, 2 = tempo esgotado, 1 = erro de rede), e --print=hb põe a linha
de status e o corpo da resposta na saída, de onde saem o código HTTP e a mensagem de erro.

O que fazer com cada resultado (docs/arquitetura.md, Fluxo do controlador):
- 2xx: enviada;
- 401/403: chave errada, um erro de configuração e não do dado: a leitura continua pendente e a rodada para;
- outros 4xx: rejeitada (o dado nunca será aceito, não adianta reenviar);
- 5xx, tempo esgotado, rede: continua pendente, e a rodada para (a API deve estar fora do ar).
"""

import json
import logging
import re
import subprocess
from dataclasses import dataclass

from . import banco_local

registro = logging.getLogger(__name__)

TEMPO_LIMITE_HTTP = 5        # s, passado ao HTTPie
TEMPO_LIMITE_PROCESSO = 20   # s, para o subprocesso inteiro

_LINHA_STATUS = re.compile(r"^HTTP/[\d.]+ (\d{3})", re.MULTILINE)


@dataclass(frozen=True)
class Resultado:
    situacao: str                # 'enviada', 'rejeitada', 'configuracao' ou 'falha'
    status_http: int | None
    erro: str | None = None

    @property
    def tentar_de_novo(self) -> bool:
        return self.situacao in ("configuracao", "falha")


def comando_leitura(api_url: str, api_key: str, leitura) -> list[str]:
    """Argumentos do HTTPie para enviar uma leitura (linha de banco_local.pendentes ou dicionário)."""
    comando = [
        "http", "--ignore-stdin", "--check-status", f"--timeout={TEMPO_LIMITE_HTTP}", "--print=hb",
        "POST", f"{api_url.rstrip('/')}/leituras",
        f"X-API-Key:{api_key}",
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


def _mensagem_da_resposta(saida: str) -> str | None:
    """O campo "erro" do corpo JSON (depois da linha em branco que separa cabeçalhos e corpo), ou o corpo cru."""
    _, _, corpo = saida.replace("\r\n", "\n").partition("\n\n")
    corpo = corpo.strip()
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
    if status is not None and 400 <= status < 500:
        return Resultado("rejeitada", status, _mensagem_da_resposta(saida))
    if status is not None:
        return Resultado("falha", status, _mensagem_da_resposta(saida) or f"HTTP {status}")
    if codigo_saida == 2:
        return Resultado("falha", None, "tempo esgotado esperando a API")
    ultima_linha = erros.strip().splitlines()[-1] if erros.strip() else f"HTTPie saiu com código {codigo_saida}"
    return Resultado("falha", None, ultima_linha)


def executar(comando: list[str], rodar=subprocess.run) -> Resultado:
    """Roda o HTTPie. `rodar` existe para os testes trocarem o subprocesso por um falso."""
    try:
        processo = rodar(comando, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         timeout=TEMPO_LIMITE_PROCESSO)
    except subprocess.TimeoutExpired:
        return Resultado("falha", None, f"o HTTPie não terminou em {TEMPO_LIMITE_PROCESSO} s")
    return interpretar(processo.returncode, processo.stdout or "", processo.stderr or "")


def _sem_chave(comando: list[str]) -> str:
    """O comando para o log, com a chave escondida."""
    return " ".join("X-API-Key:***" if parte.startswith("X-API-Key:") else parte for parte in comando)


def enviar_pendentes(con, api_url: str, api_key: str, rodar=subprocess.run) -> dict[str, int]:
    """
    Envia as leituras pendentes, da mais antiga para a mais nova, e anota cada resultado no banco local.
    Para na primeira que precisar ser tentada de novo (API fora do ar ou chave errada): as seguintes falhariam
    pelo mesmo motivo. Devolve quantas ficaram em cada situação nesta rodada.
    """
    feitas = {"enviada": 0, "rejeitada": 0, "configuracao": 0, "falha": 0}
    for leitura in banco_local.pendentes(con):
        comando = comando_leitura(api_url, api_key, leitura)
        resultado = executar(comando, rodar)
        feitas[resultado.situacao] += 1
        situacao_no_banco = "pendente" if resultado.tentar_de_novo else resultado.situacao
        banco_local.registrar_resultado(con, leitura["id_leitura"], situacao_no_banco,
                                        resultado.status_http, resultado.erro)
        rotulo = f"leitura {leitura['id_origem'][:8]} ({leitura['tipo']}/{leitura['lugar']})"
        if resultado.situacao == "enviada":
            registro.info("%s enviada (HTTP %s)", rotulo, resultado.status_http)
        elif resultado.situacao == "rejeitada":
            registro.warning("%s rejeitada (HTTP %s): %s", rotulo, resultado.status_http, resultado.erro)
        elif resultado.situacao == "configuracao":
            registro.error("chave de API recusada (HTTP %s): confira API_KEY no .env. Comando: %s",
                           resultado.status_http, _sem_chave(comando))
            break
        else:
            registro.warning("%s não enviada, tento de novo na próxima rodada: %s", rotulo, resultado.erro)
            break
    return feitas
