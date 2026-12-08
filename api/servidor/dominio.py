"""
Valores do domínio que a API confere antes de gravar.

São os mesmos das restrições CHECK de sql/api_postgres.sql e do protocolo do projeto integrativo; o banco recusaria
de qualquer jeito, mas conferir aqui dá uma mensagem de erro clara (docs/api.md).
"""

TIPOS_SENSOR = ("porta", "presenca", "temperatura")

# estados possíveis de cada tipo de sensor que informa estado (a temperatura informa valor)
ESTADOS_POR_TIPO = {
    "porta": ("aberta", "fechada"),
    "presenca": ("detectada", "livre"),
}

# faixa aceita para a temperatura, em °C (a do LM35)
TEMPERATURA_MINIMA = -40.0
TEMPERATURA_MAXIMA = 125.0

TIPOS_ALERTA = ("queda", "ajuda", "saida_noturna", "banheiro_prolongado", "inatividade", "temperatura",
                "pulseira_offline", "bateria_baixa")
# todos os estados de um alerta; "reconhecido" só a API marca (um cuidador viu e está a caminho)
ESTADOS_ALERTA = ("ativo", "reconhecido", "resolvido", "cancelado")
ESTADOS_DO_HUB = ("ativo", "resolvido", "cancelado")      # os que o hub informa (protocolo do projeto)
ESTADOS_EM_ABERTO = ("ativo", "reconhecido")

# estado do hub e da pulseira (protocolo do projeto: tópicos status e pulseira/<id>)
ESTADOS_DISPOSITIVO = ("online", "offline")
BATERIA_MAXIMA_MV = 5000
RSSI_MINIMO, RSSI_MAXIMO = -127, 0

# envio em lote: leituras por requisição, no máximo (o corpo também tem o limite de 64 KiB)
MAXIMO_POR_LOTE = 200

# chaves de API por dispositivo
PAPEIS_DE_DISPOSITIVO = ("controlador", "consulta")
PREFIXO_CHAVE_DISPOSITIVO = "disp_"   # distingue a chave de dispositivo das do .env sem consultar o banco

FUSO_PADRAO = "America/Sao_Paulo"     # o dia do histórico e dos ocupantes é o da ILPI (FUSO_HORARIO)
