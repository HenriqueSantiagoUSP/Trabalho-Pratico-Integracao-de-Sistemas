# Painel de leitura: uma página Flask que consulta a API com a chave de consulta (só GET), servida pelo gunicorn.
# Não fala com o banco. Configuração por variáveis de ambiente (docker-compose.yml): API_URL, API_KEY, API_CA,
# FUSO_HORARIO, ATUALIZAR_A_CADA.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY visor/ visor/
RUN useradd --create-home app
USER app

EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "visor:criar_app()"]
