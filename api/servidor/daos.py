"""
DAOs: todo o SQL da API, explícito e parametrizado (padrão das aulas 6.1 e 8.1; decisão D2).

Cada DAO recebe uma conexão aberta (banco.conexao()), para que várias operações possam dividir a mesma transação.
As linhas voltam como dicionários (dict_row), já com os campos que a resposta precisa: as consultas fazem os JOINs,
em vez de montar objetos relacionados com uma consulta por relação.
"""

from datetime import datetime
from uuid import UUID

from psycopg import Connection


class SensorDAO:
    def __init__(self, con: Connection):
        self.con = con

    def id_por_chave(self, site: str, quarto: str, tipo: str, lugar: str) -> int | None:
        """id do sensor pela chave natural que o controlador usa (decisão D4)."""
        linha = self.con.execute(
            """
            SELECT s.id_sensor
              FROM sensor s
              JOIN quarto q USING (id_quarto)
              JOIN ilpi i USING (id_ilpi)
             WHERE i.site = %s AND q.codigo = %s AND s.tipo = %s AND s.lugar = %s
            """,
            (site, quarto, tipo, lugar),
        ).fetchone()
        return linha["id_sensor"] if linha else None


class LeituraDAO:
    _SELECT = """
        SELECT l.id_leitura, l.id_origem, l.id_sensor, i.site, q.codigo AS quarto, s.tipo, s.lugar,
               l.ocorrido_em, l.recebido_em, l.estado, l.valor
          FROM leitura l
          JOIN sensor s USING (id_sensor)
          JOIN quarto q USING (id_quarto)
          JOIN ilpi i USING (id_ilpi)
    """

    def __init__(self, con: Connection):
        self.con = con

    def inserir(self, id_origem: UUID, id_sensor: int, ocorrido_em: datetime,
                estado: str | None, valor: float | None) -> int | None:
        """
        Grava a leitura e devolve o id_leitura. Devolve None se esse id_origem já existia (reenvio que chegou
        ao mesmo tempo que o original): o ON CONFLICT evita a duplicata sem erro.
        """
        linha = self.con.execute(
            """
            INSERT INTO leitura (id_origem, id_sensor, ocorrido_em, estado, valor)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (id_origem) DO NOTHING
            RETURNING id_leitura
            """,
            (id_origem, id_sensor, ocorrido_em, estado, valor),
        ).fetchone()
        return linha["id_leitura"] if linha else None

    def buscar(self, id_leitura: int) -> dict | None:
        return self.con.execute(self._SELECT + " WHERE l.id_leitura = %s", (id_leitura,)).fetchone()

    def buscar_por_origem(self, id_origem: UUID) -> dict | None:
        return self.con.execute(self._SELECT + " WHERE l.id_origem = %s", (id_origem,)).fetchone()
