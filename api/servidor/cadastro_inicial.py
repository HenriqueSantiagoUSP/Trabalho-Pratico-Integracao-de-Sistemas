"""
Cadastro inicial (decisão D7): o mínimo para os controladores do Compose terem onde gravar.

Idempotente: pode rodar a cada subida da API (o Dockerfile roda `flask popular` antes do gunicorn), porque cada
INSERT usa ON CONFLICT na chave natural e não duplica nada. Os sensores de cada quarto são os mesmos que o
controlador configura no banco local dele (controlador/hub/__main__.py, SENSORES).

Fase 4: idosos, pulseiras, cuidadores e histórico gerados com Faker (porte do gerador_dados.py da tarefa).
"""

from psycopg import Connection

ILPIS = [
    # nome, site, endereço (fictício)
    ("ILPI Butantã", "butanta", "Rua das Acácias, 120 - Butantã, São Paulo - SP"),
]

QUARTOS = {
    # site: [(código, capacidade)]
    "butanta": [("quarto101", 2), ("quarto102", 1)],
}

SENSORES = [
    # tipo, lugar, modelo: os do hub do projeto integrativo
    ("porta", "quarto", "MC-38"),
    ("porta", "banheiro", "MC-38"),
    ("presenca", "quarto", "HC-SR501"),
    ("temperatura", "quarto", "LM35DZ"),
]


def popular(con: Connection) -> dict:
    """Insere o que faltar e devolve quantas linhas novas entraram em cada tabela."""
    novos = {"ilpi": 0, "quarto": 0, "sensor": 0}
    for nome, site, endereco in ILPIS:
        novos["ilpi"] += con.execute(
            "INSERT INTO ilpi (nome, site, endereco) VALUES (%s, %s, %s) ON CONFLICT (site) DO NOTHING",
            (nome, site, endereco),
        ).rowcount
    for site, quartos in QUARTOS.items():
        for codigo, capacidade in quartos:
            novos["quarto"] += con.execute(
                """
                INSERT INTO quarto (id_ilpi, codigo, capacidade)
                SELECT id_ilpi, %s, %s FROM ilpi WHERE site = %s
                ON CONFLICT (id_ilpi, codigo) DO NOTHING
                """,
                (codigo, capacidade, site),
            ).rowcount
            for tipo, lugar, modelo in SENSORES:
                novos["sensor"] += con.execute(
                    """
                    INSERT INTO sensor (id_quarto, tipo, lugar, modelo)
                    SELECT q.id_quarto, %s, %s, %s
                      FROM quarto q JOIN ilpi i USING (id_ilpi)
                     WHERE i.site = %s AND q.codigo = %s
                    ON CONFLICT (id_quarto, tipo, lugar) DO NOTHING
                    """,
                    (tipo, lugar, modelo, site, codigo),
                ).rowcount
    return novos
