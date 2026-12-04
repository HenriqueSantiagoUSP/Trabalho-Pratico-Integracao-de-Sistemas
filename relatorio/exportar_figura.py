"""
Exporta a figura da arquitetura do relatório (relatorio/figuras/arquitetura.png) a partir do diagrama Mermaid de
docs/arquitetura.md, para a figura nunca divergir do documento.

Como a máquina não precisa ter Node (o exportador oficial do Mermaid usa Node), o desenho é feito pelo navegador:
1. python relatorio/exportar_figura.py      (da raiz do repositório)
2. abra http://127.0.0.1:8765 em qualquer navegador. A página desenha o diagrama com o Mermaid 11 (baixado do
   jsDelivr), converte para PNG em 3x e envia ao script, que grava o arquivo e termina.

Rótulos em texto SVG (htmlLabels: false): com HTML dentro do SVG, o navegador bloquearia a conversão para PNG.
"""

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "relatorio" / "figuras" / "arquitetura.png"
PORTA = 8765

PAGINA = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Figura da arquitetura</title></head>
<body style="background:#fff;font-family:sans-serif"><p id="situacao">Desenhando...</p><script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
const CODIGO = %s;
mermaid.initialize({startOnLoad: false, theme: "neutral", htmlLabels: false, fontFamily: "Arial, Helvetica, sans-serif",
                    flowchart: {htmlLabels: false, curve: "basis", rankSpacing: 32, nodeSpacing: 28, padding: 10}});
const {svg} = await mermaid.render("arquitetura", CODIGO);
const caixa = document.createElement("div");
caixa.innerHTML = svg;
document.body.appendChild(caixa);
const el = caixa.querySelector("svg");
const {width, height} = el.viewBox.baseVal;
el.setAttribute("width", width);
el.setAttribute("height", height);
const img = new Image();
await new Promise((ok, erro) => { img.onload = ok; img.onerror = erro;
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(el)); });
const escala = 3, canvas = document.createElement("canvas");
canvas.width = Math.ceil(width * escala);
canvas.height = Math.ceil(height * escala);
const ctx = canvas.getContext("2d");
ctx.fillStyle = "#ffffff";
ctx.fillRect(0, 0, canvas.width, canvas.height);
ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
const png = await new Promise(ok => canvas.toBlob(ok, "image/png"));
const resposta = await fetch("/salvar", {method: "POST", body: png});
document.getElementById("situacao").textContent = resposta.ok
  ? `Gravado: relatorio/figuras/arquitetura.png (${canvas.width}x${canvas.height}). Pode fechar.` : "Erro ao gravar.";
</script></body></html>"""


def diagrama() -> str:
    texto = (RAIZ / "docs" / "arquitetura.md").read_text(encoding="utf-8")
    (codigo,) = re.findall(r"```mermaid\n(.*?)```", texto, re.DOTALL)
    return codigo


class Tratador(BaseHTTPRequestHandler):
    def do_GET(self):
        corpo = (PAGINA % json.dumps(diagrama(), ensure_ascii=False)).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self):
        if self.path != "/salvar":
            self.send_error(404)
            return
        DESTINO.write_bytes(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.end_headers()
        print(f"gravado: {DESTINO.relative_to(RAIZ)}")
        self.server.terminar = True

    def log_message(self, *_):
        pass


def main() -> int:
    servidor = HTTPServer(("127.0.0.1", PORTA), Tratador)
    servidor.terminar = False
    print(f"Abra http://127.0.0.1:{PORTA} no navegador (Ctrl+C cancela).")
    while not servidor.terminar:
        servidor.handle_request()
    return 0


if __name__ == "__main__":
    sys.exit(main())
