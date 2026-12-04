"""
Controlador simulado: faz o papel do hub de um quarto do projeto integrativo.

Guarda as leituras dos sensores num SQLite local (banco_local) e as envia à API com o HTTPie (envio), no padrão
outbox: cada leitura fica pendente até a API confirmar o recebimento. Fluxo em docs/arquitetura.md.
"""
