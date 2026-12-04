# Monitoramento de idosos em ILPI — integração de sistemas

Trabalho prático de **Fundamentos de Software e Arquitetura** (0323225, PSI, Escola Politécnica da USP). É um
ecossistema de software ligado ao projeto integrativo do grupo, uma rede de sensores para monitoramento não invasivo
de idosos em ILPIs (Instituições de Longa Permanência para Idosos).

Dois **controladores simulados**, um por quarto, fazem o papel do hub do quarto. Cada um:
1. gera leituras de portas, presença e temperatura, e alertas (queda, pedido de ajuda, temperatura…), com o Faker;
2. guarda o que gera num **SQLite** local;
3. envia tudo, com o **HTTPie**, para uma **API REST em Flask**, que valida a **chave de API** e grava no
   **PostgreSQL**.

Cada parte roda no seu contêiner, orquestradas pelo **Docker Compose**.

```
┌──────────────────────┐   HTTPie: POST /leituras     ┌──────────────────────┐   SQL    ┌──────────────┐
│ controlador          │   cabeçalho X-API-Key        │ api                  │ ───────► │ db           │
│ gerador → SQLite     │ ───────────────────────────► │ Flask                │          │ PostgreSQL   │
│ (outbox) → envio     │   HTTP/JSON                  │ valida, grava, lista │          │              │
└──────────────────────┘                              └──────────────────────┘          └──────────────┘
```

> **Em construção** (entrega em 2026-12-09). O sistema funciona de ponta a ponta no Compose: controladores, leituras,
> alertas, cadastro, consultas, relatórios e chaves de API por papel. Falta a documentação de entrega. Em que etapa estamos:
> [`docs/estado.md`](docs/estado.md). O que falta: [`docs/pendencias.md`](docs/pendencias.md).

## Estrutura

```
.
├── api/                 aplicação servidora Flask (servidor/), Dockerfile, requirements.txt, testes
├── controlador/         controlador simulado (hub/): SQLite, envio com HTTPie; Dockerfile, requirements.txt, testes
├── sql/                 criação da estrutura de cada banco (PostgreSQL e SQLite)
├── tests/               testes dos DDLs de sql/ (pytest)
├── docs/                documentação: contrato da API, bancos, arquitetura, estado, pendências, ...
├── relatorio/           enunciado, índice da entrega e relatório
├── aulas/               slides da disciplina (fora do git); índice em aulas/README.md
├── docker-compose.yml   os contêineres: db, api, controlador-101 e controlador-102
├── .env-example         nomes das variáveis de ambiente, sem valores
└── pyproject.toml       dependências de desenvolvimento (uv); uv.lock fixa as versões
```

## Tecnologias

*A preencher na Fase 6.* Previstas: Python 3.12, Flask, PostgreSQL, SQLite, HTTPie, Faker, Docker Compose, uv
(desenvolvimento).

## Como reproduzir

*Versão provisória; a final vem na Fase 6.* Pré-requisito: Docker com Compose.

1. Copie o `.env-example` para `.env` e preencha `API_KEY`, `POSTGRES_DB`, `POSTGRES_USER` e `POSTGRES_PASSWORD`;
   de preferência também `API_KEY_CONTROLADOR` e `API_KEY_CONSULTA` (chaves por papel). As outras podem ficar em
   branco.
2. `docker compose up --build -d`
3. `docker compose logs -f controlador-101`: o controlador grava 1 h de histórico fictício no SQLite e o envia à API
   com o HTTPie (`enviada (HTTP 201)`); depois, a cada 10 s, novas leituras e, de vez em quando, alertas.

Comandos do dia a dia (parar, recomeçar do zero, conferir os bancos) em
[`docs/desenvolvimento.md`](docs/desenvolvimento.md#docker-compose).

## Exemplos de requisições HTTPie

*A preencher na Fase 6*, a partir do contrato em [`docs/api.md`](docs/api.md).

## Documentação

- [`docs/estado.md`](docs/estado.md): em que etapa estamos e como cada coisa foi verificada.
- [`docs/pendencias.md`](docs/pendencias.md): o que falta fazer.
- [`docs/roadmap.md`](docs/roadmap.md): o plano em fases.
- [`docs/api.md`](docs/api.md): contrato da API (rotas, payloads, códigos, chave de API).
- [`docs/banco.md`](docs/banco.md): MER do PostgreSQL e do SQLite.
- [`docs/arquitetura.md`](docs/arquitetura.md): componentes, contêineres, protocolos e fluxo do controlador.
- [`docs/requisitos.md`](docs/requisitos.md): o enunciado como lista verificável.
- [`docs/decisoes.md`](docs/decisoes.md): decisões e o porquê de cada uma.
- [`docs/desenvolvimento.md`](docs/desenvolvimento.md): como o grupo trabalha: regras, git, ambiente e comandos.
- [`relatorio/README.md`](relatorio/README.md): enunciado, entrega e equipe.
- [`aulas/README.md`](aulas/README.md): índice dos slides e onde cada um se aplica.
