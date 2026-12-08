"""
DAOs: todo o SQL da API, parametrizado (padrão das aulas 6.1 e 8.1; decisão D2).

Cada DAO recebe uma conexão aberta (banco.conexao()), para que várias operações possam dividir a mesma transação.
As linhas voltam como dicionários (dict_row), já com os campos que a resposta precisa: as consultas fazem os JOINs,
em vez de montar objetos relacionados com uma consulta por relação.

O CRUD simples de cada tabela fica na classe base TabelaDAO, que monta o SQL com psycopg.sql a partir dos nomes
fixos da subclasse (tabela, chave, colunas). Os identificadores são escapados, e nenhum nome vem da requisição: é
o padrão de "lista de permitidos" da aula 6.1 para identificadores dinâmicos. Os valores continuam sempre como
parâmetros (%s). As consultas específicas (JOINs, relatórios, transferência) têm o SQL escrito por extenso.
"""

from datetime import date, datetime
from uuid import UUID

from psycopg import Connection, sql


class TabelaDAO:
    tabela: str                     # nome da tabela
    chave: str                      # chave primária
    colunas: tuple[str, ...]        # colunas que o POST/PUT gravam
    filtros: tuple[str, ...] = ()   # colunas aceitas como filtro de igualdade na lista
    ordem: str                      # coluna de ordenação da lista

    def __init__(self, con: Connection):
        self.con = con

    def _sql(self, texto: str, **extras) -> sql.Composed:
        return sql.SQL(texto).format(tabela=sql.Identifier(self.tabela), chave=sql.Identifier(self.chave),
                                     **extras)

    def buscar(self, identificador) -> dict | None:
        return self.con.execute(self._sql("SELECT * FROM {tabela} WHERE {chave} = %s"), (identificador,)).fetchone()

    def existe(self, identificador) -> bool:
        return self.con.execute(self._sql("SELECT 1 FROM {tabela} WHERE {chave} = %s"),
                                (identificador,)).fetchone() is not None

    def travar(self, identificador) -> dict | None:
        """Busca e trava a linha até o fim da transação (SELECT … FOR UPDATE)."""
        return self.con.execute(self._sql("SELECT * FROM {tabela} WHERE {chave} = %s FOR UPDATE"),
                                (identificador,)).fetchone()

    def listar(self, **filtros) -> list[dict]:
        """Lista com filtros de igualdade; só colunas de self.filtros; valores None são ignorados."""
        usados = {coluna: valor for coluna, valor in filtros.items() if valor is not None}
        if set(usados) - set(self.filtros):
            raise ValueError(f"filtro não permitido: {set(usados) - set(self.filtros)}")
        condicoes = [sql.SQL("{} = %s").format(sql.Identifier(coluna)) for coluna in usados]
        onde = sql.SQL(" WHERE ") + sql.SQL(" AND ").join(condicoes) if condicoes else sql.SQL("")
        comando = self._sql("SELECT * FROM {tabela}{onde} ORDER BY {ordem}, {chave}", onde=onde,
                            ordem=sql.Identifier(self.ordem))
        return self.con.execute(comando, tuple(usados.values())).fetchall()

    def inserir(self, dados: dict) -> dict:
        colunas = [coluna for coluna in self.colunas if coluna in dados]
        comando = self._sql(
            "INSERT INTO {tabela} ({colunas}) VALUES ({valores}) RETURNING *",
            colunas=sql.SQL(", ").join(map(sql.Identifier, colunas)),
            valores=sql.SQL(", ").join(sql.Placeholder() * len(colunas)),
        )
        return self.con.execute(comando, tuple(dados[coluna] for coluna in colunas)).fetchone()

    def atualizar(self, identificador, dados: dict) -> dict | None:
        colunas = [coluna for coluna in self.colunas if coluna in dados]
        atribuicoes = sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(coluna)) for coluna in colunas)
        comando = self._sql("UPDATE {tabela} SET {atribuicoes} WHERE {chave} = %s RETURNING *",
                            atribuicoes=atribuicoes)
        return self.con.execute(comando, (*(dados[coluna] for coluna in colunas), identificador)).fetchone()

    def excluir(self, identificador) -> int:
        """Apaga e devolve quantas linhas saíram (0: não existia). Registro em uso: ForeignKeyViolation (409)."""
        return self.con.execute(self._sql("DELETE FROM {tabela} WHERE {chave} = %s"), (identificador,)).rowcount


