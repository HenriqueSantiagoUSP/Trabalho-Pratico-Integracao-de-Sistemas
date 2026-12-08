"""
Gera o MER do relatório (TikZ) a partir dos DDLs de sql/: o desenho não tem como divergir do esquema.

Notação do diagrama de esquema da aula 4.2: uma caixa por tabela; a chave primária sublinhada; uma seta de cada
chave estrangeira para a tabela referenciada. Marcas: PK (chave primária), FK (chave estrangeira), UK (única),
U1 (única em conjunto com outra coluna marcada U1), N (aceita nulo).

Uso, da raiz do repositório:  python relatorio/gerar_mer.py
Gera relatorio/mer_postgres.tex e relatorio/mer_sqlite.tex, incluídos por relatorio/relatorio.tex.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# posição (x, y) do canto superior de cada caixa, em cm, e as setas que precisam de caminho próprio
LAYOUT_POSTGRES = {
    "cuidador": (2.6, 0.0), "ilpi": (8.4, 0.0), "chave_api": (14.2, 0.0),
    "alerta_evento": (2.6, -3.1), "quarto": (8.4, -3.1), "estado_hub": (14.2, -3.6),
    "alerta": (2.6, -6.3), "idoso": (8.4, -6.3), "sensor": (14.2, -6.3),
    "historico_quarto": (8.4, -9.6), "leitura": (14.2, -9.0),
    "pulseira": (2.6, -11.8), "estado_pulseira": (9.2, -12.5),
}
CAMINHOS_POSTGRES = {
    # historico_quarto -> quarto contorna idoso pela direita e chega embaixo, longe da seta que vem de sensor
    ("historico_quarto", "quarto"): "(historico_quarto.east) -- ++(0.45,0) |- ([yshift=5pt]quarto.south east)",
    # pulseira -> idoso contorna alerta pela direita e entra em idoso pela esquerda, na altura de id_idoso
    ("pulseira", "idoso"): "(pulseira.east) -- ++(0.9,0) |- ([yshift=6pt]idoso.west)",
    # alerta -> cuidador passa pela esquerda de alerta_evento, que fica entre os dois
    ("alerta", "cuidador"): "([yshift=-10pt]alerta.north west) -- ++(-0.4,0) |- (cuidador.west)",
}
LAYOUT_SQLITE = {"hub": (1.9, 0.0), "sensor": (6.0, 0.0), "leitura": (10.6, 0.0), "alerta": (15.0, 0.0),
                 "estado": (3.9, -2.3)}


def ler_tabelas(caminho: Path) -> dict[str, list[dict]]:
    """{tabela: [{nome, tipo, marcas}]} a partir de um arquivo de CREATE TABLE."""
    texto = caminho.read_text(encoding="utf-8")
    tabelas = {}
    for nome, corpo in re.findall(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\)", texto, re.DOTALL):
        colunas, unicas_juntas = [], []
        for linha in corpo.splitlines():
            linha = linha.split("--")[0].strip().rstrip(",")
            if linha.startswith("UNIQUE"):
                unicas_juntas += re.findall(r"\w+", linha[len("UNIQUE"):])
                continue
            coluna = re.match(r"([a-z_]+)\s+(DOUBLE PRECISION|[A-Z]+)\b(.*)", linha)
            if not coluna:
                continue                                   # CHECK da tabela ou continuação de uma linha
            nome_coluna, tipo, resto = coluna.groups()
            marcas = []
            if "PRIMARY KEY" in resto:
                marcas.append("PK")
            if "REFERENCES" in resto:
                marcas.append("FK")
            if re.search(r"\bUNIQUE\b", resto):
                marcas.append("UK")
            if "NOT NULL" not in resto and "PRIMARY KEY" not in resto:
                marcas.append("N")
            referencia = re.search(r"REFERENCES (\w+)", resto)
            colunas.append({"nome": nome_coluna, "tipo": tipo.lower(), "marcas": marcas,
                            "referencia": referencia.group(1) if referencia else None})
        for coluna in colunas:
            if coluna["nome"] in unicas_juntas:
                coluna["marcas"].insert(0 if "PK" not in coluna["marcas"] else 1, "U1")
        tabelas[nome] = colunas
    return tabelas


def _tex(texto: str) -> str:
    return texto.replace("_", r"\_")


def gerar_tikz(tabelas: dict[str, list[dict]], layout: dict, caminhos: dict | None = None) -> str:
    caminhos = caminhos or {}
    linhas = [
        "% Gerado por relatorio/gerar_mer.py a partir de sql/: não edite à mão.",
        (r"\begin{tikzpicture}[tabela/.style={draw, rectangle, inner sep=1.5pt, anchor=north, fill=white,"
         r" font=\scriptsize}, fk/.style={-{Stealth[length=4pt]}, draw=black!55, thin}]"),
    ]
    for nome, (x, y) in layout.items():
        corpo = [r"\multicolumn{3}{c}{\textbf{" + _tex(nome) + r"}}\\ \hline"]
        for coluna in tabelas[nome]:
            nome_coluna = _tex(coluna["nome"])
            if "PK" in coluna["marcas"]:
                nome_coluna = r"\underline{" + nome_coluna + "}"
            corpo.append(f"{nome_coluna} & {coluna['tipo']} & {', '.join(coluna['marcas'])}" + r"\\")
        linhas.append(rf"\node[tabela] ({nome}) at ({x},{y}) {{\begin{{tabular}}{{@{{}}l l l@{{}}}}"
                      + " ".join(corpo) + r"\end{tabular}};")
    for nome in layout:
        for coluna in tabelas[nome]:
            alvo = coluna["referencia"]
            if alvo and alvo in layout:
                caminho = caminhos.get((nome, alvo), f"({nome}) -- ({alvo})")
                linhas.append(rf"\draw[fk] {caminho};")
    linhas.append(r"\end{tikzpicture}")
    return "\n".join(linhas) + "\n"


def main() -> None:
    postgres = ler_tabelas(RAIZ / "sql" / "api_postgres.sql")
    sqlite = ler_tabelas(RAIZ / "sql" / "controlador_sqlite.sql")
    assert set(postgres) == set(LAYOUT_POSTGRES), "tabela nova no PostgreSQL: posicione em LAYOUT_POSTGRES"
    assert set(sqlite) == set(LAYOUT_SQLITE), "tabela nova no SQLite: posicione em LAYOUT_SQLITE"
    for nome, conteudo in (("mer_postgres.tex", gerar_tikz(postgres, LAYOUT_POSTGRES, CAMINHOS_POSTGRES)),
                           ("mer_sqlite.tex", gerar_tikz(sqlite, LAYOUT_SQLITE))):
        with open(Path(__file__).parent / nome, "w", encoding="utf-8", newline="\n") as arquivo:
            arquivo.write(conteudo)
        print(f"relatorio/{nome}")


if __name__ == "__main__":
    main()
