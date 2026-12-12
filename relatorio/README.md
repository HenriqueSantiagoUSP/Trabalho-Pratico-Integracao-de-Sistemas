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
| Entrega | e-Disciplinas, individual (ZIP por aluno) |
| Repositório | https://github.com/HenriqueSantiagoUSP/Trabalho-Pratico-Integracao-de-Sistemas |

## Equipe

A mesma da tarefa python sql e do projeto integrativo:

| Nome | NUSP |
|---|---|
| Dimitri de Moura Garcia | 16862224 (confirmado; a tarefa python sql foi entregue com o número errado, `1682224`) |
| Henrique Guimarães Margarido | 5797753 |
| Henrique Santiago | 16872729 |

Ordem no nome do PDF e no relatório: **alfabética**, a da tabela acima (definida em 2026-12-04). O PDF entregue é
[`Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf`](Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf), o mesmo nos três ZIPs.

## O que o enunciado pede

| Quesito | Pedido | Onde é atendido | Situação |
|---|---|---|---|
| §1 Objetivo | ecossistema ligado ao projeto integrativo, com bancos de dados, serviços REST e contêineres, simulando a coleta e a transmissão de dados de um sensor ou controlador | todo o repositório; [`docs/arquitetura.md`](../docs/arquitetura.md) | atendido (2026-12-04) |
| §2 Controlador simulado | dados em SQLite; script Python lê e envia com **HTTPie** (obrigatório); Faker opcional | `controlador/` (RE01–RE03, RE06) | atendido (2026-12-03) |
| §2 Aplicação servidora | API REST em Python com Flask que recebe, processa e armazena | `api/` (RE04) | atendido (2026-12-04) |
| §2 Banco da aplicação | relacional, preferencialmente PostgreSQL | serviço `db`, `sql/` (RE05) | atendido (2026-12-03) |
| §2 Docker Compose | no mínimo 3 contêineres: controlador, API, banco | `docker-compose.yml` (RE07) | atendido (2026-12-03): 4 contêineres; desde 2026-12-12, 6 (mais o painel e o expurgo) |
| §2 Chave de API | obrigatória nas requisições; usuário e controle de acesso a critério do grupo | `api/servidor/autenticacao.py` (RE08, RE09; decisão D3): chave por papel, 401 e 403 | atendido (2026-12-04); desde 2026-12-12, 429 depois de chaves erradas demais |
| §3 Repositório | um único repositório GitHub; uma subpasta por aplicação (código, `Dockerfile`, `requirements.txt`); subpasta de SQLs com a criação de cada banco; na raiz `docker-compose.yml`, `README.md`, `.env-example` e scripts auxiliares | estrutura do repositório (RE10–RE13) | atendido (2026-12-04): https://github.com/HenriqueSantiagoUSP/Trabalho-Pratico-Integracao-de-Sistemas |
| §3 README | sistema, tecnologias, como reproduzir, exemplos HTTPie | [`README.md`](../README.md) (RE14) | atendido (2026-12-04): exemplos rodados contra o Compose; reprodução limpa a partir de um clone |
| §3 `.env-example` | só os nomes das variáveis, valores em branco (`API_KEY=`); sem `.env` nem credenciais no GitHub | raiz; `.gitignore` (RE15, RE16) | atendido; conferido por `tests/test_seguranca.py` e antes do push |
| §4 Relatório | PDF de no máximo 5 páginas: link do GitHub e descrição; MER dos bancos; diagrama de arquitetura (aplicações, contêineres, bancos, interfaces, protocolos); endpoints (métodos, finalidades, autenticação) e fluxo de armazenamento local e transmissão do controlador | [`Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf`](Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf) (RE18–RE22) | pronto (2026-12-04): 4 páginas, com o link do repositório; refeito em 2026-12-08 com as melhorias: 5 páginas; de novo em 2026-12-12 (expurgo, 429, nome completo do Dimitri): 5 páginas |
| §4 Entrega | ZIP individual com o `.env` preenchido e o PDF; o mesmo PDF em todos os ZIPs | RE17, RE23 | pronto (2026-12-04): os três ZIPs em `entrega/` (fora do git), cada um com o `.env` e o mesmo PDF; refeitos em 2026-12-08 (relatório novo; `.env` com as 14 variáveis) e em 2026-12-12 (relatório novo; `.env` com as 16 variáveis; o do Dimitri como `Dimitri_de_Moura_Garcia.zip`); falta cada integrante enviar o seu |
| §5 Avaliação | integração, arquitetura, bancos de dados, API REST, uso da chave de API, simulação do controlador, conteinerização, documentação e reprodutibilidade | mapa em [`docs/requisitos.md`](../docs/requisitos.md#critérios-de-avaliação-enunciado-5) | — |

## Nomes dos arquivos da entrega

- **PDF:** `Trabalho_Pratico_Fundamentos_Piloto_A_NUSP1_NUSP2_NUSP3.pdf`, com os NUSPs de todos os integrantes na
  mesma ordem em todas as submissões. Nome **e conteúdo** idênticos nos três ZIPs.
- **ZIP:** `Nome_Completo_Do_Aluno.zip`, individual, com o `.env` preenchido e o PDF.
- O `.env` e os ZIPs **nunca** vão para o git (`.gitignore`).

## Conteúdo do relatório (até 5 páginas) e de onde ele sai

| Seção | Fonte no repositório |
|---|---|
| Link do GitHub e descrição do sistema | [`README.md`](../README.md), [`docs/arquitetura.md`](../docs/arquitetura.md); o link é a macro `\repositorio` no topo de `relatorio.tex` |
| MER do PostgreSQL e do SQLite | gerados dos DDLs de `sql/` por `gerar_mer.py` (TikZ, notação da aula 4.2) |
| Diagrama de arquitetura | o Mermaid de [`docs/arquitetura.md`](../docs/arquitetura.md), exportado para `figuras/arquitetura.png` por `exportar_figura.py` |
| Endpoints e autenticação | [`docs/api.md`](../docs/api.md) |
| Fluxo de armazenamento local e transmissão | [`docs/arquitetura.md`](../docs/arquitetura.md#fluxo-do-controlador-armazenamento-local-e-transmissão) |

Formato (decisão D8, [`docs/decisoes.md`](../docs/decisoes.md#abordagem-2026-12-03)): LaTeX, compilado com o
MiKTeX. Para gerar de novo (da raiz do repositório):
```
python relatorio/gerar_mer.py           # se sql/ mudou: refaz mer_postgres.tex e mer_sqlite.tex
python relatorio/exportar_figura.py     # se o diagrama de docs/arquitetura.md mudou (abre-se a página no navegador)
cd relatorio; latexmk
```
O `latexmkrc` desta pasta faz o `latexmk` compilar o `relatorio.tex` direto para `Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf`:
é o único PDF do relatório, o versionado e o posto nos ZIPs, sem cópia nem outro arquivo com o mesmo conteúdo. Os
auxiliares da compilação (`.aux`, `.log`, `.fls`, `.fdb_latexmk`, `.out`) ficam fora do git.

Antes da entrega: preencher `\repositorio` (o link) e conferir a ordem da equipe em `\equipe`, no topo de
`relatorio.tex`; compilar; refazer os três ZIPs.

## Arquivos desta pasta

| Arquivo | O quê |
|---|---|
| [`enunciado.pdf`](enunciado.pdf) | enunciado do trabalho (versionado) |
| `relatorio.tex`; [`Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf`](Trabalho_Pratico_Fundamentos_Piloto_A_16862224_5797753_16872729.pdf) | o relatório: a fonte e o PDF entregue, gerado direto com esse nome |
| `latexmkrc` | a configuração do `latexmk`: compila o `relatorio.tex` para o PDF de nome padrão |
| `gerar_mer.py`, `mer_postgres.tex`, `mer_sqlite.tex` | o MER, gerado dos DDLs (não edite os `.tex` à mão) |
| `exportar_figura.py`, `figuras/arquitetura.png` | a figura da arquitetura, exportada do Mermaid de `docs/` |