# ---------------------------------------------------------------------------------------------------- cadastro

class IlpiDAO(TabelaDAO):
    tabela, chave, colunas, ordem = "ilpi", "id_ilpi", ("nome", "site", "endereco"), "nome"


class QuartoDAO(TabelaDAO):
    tabela, chave, colunas, filtros, ordem = "quarto", "id_quarto", ("id_ilpi", "codigo", "capacidade"), \
        ("id_ilpi",), "codigo"

    def id_por_chave(self, site: str, codigo: str) -> int | None:
        """id do quarto pela chave natural (site da ILPI + código do quarto)."""
        linha = self.con.execute(
            "SELECT q.id_quarto FROM quarto q JOIN ilpi i USING (id_ilpi) WHERE i.site = %s AND q.codigo = %s",
            (site, codigo),
        ).fetchone()
        return linha["id_quarto"] if linha else None

    def ocupantes(self, id_quarto: int) -> int:
        return self.con.execute("SELECT count(*) AS n FROM idoso WHERE id_quarto = %s", (id_quarto,)).fetchone()["n"]


class SensorDAO(TabelaDAO):
    tabela, chave, colunas, filtros, ordem = "sensor", "id_sensor", ("id_quarto", "tipo", "lugar", "modelo"), \
        ("id_quarto",), "id_quarto"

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


class CuidadorDAO(TabelaDAO):
    tabela, chave, colunas, filtros, ordem = "cuidador", "id_cuidador", ("id_ilpi", "nome", "telegram_id"), \
        ("id_ilpi",), "nome"


class PulseiraDAO(TabelaDAO):
    tabela, chave, colunas, ordem = "pulseira", "id_pulseira", ("id_pulseira", "id_idoso"), "id_pulseira"

    def reservas(self) -> list[dict]:
        """Pulseiras sem dono."""
        return self.con.execute("SELECT * FROM pulseira WHERE id_idoso IS NULL ORDER BY id_pulseira").fetchall()


class IdosoDAO(TabelaDAO):
    tabela, chave, colunas, ordem = "idoso", "id_idoso", ("nome", "data_nascimento", "id_quarto"), "nome"

    def buscar_por_nome(self, parte: str) -> list[dict]:
        """Idosos cujo nome contém `parte` (sem diferenciar maiúsculas)."""
        return self.con.execute("SELECT * FROM idoso WHERE nome ILIKE %s ORDER BY nome, id_idoso",
                                (f"%{parte}%",)).fetchall()

    def da_ilpi(self, id_ilpi: int) -> list[dict]:
        """JOIN: os idosos da ILPI, com o quarto e a pulseira (se tiver)."""
        return self.con.execute(
            """
            SELECT i.id_idoso, i.nome, i.data_nascimento, q.id_quarto, q.codigo AS quarto, p.id_pulseira
              FROM idoso i
              JOIN quarto q USING (id_quarto)
              LEFT JOIN pulseira p ON p.id_idoso = i.id_idoso
             WHERE q.id_ilpi = %s
             ORDER BY q.codigo, i.nome
            """,
            (id_ilpi,),
        ).fetchall()

    def transferir(self, id_idoso: int, id_quarto: int, dia: date) -> None:
        """
        Muda o idoso de quarto: fecha a estadia aberta (se houver), abre a nova e atualiza o idoso. Precisa rodar
        dentro de uma transação (o bloco with da conexão), para as três mudanças valerem juntas.
        """
        self.con.execute("UPDATE historico_quarto SET data_saida = %s WHERE id_idoso = %s AND data_saida IS NULL",
                         (dia, id_idoso))
        HistoricoDAO(self.con).abrir(id_idoso, id_quarto, dia)
        self.con.execute("UPDATE idoso SET id_quarto = %s WHERE id_idoso = %s", (id_quarto, id_idoso))


