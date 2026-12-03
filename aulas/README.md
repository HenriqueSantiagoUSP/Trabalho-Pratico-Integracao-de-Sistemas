# Aulas

Slides da disciplina 0323225 – Fundamentos de Software e Arquitetura. **Os PDFs ficam só no disco de cada um**
(material dos professores, fora do git); este índice é versionado. Antes de escrever código de Flask, API Key,
DAO/SQL, Dockerfile ou Compose, leia o slide indicado e siga o padrão dele (regra de [`docs/desenvolvimento.md`](../docs/desenvolvimento.md)).
Slide novo: acrescente a linha.

## Índice

| Arquivo | Págs. | Assunto | Onde se aplica no trabalho |
|---|---|---|---|
| `aula1.1.pdf` | 24 | Sistemas de software, do problema à arquitetura: sistema = partes + relações + fronteira; decompor, separar, abstrair; diagrama de blocos e de contexto (exemplo: estação meteorológica com sensores e armazenamento externo) | diagrama de arquitetura do relatório; [`docs/arquitetura.md`](../docs/arquitetura.md) |
| `aula1.2.pdf` | 53 | Engenharia de Software Moderna (Valente), cap. 1: requisitos funcionais × não funcionais, testes automatizados e pirâmide de testes, manutenção, métodos ágeis | [`docs/requisitos.md`](../docs/requisitos.md); estratégia de testes |
| `aula2.1.pdf` | 56 | Python para quem vem de C/C++: tipos, coleções, funções, `venv` e `pip` | base do código Python |
| `aula3.1.pdf` | 19 | Python OO, módulos, arquivos, exceções, type hints, PEP 8, `if __name__ == "__main__"` | entidades POO; estilo do código |
| `aula4.1.pdf` | 33 | Bancos de dados (Silberschatz, cap. 1): por que um SGBD, modelo E-R, esquema × instância, arquiteturas de 2 e 3 camadas | justificativa do PostgreSQL; arquitetura em 3 camadas |
| `aula4.2.pdf` | 32 | Modelo relacional (cap. 2): chaves (super, candidata, primária, estrangeira), diagrama de esquema (PK sublinhada, setas das FKs), álgebra relacional | notação do MER no relatório |
| `aula5.1.pdf` | 62 | SQL (cap. 3): tipos, `create table` com PK e FK, DML, junções, agregação, subconsultas | DDLs em `sql/`; consultas dos DAOs |
| `aula5.2.pdf` | 58 | SQL intermediário (cap. 4): junções externas, visões, transações, restrições (`not null`, `unique`, `check`, `on delete`), `date`/`timestamp`, índices, `grant` | restrições, índices e transações do esquema |
| `aula6.1.pdf` | 32 | Python + SQL: SGBD × SQL × driver, SQLite e `sqlite3` (DB-API), injeção de SQL e consultas parametrizadas, POO + DAO, Faker `pt_BR`; "sem Pandas e sem SQLAlchemy" | SQLite do controlador; DAOs; gerador Faker |
| `aula7.1.pdf` | 124 | Arquitetura (Valente, cap. 7): camadas, 3 camadas, MVC, monolito × microsserviços (cada serviço com o próprio banco; banco compartilhado "não recomendado"), filas, pub/sub | [`docs/arquitetura.md`](../docs/arquitetura.md): um banco por serviço |
| `aula7.2.pdf` | 22 | Redes, aplicações web: HTTP sobre TCP, sem estado, formato da requisição, métodos e códigos de status | protocolo entre os contêineres |
| `aula7.3.pdf` | 18 | REST básico: recursos e URIs, CRUD × POST/GET/PUT/DELETE, cabeçalhos, corpo JSON, códigos 200/201/400/403/404/500; o `id` é gerado pela API | contrato da API (`docs/api.md`, Fase 1) |
| `aula8.1.pdf` | 32 | **REST e Flask**: CRUD → SQL → HTTP, rotas, parâmetros de caminho e de consulta, corpo JSON, códigos por método, arquitetura rotas → DAO → conexão; **HTTPie** na demonstração; Peewee opcional | estrutura da API; exemplos HTTPie do README |
| `aula9.1.pdf` | 102 | Requisitos (Valente, cap. 3): histórias de usuário, critérios de aceitação, Definition of Done | critérios "Pronto quando" do [`docs/roadmap.md`](../docs/roadmap.md) |
| `aula9.2.pdf` | 73 | Modelos (Valente, cap. 4): UML como esboço; diagramas de classes, pacotes, sequência e atividades; "não confundir diagrama de classes com diagrama ER" (exemplo em pé de galinha) | MER e diagramas do relatório |
| `aula11.1.pdf` | 35 | **Autenticação e autorização**: menor privilégio, RBAC, HTTP Basic com Flask-HTTPAuth, 401 × 403, JWT; **API Key para clientes máquina** (sensor), chave por sensor e matriz de permissões | autenticação da API (decisão D3) |
| `aula12.1.pdf` | 80 | **Infraestrutura**: servidor web × de aplicação (Nginx → Gunicorn → Flask), virtualização, nuvem, **Docker** (imagem, contêiner, portas, volumes), Dockerfile, Flask-SQLAlchemy com `DATABASE_URL`, **Compose** com `api` + `db` | Dockerfiles, `docker-compose.yml`, gunicorn (D6) |

