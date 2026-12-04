# Controlador simulado: o hub de um quarto. Guarda as leituras num SQLite (volume em /data) e as envia à API com
# o HTTPie (instalado pelo requirements.txt). A estrutura do banco vem de sql/controlador_sqlite.sql, montado em
# /app/sql pelo docker-compose.yml (uma fonte só para o esquema).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY hub/ hub/
# /data é criado aqui, já do usuário app: o volume nomeado herda o dono na primeira montagem
RUN useradd --create-home app && mkdir /data && chown app /data
USER app

CMD ["python", "-m", "hub"]
