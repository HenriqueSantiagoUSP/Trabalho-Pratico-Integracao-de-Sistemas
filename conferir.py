"""
Confere que tudo o que cada controlador guardou no SQLite chegou ao PostgreSQL (script auxiliar de execução).

Para cada controlador do Compose, compara item por item:
- toda leitura enviada (pelo id_origem) está no PostgreSQL, uma vez só;
- todo alerta enviado está no PostgreSQL, com o mesmo estado e o mesmo fim;
- nada rejeitado no SQLite (o que estiver pendente é só mostrado: o controlador envia na próxima rodada).

O PostgreSQL pode ter mais do que o SQLite: leituras e alertas enviados por outros clientes (a demonstração, um
HTTPie na mão), o que o expurgo da fila já tirou do SQLite (RETENCAO_FILA_DIAS) e alertas em que um cuidador mexeu
pela API (reconheceu, atendeu ou encerrou: o hub não fica sabendo). O script conta esses à parte, sem tratá-los
como erro.

Uso, com o sistema no ar (python subir.py): python conferir.py
Com os controladores rodando, sempre pode haver uma ou duas leituras recém-geradas esperando a próxima rodada.
"""

import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent

DO_SQLITE = (
    "import sqlite3, json; c = sqlite3.connect('/data/controlador.db'); print(json.dumps({"
    "'quarto': c.execute('select quarto from hub').fetchone()[0], "
    "'situacoes': dict(c.execute('select situacao, count(*) from leitura group by situacao').fetchall()), "
    "'situacoes_alertas': dict(c.execute('select situacao, count(*) from alerta group by situacao').fetchall()), "
    "'leituras': [r[0] for r in c.execute(\"select id_origem from leitura where situacao = 'enviada'\")], "
    "'alertas': c.execute(\"select id_origem, estado, fim from alerta where situacao = 'enviada'\").fetchall()}))"
)

DO_POSTGRES = """
select json_build_object(
  'leituras', (select coalesce(json_agg(l.id_origem), '[]') from leitura l join sensor s using (id_sensor)
               join quarto q using (id_quarto) where q.codigo = :'quarto'),
  'alertas', (select coalesce(json_agg(json_build_array(a.id_origem, a.estado,
                to_char(a.fim at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'), a.id_cuidador)), '[]')
              from alerta a join quarto q using (id_quarto) where q.codigo = :'quarto'))
"""


def rodar(*argumentos: str, entrada: str | None = None) -> str:
    processo = subprocess.run(argumentos, cwd=RAIZ, input=entrada, capture_output=True, text=True,
                              encoding="utf-8", check=False)
    if processo.returncode != 0:
        sys.exit(f"Falhou: {' '.join(argumentos[:5])}...\n{processo.stderr.strip()}\nO sistema está no ar? "
                 "(python subir.py)")
    return processo.stdout


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    env = dict(linha.split("=", 1) for linha in (RAIZ / ".env").read_text(encoding="utf-8").splitlines()
               if "=" in linha)
    servicos = [s for s in rodar("docker", "compose", "ps", "--services").split() if s.startswith("controlador")]
    if not servicos:
        sys.exit("Nenhum controlador rodando: suba o sistema com 'python subir.py'.")

    tudo_certo = True
    for servico in sorted(servicos):
        local = json.loads(rodar("docker", "compose", "exec", "-T", servico, "python", "-c", DO_SQLITE))
        remoto = json.loads(rodar("docker", "compose", "exec", "-T", "db", "psql", "-U", env["POSTGRES_USER"],
                                  "-d", env["POSTGRES_DB"], "-At", "-v", f"quarto={local['quarto']}",
                                  entrada=DO_POSTGRES))
        resolvidos_pela_api = {a[0] for a in remoto["alertas"] if a[3] is not None}   # com ação de um cuidador
        alertas_locais = {tuple(a) for a in local["alertas"] if a[0] not in resolvidos_pela_api}
        alertas_remotos = {tuple(a[:3]) for a in remoto["alertas"] if a[0] not in resolvidos_pela_api}
        pendentes = local["situacoes"].get("pendente", 0) + local["situacoes_alertas"].get("pendente", 0)
        rejeitados = local["situacoes"].get("rejeitada", 0) + local["situacoes_alertas"].get("rejeitada", 0)
        de_outros = len(set(remoto["leituras"]) - set(local["leituras"]))
        verificacoes = {
            "nada rejeitado no SQLite": rejeitados == 0,
            "toda leitura enviada está no PostgreSQL": set(local["leituras"]) <= set(remoto["leituras"]),
            "nenhuma leitura duplicada no PostgreSQL": len(remoto["leituras"]) == len(set(remoto["leituras"])),
            "todo alerta enviado está no PostgreSQL, com o mesmo estado e fim": alertas_locais <= alertas_remotos,
        }
        print(f"{servico} ({local['quarto']}): {len(local['leituras'])} leituras e {len(local['alertas'])} alertas "
              f"enviados; no PostgreSQL, {len(remoto['leituras'])} leituras ({de_outros} de outros clientes ou já "
              f"expurgadas do SQLite) e {len(remoto['alertas'])} alertas ({len(resolvidos_pela_api)} com ação de "
              f"cuidador pela API); "
              f"{pendentes} ainda pendente(s) no SQLite")
        for descricao, certo in verificacoes.items():
            print(f"  [{'ok' if certo else 'FALHOU'}] {descricao}")
            tudo_certo &= certo
    print("RESULTADO:", "tudo confere" if tudo_certo else "há diferenças (veja acima)")
    return 0 if tudo_certo else 1


if __name__ == "__main__":
    sys.exit(main())