Não há aula específica de MER: a notação vem da 4.2 (diagrama de esquema) e da 9.2 (ER em pé de galinha).

## Padrões a seguir, por tema

**Flask (aula 8.1)**
- Rotas com `@app.get`, `@app.post` etc., retornando `dict`/`list`, que o Flask serializa (o slide não usa
  `jsonify`); erros com `({"erro": "..."}, código)`.
- Códigos por método:

  | Método | Sucesso | Erros comuns |
  |---|---|---|
  | GET | 200 | 404 |
  | POST | 201 | 400 (JSON inválido), 409 (duplicado) |
  | PUT | 200 ou 204 | 400, 404 |
  | DELETE | 204 | 404 |

- Corpo lido com `request.get_json(silent=True)` e verificado (`isinstance(dados, dict)`; senão, 400).
- Recursos com nomes em português, no plural e em minúsculas (`/alunos`, `/medicoes`); sem versão na URL.
- Camadas: rotas (HTTP/JSON) → DAO (SQL) → módulo de conexão.

**API Key (aula 11.1, slides 28–33)**
- Cabeçalho `X-API-Key`; a chave vem da variável de ambiente `API_KEY`.
- Conferência global em `@app.before_request`, com comparação em tempo constante (`compare_digest`, de `hmac` ou
  `secrets`); 401 se faltar ou estiver errada. O slide não trata `API_KEY` ausente: falhe na partida se ela não
  estiver definida.
- 401 = credencial ausente ou inválida; 403 = credencial válida sem permissão para a operação; 404 = recurso
  inexistente.
- Processo automático não usa senha de administrador. Uma chave por sensor permite identificar, restringir e revogar;
  o slide 33 mostra a matriz: cada sensor só envia a própria medição, o painel só consulta, ninguém apaga.

**SQL e DAO (aulas 6.1 e 8.1)**
- `sqlite3` da biblioteca padrão, SQL explícito, uma classe DAO por entidade, entidades sem SQL.
- Sempre placeholders (`?` no SQLite; `%s` no psycopg), nunca f-string com valor. Nome de coluna dinâmico só por
  lista de permitidos.
- Faker: `Faker("pt_BR")` gera, o DAO persiste ("o Faker gera dados; o SQLite armazena").

**Docker e Compose (aula 12.1, slides 61–74)**
- Dockerfile: `FROM python:3.12-slim`, `WORKDIR /app`, `COPY requirements.txt`, `RUN pip install --no-cache-dir -r
  requirements.txt`, `COPY` do código, `EXPOSE 5000`, `CMD` em forma de lista. O slide sobe com `flask run
  --host=0.0.0.0`; em produção, gunicorn atrás de um servidor web.
- Compose: porta publicada só em `127.0.0.1` (`127.0.0.1:8080:5000`), volume nomeado para os dados, banco
  escolhido por `DATABASE_URL`. Comandos: `docker compose up -d --build`, `ps`, `logs <serviço>`, `down` e
  `down -v` (este apaga os volumes).
- Entre contêineres, o nome do serviço é o endereço (`db`, `api`).

## O que os slides não cobrem

Decida e registre em [`docs/decisoes.md`](../docs/decisoes.md):
- **HTTPie chamado de dentro do Python** (o slide só mostra `http GET localhost:5000/alunos` no terminal). A
  sintaxe usual é:
  - `Cabeçalho:valor` para cabeçalhos;
  - `campo=texto` para string JSON;
  - `campo:=23.5` para número ou booleano JSON;
  - `--ignore-stdin` em contêiner sem terminal;
  - `--check-status` para o código de saída refletir o status HTTP.
- Driver do PostgreSQL (psycopg) e formato da URL de conexão.
- `healthcheck`, `depends_on`, `env_file` e redes no Compose.
- App factory e blueprints (a aula 11.1 só insinua um `api` separado do `app`).
- uv, logging e framework de testes (a 1.2 e a 9.1 pedem testes automatizados, mas não mostram ferramenta).

Referência externa citada na aula 8.1: o repositório `vinixnan/ExemploFlask` (Flask + DAO + SQLite).
