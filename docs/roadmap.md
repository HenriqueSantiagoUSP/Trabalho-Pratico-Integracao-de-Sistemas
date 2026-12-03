# Roadmap

Plano de implementação em fases, cada uma com critério de pronto. Em que fase estamos está em
[`estado.md`](estado.md), e o que falta em [`pendencias.md`](pendencias.md). Mudou o plano? Atualize este arquivo e
registre em [`decisoes.md`](decisoes.md).

As Fases 1 a 7 são **proposta** até as decisões D1–D9 ([`decisoes.md`](decisoes.md#em-aberto)) serem fechadas com o
grupo.

## Princípios que definem a ordem

1. **Contrato antes do código.** `api.md` e os DDLs de `sql/` (Fase 1) vêm antes de qualquer rota ou DAO.
2. **Caminho ponta a ponta cedo.** Uma leitura percorre controlador → HTTPie → API → PostgreSQL (Fase 2) antes de
   qualquer parte ser completada: o risco do trabalho está na integração (rede do Compose, ordem de subida, chave).
3. **Seguir as aulas.** O padrão do slide correspondente ([`aulas/README.md`](../aulas/README.md)); onde o slide não
   cobre, decidir e registrar em [`decisoes.md`](decisoes.md).
4. **Reaproveitar a tarefa python sql** em vez de reescrever; o porte para PostgreSQL está em
   [`decisoes.md`](decisoes.md#herdado-da-tarefa-python-sql).
5. **Sempre reproduzível.** A partir da Fase 2, toda fase termina com `docker compose up --build` funcionando a
   partir do zero.

## Fase 0 — Estrutura e documentação

- Git, `docs/`, índices de `relatorio/` e `aulas/`.

**Pronto quando:** qualquer integrante entende o trabalho, as regras e o próximo passo só pelos arquivos.

## Fase 1 — Contrato e modelo de dados

- Fechar D1–D5 e D7.
- `api.md`: rotas, payloads, códigos de status, autenticação, exemplos HTTPie.
- `banco.md`: MER do PostgreSQL e do SQLite (Mermaid), tipos e restrições.
- `sql/`: DDL do PostgreSQL (porte das 9 tabelas da tarefa + colunas de ingestão) e DDL do SQLite do controlador.
- Esqueleto uv: `pyproject.toml` na raiz (workspace com `api/` e `controlador/`), `.python-version` = 3.12, grupo
  `dev` (pytest, httpie, ruff), `uv.lock`; comando de exportar os `requirements.txt` documentado em `desenvolvimento.md`.

**Pronto quando:** os dois DDLs rodam limpos (PostgreSQL em contêiner e `sqlite3`), duas vezes seguidas num banco
vazio; `uv sync` e `uv run pytest` funcionam; o contrato foi revisado com o grupo.

## Fase 2 — Esqueleto ponta a ponta

- `docker-compose.yml` com `db`, `api` e `controlador`; `healthcheck`; `depends_on` por saúde; volumes nomeados;
  portas em `127.0.0.1`; `.env-example`.
- API: `GET /saude` (público), `POST /leituras` com API Key (`before_request`), gravação no PostgreSQL.
- Controlador: lê uma leitura do SQLite, envia com HTTPie e a marca como enviada.

**Pronto quando:** `docker compose up --build` com os volumes apagados grava a leitura no PostgreSQL (conferido por
consulta); a mesma requisição sem chave recebe 401.

## Fase 3 — Controlador completo

- Gerador: Faker + simulação do hub (temperatura em random walk, portas e presença em pares de eventos, alertas).
- Outbox: pendente → enviada ou rejeitada; nova tentativa com backoff para 5xx, timeout e erro de rede; UUID por
  leitura para o servidor deduplicar.
- Laço contínuo com intervalo configurável; logs legíveis.
- Testes no PC: montagem do comando HTTPie, decisão pelo código de saída, backoff.

**Pronto quando:** ponta a ponta com a API derrubada e religada no meio do envio, a contagem no PostgreSQL bate com
as linhas enviadas, sem duplicata (RNF03).

## Fase 4 — API completa

- Porte dos DAOs e das rotas da tarefa (D1, D2), com o mapeamento de erros por SQLSTATE.
- Consultas: listas com filtros, eventos por quarto, alertas ativos, relatórios.
- Cadastro inicial (D7).
- Testes: validação no PC; DAOs e rotas na integração (PostgreSQL na 5433).

**Pronto quando:** os testes passam e todas as rotas de `api.md` respondem como documentado.

## Fase 5 — Segurança e controle de acesso

- API Key conforme D3 (uma chave, ou chave por controlador e papel).
- Conferência: SQL parametrizado, `compare_digest`, segredos fora do git, portas em `127.0.0.1`.

**Pronto quando:** a matriz de testes de autenticação (401, 403, 2xx) passa e as buscas de segredos no histórico
voltam vazias.

## Fase 6 — Documentação de entrega

- README final: sistema, tecnologias, como reproduzir, exemplos HTTPie.
- Scripts auxiliares na raiz (subir, popular, demonstrar).
- Relatório de até 5 páginas (D8): link, descrição, MER, arquitetura, endpoints, fluxo do controlador.

**Pronto quando:** a reprodução limpa funciona seguindo só o README e todos os RE de
[`requisitos.md`](requisitos.md) estão atendidos.

## Fase 7 — Entrega

- Repositório no GitHub (conferência de atribuição e de segredos antes do primeiro push).
- PDF com o nome padrão; ZIP individual de cada integrante com `.env` + PDF.

**Pronto quando:** os ZIPs foram enviados no e-Disciplinas.

## Futuro (sem data)

- Envio em lote; chave por dispositivo com revogação; painel de leitura.
- Levar este esquema para a central do projeto integrativo, onde o "banco relacional da central" (PostgreSQL) é uma
  pendência.
