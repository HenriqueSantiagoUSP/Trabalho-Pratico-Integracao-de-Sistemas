# Relatório e entrega

Índice do enunciado e da entrega. O enunciado completo está em [`enunciado.pdf`](enunciado.pdf); cada exigência
virou um requisito verificável em [`docs/requisitos.md`](../docs/requisitos.md), e o que falta está em
[`docs/pendencias.md`](../docs/pendencias.md). Antes de implementar algo de uma entrega, leia a seção correspondente.

## Disciplina

| | |
|---|---|
| Disciplina | 0323225 – Fundamentos de Software e Arquitetura (Departamento de Engenharia de Sistemas Eletrônicos, PSI, Escola Politécnica da USP) |
| Trabalho | Trabalho Prático – Integração de Sistemas |
| Turma | Piloto A (do padrão de nome do PDF) |
| Prazo | **quarta, 2026-12-09** |
| Entrega | e-Disciplinas, individual (ZIP por aluno) |

## Equipe

A mesma da tarefa python sql e do projeto integrativo:

| Nome | NUSP |
|---|---|
| Dimitri Garcia | 16862224 (confirmado; a tarefa python sql foi entregue com o número errado, `1682224`) |
| Henrique Guimarães Margarido | 5797753 |
| Henrique Santiago | 16872729 |

A **ordem** dos NUSPs no nome do PDF ainda não foi definida e tem de ser a mesma nas três submissões. Para
referência, a tarefa python sql usou Dimitri, Henrique Santiago, Henrique G. Margarido.

## O que o enunciado pede

| Quesito | Pedido | Onde é atendido | Situação |
|---|---|---|---|
| §1 Objetivo | ecossistema ligado ao projeto integrativo, com bancos de dados, serviços REST e contêineres, simulando a coleta e a transmissão de dados de um sensor ou controlador | todo o repositório; [`docs/arquitetura.md`](../docs/arquitetura.md) | pendente |
| §2 Controlador simulado | dados em SQLite; script Python lê e envia com **HTTPie** (obrigatório); Faker opcional | `controlador/` (RE01–RE03, RE06) | pendente |
| §2 Aplicação servidora | API REST em Python com Flask que recebe, processa e armazena | `api/` (RE04) | pendente |
| §2 Banco da aplicação | relacional, preferencialmente PostgreSQL | serviço `db`, `sql/` (RE05) | pendente |
| §2 Docker Compose | no mínimo 3 contêineres: controlador, API, banco | `docker-compose.yml` (RE07) | pendente |
| §2 Chave de API | obrigatória nas requisições; usuário e controle de acesso a critério do grupo | `api/servidor/autenticacao.py` (RE08, RE09; decisão D3): chave por papel, 401 e 403 | atendido (2026-12-04) |
| §3 Repositório | um único repositório GitHub; uma subpasta por aplicação (código, `Dockerfile`, `requirements.txt`); subpasta de SQLs com a criação de cada banco; na raiz `docker-compose.yml`, `README.md`, `.env-example` e scripts auxiliares | estrutura do repositório (RE10–RE13) | pendente |
| §3 README | sistema, tecnologias, como reproduzir, exemplos HTTPie | [`README.md`](../README.md) (RE14) | pendente |
| §3 `.env-example` | só os nomes das variáveis, valores em branco (`API_KEY=`); sem `.env` nem credenciais no GitHub | raiz; `.gitignore` (RE15, RE16) | pendente |
| §4 Relatório | PDF de no máximo 5 páginas: link do GitHub e descrição; MER dos bancos; diagrama de arquitetura (aplicações, contêineres, bancos, interfaces, protocolos); endpoints (métodos, finalidades, autenticação) e fluxo de armazenamento local e transmissão do controlador | esta pasta (RE18–RE22) | pendente |
| §4 Entrega | ZIP individual com o `.env` preenchido e o PDF; o mesmo PDF em todos os ZIPs | RE17, RE23 | pendente |
| §5 Avaliação | integração, arquitetura, bancos de dados, API REST, uso da chave de API, simulação do controlador, conteinerização, documentação e reprodutibilidade | mapa em [`docs/requisitos.md`](../docs/requisitos.md#critérios-de-avaliação-enunciado-5) | — |

## Nomes dos arquivos da entrega

- **PDF:** `Trabalho_Pratico_Fundamentos_Piloto_A_NUSP1_NUSP2_NUSP3.pdf`, com os NUSPs de todos os integrantes na
  mesma ordem em todas as submissões. Nome **e conteúdo** idênticos nos três ZIPs.
- **ZIP:** `Nome_Completo_Do_Aluno.zip`, individual, com o `.env` preenchido e o PDF.
- O `.env` e os ZIPs **nunca** vão para o git (`.gitignore`).

## Conteúdo do relatório (até 5 páginas) e de onde ele sai

| Seção | Fonte no repositório |
|---|---|
| Link do GitHub e descrição do sistema | [`README.md`](../README.md), [`docs/arquitetura.md`](../docs/arquitetura.md) |
| MER do PostgreSQL e do SQLite | [`docs/banco.md`](../docs/banco.md) e `sql/` |
| Diagrama de arquitetura | [`docs/arquitetura.md`](../docs/arquitetura.md) e `docker-compose.yml` |
| Endpoints e autenticação | [`docs/api.md`](../docs/api.md) |
| Fluxo de armazenamento local e transmissão | [`docs/arquitetura.md`](../docs/arquitetura.md#fluxo-do-controlador-armazenamento-local-e-transmissão) |

Formato (decisão D8, [`docs/decisoes.md`](../docs/decisoes.md#abordagem-2026-12-03)): relatório em LaTeX, com o MER e
a arquitetura vindos dos diagramas Mermaid de `docs/`. Como exportar as figuras fica para a Fase 6.

## Arquivos desta pasta

| Arquivo | O quê |
|---|---|
| [`enunciado.pdf`](enunciado.pdf) | enunciado do trabalho (versionado) |
| *(Fase 6)* | fonte do relatório e o PDF final |
