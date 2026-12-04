"""
DAOs: todo o SQL da API, explícito e parametrizado (padrão das aulas 6.1 e 8.1; decisão D2).

Cada DAO recebe uma conexão aberta (banco.conexao()), para que várias operações possam dividir a mesma transação.
As linhas voltam como dicionários (dict_row), já com os campos que a resposta precisa: as consultas fazem os JOINs,
em vez de montar objetos relacionados com uma consulta por relação.
"""

from datetime import datetime
from uuid import UUID

from psycopg import Connection


class QuartoDAO:
    def __init__(self, con: Connection):
        self.con = con

    def id_por_chave(self, site: str, codigo: str) -> int | None:
        """id do quarto pela chave natural (site da ILPI + código do quarto)."""
        linha = self.con.execute(
            "SELECT q.id_quarto FROM quarto q JOIN ilpi i USING (id_ilpi) WHERE i.site = %s AND q.codigo = %s",
            (site, codigo),
        ).fetchone()
        return linha["id_quarto"] if linha else None


class PulseiraDAO:
    def __init__(self, con: Connection):
        self.con = con

    def existe(self, id_pulseira: str) -> bool:
        return self.con.execute("SELECT 1 FROM pulseira WHERE id_pulseira = %s", (id_pulseira,)).fetchone() is not None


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


class AlertaDAO:
    _SELECT = """
        SELECT a.id_alerta, a.id_origem, i.site, q.codigo AS quarto, a.id_quarto, a.tipo, a.estado, a.inicio, a.fim,
               a.detalhe, a.id_idoso, a.id_pulseira, a.id_cuidador, a.recebido_em, a.atualizado_em
          FROM alerta a
          JOIN quarto q USING (id_quarto)
          JOIN ilpi i USING (id_ilpi)
    """

    def __init__(self, con: Connection):
        self.con = con

    def buscar(self, id_alerta: int) -> dict | None:
        return self.con.execute(self._SELECT + " WHERE a.id_alerta = %s", (id_alerta,)).fetchone()

    def travar_por_origem(self, id_quarto: int, id_origem: str) -> dict | None:
        """O alerta (id_quarto, id_origem), travado até o fim da transação: dois reenvios não se atropelam."""
        return self.con.execute(
            "SELECT id_alerta, tipo, estado, inicio, fim FROM alerta WHERE id_quarto = %s AND id_origem = %s "
            "FOR UPDATE",
            (id_quarto, id_origem),
        ).fetchone()

    def idoso_do_alerta(self, id_quarto: int, id_pulseira: str | None) -> int | None:
        """
        A quem o alerta se refere: o dono da pulseira, se veio uma pulseira com dono; senão, o único ocupante do
        quarto, se houver exatamente um (num quarto duplo não dá para saber); senão, ninguém.
        """
        return self.con.execute(
            """
            SELECT COALESCE(
                (SELECT id_idoso FROM pulseira WHERE id_pulseira = %s),
                (SELECT min(id_idoso) FROM idoso WHERE id_quarto = %s HAVING count(*) = 1)
            ) AS id_idoso
            """,
            (id_pulseira, id_quarto),
        ).fetchone()["id_idoso"]

    def inserir(self, alerta: dict, id_quarto: int, id_idoso: int | None) -> int | None:
        """Grava um alerta novo; None se (id_quarto, id_origem) já existia (reenvio simultâneo)."""
        linha = self.con.execute(
            """
            INSERT INTO alerta (id_origem, id_quarto, tipo, estado, inicio, fim, detalhe, id_idoso, id_pulseira)
            VALUES (%(id_origem)s, %(id_quarto)s, %(tipo)s, %(estado)s, %(inicio)s, %(fim)s, %(detalhe)s,
                    %(id_idoso)s, %(id_pulseira)s)
            ON CONFLICT (id_quarto, id_origem) DO NOTHING
            RETURNING id_alerta
            """,
            alerta | {"id_quarto": id_quarto, "id_idoso": id_idoso},
        ).fetchone()
        return linha["id_alerta"] if linha else None

    def encerrar(self, id_alerta: int, estado: str, fim, detalhe: str | None) -> None:
        """ativo → resolvido ou cancelado. O detalhe novo, se vier, substitui o antigo."""
        self.con.execute(
            "UPDATE alerta SET estado = %s, fim = %s, detalhe = COALESCE(%s, detalhe), atualizado_em = now() "
            "WHERE id_alerta = %s",
            (estado, fim, detalhe, id_alerta),
        )
