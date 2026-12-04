# Roadmap

Plano de implementação em fases, cada uma com critério de pronto. Em que fase estamos está em
[`estado.md`](estado.md), e o que falta em [`pendencias.md`](pendencias.md). Mudou o plano? Atualize este arquivo e
registre em [`decisoes.md`](decisoes.md).

As decisões que orientam as fases (D1–D9) estão em [`decisoes.md`](decisoes.md#abordagem-2026-12-03).
**Entrega: quarta, 2026-12-09.**

## Calendário até a entrega

| Dia | Meta |
|---|---|
| qui 03/12 | Fases 0 e 1: estrutura, decisões, contrato, MER, DDLs, esqueleto uv |
| sex 04/12 | Fase 2: esqueleto ponta a ponta no Compose (feita na quinta, 03/12) |
| sáb 05/12 | Fase 3: controlador completo (feita na quinta, 03/12) |
| dom 06/12 | Fase 4: API completa (feita na madrugada de sexta, 04/12) |
| seg 07/12 | Fase 5 (segurança) e começo da Fase 6 (README, scripts) |
| ter 08/12 | Fase 6: relatório e reprodução limpa (feita na sexta, 04/12); Fase 7: repositório no GitHub |
| qua 09/12 | Fase 7: PDF final e ZIPs enviados (repositório no GitHub, PDF e ZIPs prontos na sexta, 04/12; falta o envio) |

Se uma fase atrasar, corta-se nesta ordem: a parte opcional de D3 (papéis e 403), os relatórios da API, o segundo
controlador (D9). Nada do que o enunciado exige entra nessa lista.

## Princípios que definem a ordem

1. **Contrato antes do código.** [`api.md`](api.md) e os DDLs de `sql/` (Fase 1) vêm antes de qualquer rota ou DAO.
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

- Decisões D1–D9.
- [`api.md`](api.md): rotas, payloads, códigos de status, autenticação, exemplos HTTPie.
- [`banco.md`](banco.md): MER do PostgreSQL e do SQLite (Mermaid), tipos e restrições.
- `sql/`: DDL do PostgreSQL (porte das 9 tabelas da tarefa + colunas de ingestão) e DDL do SQLite do controlador.
- Esqueleto uv: `pyproject.toml` na raiz (um grupo de dependências por aplicação), `.python-version` = 3.12, grupo
  `dev` (pytest, httpie, ruff), `uv.lock`, os dois `requirements.txt` exportados; comandos em
  [`desenvolvimento.md`](desenvolvimento.md#python-com-uv).

**Pronto quando:** os dois DDLs rodam limpos (PostgreSQL em contêiner e SQLite), duas vezes seguidas; `uv sync` e
`uv run pytest` funcionam; o contrato foi revisado pelo grupo.

## Fase 2 — Esqueleto ponta a ponta

- `docker-compose.yml` com `db`, `api` e um `controlador`; `healthcheck`; `depends_on` por saúde; volumes nomeados;
  portas em `127.0.0.1`; `.env-example`.
- API: `GET /saude` (público), `POST /leituras` com API Key (`before_request`), gravação no PostgreSQL; `flask popular`
  com o cadastro mínimo (ILPI, quartos e sensores dos controladores).
- Controlador: cria o SQLite pelo DDL, grava uma leitura, envia com HTTPie e a marca como enviada.

**Pronto quando:** `docker compose up --build` com os volumes apagados grava a leitura no PostgreSQL (conferido por
consulta); a mesma requisição sem chave recebe 401.

## Fase 3 — Controlador completo

- Gerador: Faker + simulação do hub (temperatura em random walk, portas e presença em pares de eventos, alertas).
- Outbox: pendente → enviada ou rejeitada; nova tentativa com backoff para 5xx, timeout e erro de rede; UUID por
  leitura para o servidor deduplicar; alertas com upsert.
- Laço contínuo com intervalo configurável; logs legíveis.
- Segundo controlador (outro quarto) no Compose (D9).
- `POST /alertas` na API (adiantado da Fase 4: os alertas do controlador dependem dele).
- Testes no PC: montagem do comando HTTPie, decisão pelo código de saída, backoff.

**Pronto quando:** ponta a ponta com a API derrubada e religada no meio do envio, a contagem no PostgreSQL bate com
as linhas enviadas, sem duplicata (RNF03).

## Fase 4 — API completa

- Porte dos DAOs e das rotas da tarefa (D1, D2), com o mapeamento de erros por SQLSTATE.
- Consultas com filtros, leituras por quarto, resolução de alertas, relatórios (`POST /alertas` foi feito na Fase 3).
- Cadastro inicial completo com Faker (cuidadores e uma segunda ILPI; os idosos e as pulseiras dos quartos dos
  controladores entraram na Fase 3; D7).
- Testes: validação no PC; DAOs e rotas na integração (PostgreSQL na 5433).

**Pronto quando:** os testes passam e todas as rotas de [`api.md`](api.md) respondem como documentado.

## Fase 5 — Segurança e controle de acesso

- Conferência da API Key (D3): sem chave, chave errada, chave certa; papéis e 403 só se sobrar tempo.
- Conferência: SQL parametrizado, `compare_digest`, segredos fora do git, portas em `127.0.0.1`.

**Pronto quando:** a matriz de testes de autenticação passa e a busca de segredos no histórico volta vazia.

## Fase 6 — Documentação de entrega

- README final: sistema, tecnologias, como reproduzir, exemplos HTTPie.
- Scripts auxiliares na raiz (subir, popular, demonstrar).
- Relatório em LaTeX de até 5 páginas (D8): link, descrição, MER, arquitetura, endpoints, fluxo do controlador.

**Pronto quando:** a reprodução limpa funciona seguindo só o README e todos os RE de
[`requisitos.md`](requisitos.md) estão atendidos.

## Fase 7 — Entrega

- Repositório no GitHub (conferência de segredos antes do primeiro push).
- PDF com o nome padrão; ZIP individual de cada integrante com `.env` + PDF.

**Pronto quando:** os ZIPs foram enviados no e-Disciplinas.

## Futuro (sem data)

- Envio em lote; chave por dispositivo com revogação; painel de leitura.
- Levar este esquema para a central do projeto integrativo, onde o "banco relacional da central" (PostgreSQL) é uma
  pendência.