class HistoricoDAO:
    def __init__(self, con: Connection):
        self.con = con

    def abrir(self, id_idoso: int, id_quarto: int, dia: date) -> None:
        self.con.execute("INSERT INTO historico_quarto (id_idoso, id_quarto, data_entrada) VALUES (%s, %s, %s)",
                         (id_idoso, id_quarto, dia))

    def estadia_aberta(self, id_idoso: int) -> dict | None:
        return self.con.execute("SELECT * FROM historico_quarto WHERE id_idoso = %s AND data_saida IS NULL",
                                (id_idoso,)).fetchone()

    def do_idoso(self, id_idoso: int) -> list[dict]:
        """Estadias do idoso, da mais nova para a mais antiga, com o código do quarto."""
        return self.con.execute(
            """
            SELECT h.id_registro, h.id_quarto, q.codigo AS quarto, h.data_entrada, h.data_saida
              FROM historico_quarto h
              JOIN quarto q USING (id_quarto)
             WHERE h.id_idoso = %s
             ORDER BY h.data_entrada DESC, h.id_registro DESC
            """,
            (id_idoso,),
        ).fetchall()


# ---------------------------------------------------------------------------------------------------- leituras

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

    def listar(self, id_quarto: int | None = None, id_sensor: int | None = None, tipo: str | None = None,
               desde: datetime | None = None, limite: int = 100) -> list[dict]:
        """As mais novas primeiro. Cada filtro None é ignorado (o "%s IS NULL OR" desliga a condição)."""
        return self.con.execute(
            self._SELECT + """
             WHERE (%(id_quarto)s::int IS NULL OR s.id_quarto = %(id_quarto)s)
               AND (%(id_sensor)s::int IS NULL OR l.id_sensor = %(id_sensor)s)
               AND (%(tipo)s::text IS NULL OR s.tipo = %(tipo)s)
               AND (%(desde)s::timestamptz IS NULL OR l.ocorrido_em >= %(desde)s)
             ORDER BY l.ocorrido_em DESC, l.id_leitura DESC
             LIMIT %(limite)s
            """,
            {"id_quarto": id_quarto, "id_sensor": id_sensor, "tipo": tipo, "desde": desde, "limite": limite},
        ).fetchall()

    def temperatura_por_quarto(self) -> list[dict]:
        """JOIN + GROUP BY: média, mínima, máxima e a última temperatura de cada quarto."""
        return self.con.execute(
            """
            SELECT i.site, q.codigo AS quarto, count(*) AS leituras,
                   round(avg(l.valor)::numeric, 1) AS media, min(l.valor) AS minima, max(l.valor) AS maxima,
                   (array_agg(l.valor ORDER BY l.ocorrido_em DESC))[1] AS ultima,
                   max(l.ocorrido_em) AS ultima_em
              FROM leitura l
              JOIN sensor s USING (id_sensor)
              JOIN quarto q USING (id_quarto)
              JOIN ilpi i USING (id_ilpi)
             WHERE s.tipo = 'temperatura'
             GROUP BY i.site, q.id_quarto, q.codigo
             ORDER BY i.site, q.codigo
            """
        ).fetchall()

    def expurgar(self, dias: int) -> int:
        """Retenção: apaga as leituras ocorridas há mais de `dias` dias e devolve quantas saíram."""
        return self.con.execute("DELETE FROM leitura WHERE ocorrido_em < now() - make_interval(days => %s)",
                                (dias,)).rowcount


# ----------------------------------------------------------------------------------------------------- alertas

