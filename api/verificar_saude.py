"""
Healthcheck do contêiner da API: GET /saude na própria API, sem importar a aplicação (é rodado a cada 3 s).

Com TLS ligado (TLS_CERTIFICADO definida), fala HTTPS. O certificado é conferido por quem usa a API (controladores,
painel); aqui, na própria máquina, só interessa saber se ela responde.
"""

import os
import ssl
import sys
import urllib.request

if os.environ.get("TLS_CERTIFICADO"):
    URL, CONTEXTO = "https://127.0.0.1:5000/saude", ssl._create_unverified_context()
else:
    URL, CONTEXTO = "http://127.0.0.1:5000/saude", None

try:
    urllib.request.urlopen(URL, timeout=3, context=CONTEXTO)
except OSError as erro:      # recusada, tempo esgotado, HTTP 5xx: ainda não está saudável
    sys.exit(f"API fora do ar: {erro}")
