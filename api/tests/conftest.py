"""
Fixtures dos testes da API.

- cliente_sem_banco: a aplicação apontando para um banco que não existe. Serve para o que não depende do banco
  (chave de API, validação, erros de rota) e para o 503 do /saude. Testes no PC.
- cliente: a aplicação contra um PostgreSQL de verdade (TESTE_DATABASE_URL; sem ela, os testes que usam esta
  fixture são pulados). Cria um schema temporário com sql/api_postgres.sql e o cadastro inicial, e o apaga no fim.
"""

import os
import uuid
from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from servidor import criar_app
from servidor.cadastro_inicial import popular

CHAVE = "chave-de-teste"
DDL = (Path(__file__).resolve().parents[2] / "sql" / "api_postgres.sql").read_text(encoding="utf-8")
SEM_BANCO = "host=127.0.0.1 port=9 dbname=nada user=nada connect_timeout=1"   # porta 9: conexão recusada


@pytest.fixture
def chave():
    return CHAVE


@pytest.fixture
def cabecalho():
    return {"X-API-Key": CHAVE}


@pytest.fixture
def conninfo_sem_banco():
    return SEM_BANCO


@pytest.fixture(scope="module")
def app_sem_banco():
    app = criar_app(api_key=CHAVE, conninfo=SEM_BANCO)
    yield app
    app.extensions["pool"].close(timeout=0.5)   # o pool está tentando conectar: não espera a tentativa acabar


@pytest.fixture(scope="module")
def cliente_sem_banco(app_sem_banco):
    return app_sem_banco.test_client()


@pytest.fixture(scope="session")
def conninfo_teste():
    url = os.environ.get("TESTE_DATABASE_URL")
    if not url:
        pytest.skip("TESTE_DATABASE_URL não definida (teste de integração)")
    schema = f"teste_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(url, autocommit=True) as con:
        con.execute(f"CREATE SCHEMA {schema}")
        con.execute(f"SET search_path TO {schema}")
        con.execute(DDL)
        popular(con)
        try:
            yield make_conninfo(url, options=f"-c search_path={schema}")
        finally:
            con.execute(f"DROP SCHEMA {schema} CASCADE")


@pytest.fixture(scope="module")
def cliente(conninfo_teste):
    app = criar_app(api_key=CHAVE, conninfo=conninfo_teste)
    yield app.test_client()
    app.extensions["pool"].close()