class AlertaDAO:
    _SELECT = """
        SELECT a.id_alerta, a.id_origem, i.site, q.codigo AS quarto, a.id_quarto, a.tipo, a.estado, a.inicio, a.fim,
               a.detalhe, a.id_idoso, a.id_pulseira, a.id_cuidador, a.reconhecido_em, a.atendido_em, a.recebido_em,
               a.atualizado_em
          FROM alerta a
          JOIN quarto q USING (id_quarto)
          JOIN ilpi i USING (id_ilpi)
    """

    def __init__(self, con: Connection):
        self.con = con

    def buscar(self, id_alerta: int) -> dict | None:
        return self.con.execute(self._SELECT + " WHERE a.id_alerta = %s", (id_alerta,)).fetchone()

    def listar(self, estado: str | None = None, id_quarto: int | None = None, tipo: str | None = None,
               id_origem: str | None = None, limite: int = 100) -> list[dict]:
        """Os mais novos primeiro; cada filtro None é ignorado."""
        return self.con.execute(
            self._SELECT + """
             WHERE (%(estado)s::text IS NULL OR a.estado = %(estado)s)
               AND (%(id_quarto)s::int IS NULL OR a.id_quarto = %(id_quarto)s)
               AND (%(tipo)s::text IS NULL OR a.tipo = %(tipo)s)
               AND (%(id_origem)s::text IS NULL OR a.id_origem = %(id_origem)s)
             ORDER BY a.inicio DESC, a.id_alerta DESC
             LIMIT %(limite)s
            """,
            {"estado": estado, "id_quarto": id_quarto, "tipo": tipo, "id_origem": id_origem, "limite": limite},
        ).fetchall()

    def travar(self, id_alerta: int) -> dict | None:
        """O alerta com a ILPI do quarto, travado até o fim da transação."""
        return self.con.execute(
            "SELECT a.*, q.id_ilpi FROM alerta a JOIN quarto q USING (id_quarto) WHERE a.id_alerta = %s "
            "FOR UPDATE OF a",
            (id_alerta,),
        ).fetchone()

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

    def encerrar(self, id_alerta: int, estado: str, fim, detalhe=None) -> None:
        """O hub encerrou o alerta (resolvido ou cancelado). O detalhe novo, se vier, substitui o antigo."""
        self.con.execute(
            "UPDATE alerta SET estado = %s, fim = %s, detalhe = COALESCE(%s, detalhe), atualizado_em = now() "
            "WHERE id_alerta = %s",
            (estado, fim, detalhe, id_alerta),
        )

    def reconhecer(self, id_alerta: int, id_cuidador: int, quando) -> None:
        """Um cuidador viu o alerta e está a caminho: ativo → reconhecido."""
        self.con.execute(
            "UPDATE alerta SET estado = 'reconhecido', id_cuidador = %s, reconhecido_em = %s, atualizado_em = now() "
            "WHERE id_alerta = %s",
            (id_cuidador, quando, id_alerta),
        )

    def resolver_pelo_cuidador(self, id_alerta: int, id_cuidador: int, fim) -> None:
        """Um cuidador encerra um alerta em aberto: o atendimento e o fim são o mesmo instante."""
        self.con.execute(
            "UPDATE alerta SET estado = 'resolvido', fim = %s, id_cuidador = %s, atendido_em = %s, "
            "atualizado_em = now() WHERE id_alerta = %s",
            (fim, id_cuidador, fim, id_alerta),
        )

    def registrar_atendimento(self, id_alerta: int, id_cuidador: int, quando) -> None:
        """Um cuidador atendeu um alerta que o hub já encerrou: o estado e o fim continuam os do hub."""
        self.con.execute(
            "UPDATE alerta SET id_cuidador = %s, atendido_em = %s, atualizado_em = now() WHERE id_alerta = %s",
            (id_cuidador, quando, id_alerta),
        )

    def registrar_evento(self, id_alerta: int, evento: str, origem: str, ocorrido_em,
                         id_cuidador: int | None = None) -> None:
        """Auditoria: uma linha em alerta_evento para cada mudança do alerta."""
        self.con.execute(
            "INSERT INTO alerta_evento (id_alerta, evento, origem, id_cuidador, ocorrido_em) "
            "VALUES (%s, %s, %s, %s, %s)",
            (id_alerta, evento, origem, id_cuidador, ocorrido_em),
        )

    def eventos(self, id_alerta: int) -> list[dict]:
        """As mudanças do alerta, da mais antiga para a mais nova, com o nome do cuidador."""
        return self.con.execute(
            """
            SELECT e.id_evento, e.evento, e.origem, e.id_cuidador, c.nome AS cuidador, e.ocorrido_em, e.registrado_em
              FROM alerta_evento e
              LEFT JOIN cuidador c USING (id_cuidador)
             WHERE e.id_alerta = %s
             ORDER BY e.ocorrido_em, e.id_evento
            """,
            (id_alerta,),
        ).fetchall()

    def excluir(self, id_alerta: int) -> int:
        return self.con.execute("DELETE FROM alerta WHERE id_alerta = %s", (id_alerta,)).rowcount

    def ocupantes(self, id_alerta: int, fuso: str) -> list[dict]:
        """JOIN com o histórico: quem estava no quarto no dia (no fuso da ILPI) do início do alerta."""
        return self.con.execute(
            """
            SELECT i.id_idoso, i.nome, h.data_entrada, h.data_saida
              FROM alerta a
              JOIN historico_quarto h
                ON h.id_quarto = a.id_quarto
               AND h.data_entrada <= (a.inicio AT TIME ZONE %(fuso)s)::date
               AND (h.data_saida IS NULL OR (a.inicio AT TIME ZONE %(fuso)s)::date < h.data_saida)
              JOIN idoso i ON i.id_idoso = h.id_idoso
             WHERE a.id_alerta = %(id_alerta)s
             ORDER BY i.nome
            """,
            {"id_alerta": id_alerta, "fuso": fuso},
        ).fetchall()

    def ativos(self) -> list[dict]:
        """JOIN: alertas em aberto (ativos e reconhecidos), com a ILPI, o quarto, o idoso e o cuidador a caminho."""
        return self.con.execute(
            """
            SELECT a.id_alerta, a.tipo, a.estado, a.inicio, il.nome AS ilpi, q.codigo AS quarto, i.nome AS idoso,
                   a.id_pulseira, a.detalhe, c.nome AS cuidador, a.reconhecido_em,
                   (extract(epoch FROM now() - a.inicio) / 60)::int AS minutos_aberto
              FROM alerta a
              JOIN quarto q USING (id_quarto)
              JOIN ilpi il USING (id_ilpi)
              LEFT JOIN idoso i ON i.id_idoso = a.id_idoso
              LEFT JOIN cuidador c ON c.id_cuidador = a.id_cuidador
             WHERE a.estado IN ('ativo', 'reconhecido')
             ORDER BY a.inicio, a.id_alerta
            """
        ).fetchall()

    def atendimentos_por_cuidador(self) -> list[dict]:
        """
        JOIN + GROUP BY: alertas atendidos por cada cuidador e o tempo médio do início até o atendimento, em
        minutos. Conta também os que o hub encerrou antes de o cuidador registrar o atendimento.
        """
        return self.con.execute(
            """
            SELECT c.id_cuidador, c.nome AS cuidador, il.nome AS ilpi, count(*) AS alertas,
                   round(avg(extract(epoch FROM a.atendido_em - a.inicio) / 60), 1) AS minutos_em_media
              FROM alerta a
              JOIN cuidador c USING (id_cuidador)
              JOIN ilpi il ON il.id_ilpi = c.id_ilpi
             WHERE a.atendido_em IS NOT NULL
             GROUP BY c.id_cuidador, c.nome, il.nome
             ORDER BY alertas DESC, c.nome
            """
        ).fetchall()


# --------------------------------------------------------------------------------------- estado dos dispositivos

class EstadoDAO:
    """Último estado de cada hub e de cada pulseira. Um estado mais antigo que o gravado é ignorado."""

    def __init__(self, con: Connection):
        self.con = con

    def gravar_hub(self, id_quarto: int, estado: str, fw: str | None, ocorrido_em: datetime) -> None:
        self.con.execute(
            """
            INSERT INTO estado_hub (id_quarto, estado, fw, ocorrido_em) VALUES (%s, %s, %s, %s)
            ON CONFLICT (id_quarto) DO UPDATE
               SET estado = excluded.estado, fw = COALESCE(excluded.fw, estado_hub.fw),
                   ocorrido_em = excluded.ocorrido_em, recebido_em = now()
             WHERE excluded.ocorrido_em >= estado_hub.ocorrido_em
            """,
            (id_quarto, estado, fw, ocorrido_em),
        )

    def gravar_pulseira(self, id_pulseira: str, estado: str, bateria_mv: int | None, rssi: int | None,
                        atividade: float | None, ocorrido_em: datetime) -> None:
        """Offline não traz bateria, sinal nem atividade: ficam os últimos conhecidos."""
        self.con.execute(
            """
            INSERT INTO estado_pulseira (id_pulseira, estado, bateria_mv, rssi, atividade, ocorrido_em)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (id_pulseira) DO UPDATE
               SET estado = excluded.estado,
                   bateria_mv = COALESCE(excluded.bateria_mv, estado_pulseira.bateria_mv),
                   rssi = COALESCE(excluded.rssi, estado_pulseira.rssi),
                   atividade = COALESCE(excluded.atividade, estado_pulseira.atividade),
                   ocorrido_em = excluded.ocorrido_em, recebido_em = now()
             WHERE excluded.ocorrido_em >= estado_pulseira.ocorrido_em
            """,
            (id_pulseira, estado, bateria_mv, rssi, atividade, ocorrido_em),
        )

    _HUBS = """
        SELECT i.site, q.codigo AS quarto, e.id_quarto, e.estado, e.fw, e.ocorrido_em, e.recebido_em
          FROM estado_hub e
          JOIN quarto q USING (id_quarto)
          JOIN ilpi i USING (id_ilpi)
    """
    _PULSEIRAS = """
        SELECT e.id_pulseira, p.id_idoso, i.nome AS idoso, q.codigo AS quarto, e.estado, e.bateria_mv, e.rssi,
               e.atividade, e.ocorrido_em, e.recebido_em
          FROM estado_pulseira e
          JOIN pulseira p USING (id_pulseira)
          LEFT JOIN idoso i ON i.id_idoso = p.id_idoso
          LEFT JOIN quarto q ON q.id_quarto = i.id_quarto
    """

    def hub(self, id_quarto: int) -> dict | None:
        return self.con.execute(self._HUBS + " WHERE e.id_quarto = %s", (id_quarto,)).fetchone()

    def pulseira(self, id_pulseira: str) -> dict | None:
        return self.con.execute(self._PULSEIRAS + " WHERE e.id_pulseira = %s", (id_pulseira,)).fetchone()

    def hubs(self) -> list[dict]:
        return self.con.execute(self._HUBS + " ORDER BY i.site, q.codigo").fetchall()

    def pulseiras(self) -> list[dict]:
        return self.con.execute(self._PULSEIRAS + " ORDER BY e.id_pulseira").fetchall()


# ------------------------------------------------------------------------------------- chaves por dispositivo

class ChaveDAO:
    """Chaves de API por dispositivo: o banco guarda o SHA-256 (hash) e o começo da chave (prefixo), nunca a chave."""

    _SELECT = """
        SELECT c.id_chave, c.nome, c.papel, c.id_quarto, q.codigo AS quarto, c.prefixo, c.criada_em, c.revogada_em
          FROM chave_api c
          LEFT JOIN quarto q USING (id_quarto)
    """

    def __init__(self, con: Connection):
        self.con = con

    def inserir(self, nome: str, papel: str, id_quarto: int | None, resumo: str, prefixo: str) -> int:
        return self.con.execute(
            "INSERT INTO chave_api (nome, papel, id_quarto, hash, prefixo) VALUES (%s, %s, %s, %s, %s) "
            "RETURNING id_chave",
            (nome, papel, id_quarto, resumo, prefixo),
        ).fetchone()["id_chave"]

    def buscar(self, id_chave: int) -> dict | None:
        return self.con.execute(self._SELECT + " WHERE c.id_chave = %s", (id_chave,)).fetchone()

    def listar(self) -> list[dict]:
        return self.con.execute(self._SELECT + " ORDER BY c.id_chave").fetchall()

    def revogar(self, id_chave: int) -> int:
        """Revoga (a linha fica, para a auditoria); revogar de novo não muda a data. 0: a chave não existe."""
        return self.con.execute(
            "UPDATE chave_api SET revogada_em = COALESCE(revogada_em, now()) WHERE id_chave = %s", (id_chave,)
        ).rowcount

    def valida(self, resumo: str) -> dict | None:
        """A chave com esse SHA-256, se não estiver revogada: id, papel e quarto."""
        return self.con.execute(
            "SELECT id_chave, papel, id_quarto FROM chave_api WHERE hash = %s AND revogada_em IS NULL", (resumo,)
        ).fetchone()
