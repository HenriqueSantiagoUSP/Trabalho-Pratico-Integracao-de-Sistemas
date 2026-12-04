"""Validação do corpo de POST /leituras e formato das respostas. Testes no PC, sem banco."""

import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest
from servidor.formato import instante_iso
from servidor.rotas.alertas import validar_alerta
from servidor.rotas.leituras import validar_leitura
from servidor.validacao import ErroRequisicao, texto_para_instante

UUID = "0b0f6c3e-6f1d-4c55-9a7e-2f1c9e8d7a10"


def leitura(**campos):
    base = {"id_origem": UUID, "site": "butanta", "quarto": "quarto101", "tipo": "temperatura", "lugar": "quarto",
            "ocorrido_em": "2026-12-03T20:15:00Z", "valor": 23.5}
    base.update(campos)
    return {nome: valor for nome, valor in base.items() if valor is not ...}   # ... = tirar o campo


def test_temperatura_valida():
    convertida = validar_leitura(leitura(valor=23))   # inteiro também é número
    assert convertida["id_origem"] == uuid.UUID(UUID)
    assert convertida["ocorrido_em"] == datetime(2026, 12, 3, 20, 15, tzinfo=UTC)
    assert (convertida["estado"], convertida["valor"]) == (None, 23.0)


def test_porta_valida():
    convertida = validar_leitura(leitura(tipo="porta", lugar="banheiro", estado="aberta", valor=...))
    assert (convertida["estado"], convertida["valor"]) == ("aberta", None)


@pytest.mark.parametrize("campos, mensagem", [
    ({"id_origem": ...}, "campo obrigatório ausente: id_origem"),
    ({"id_origem": "123"}, "o campo id_origem deve ser um UUID"),
    ({"site": ""}, "o campo site não pode ser vazio"),
    ({"tipo": "umidade"}, "o campo tipo deve ser um de: porta, presenca, temperatura"),
    ({"ocorrido_em": "2026-12-03T20:15:00"}, "o campo ocorrido_em deve ser um instante ISO 8601 com fuso"),
    ({"ocorrido_em": "2026-02-30T10:00:00Z"}, "o campo ocorrido_em deve ser um instante ISO 8601 com fuso"),
    ({"valor": ...}, "campo obrigatório ausente: valor"),
    ({"valor": "23.5"}, "o campo valor deve ser um número"),
    ({"valor": True}, "o campo valor deve ser um número"),
    ({"valor": 130}, "valor fora da faixa do sensor"),
    ({"estado": "quente"}, "leitura de temperatura não tem estado"),
    ({"tipo": "porta", "estado": "aberta"}, "leitura de porta não tem valor"),
    ({"tipo": "porta", "valor": ..., "estado": "detectada"}, "o campo estado deve ser um de: aberta, fechada"),
    ({"tipo": "presenca", "valor": ...}, "campo obrigatório ausente: estado"),
])
def test_leitura_invalida(campos, mensagem):
    with pytest.raises(ErroRequisicao) as erro:
        validar_leitura(leitura(**campos))
    assert erro.value.status == 400
    assert erro.value.mensagem.startswith(mensagem)


def test_instante_com_deslocamento_vira_utc():
    assert texto_para_instante("2026-12-03T17:15:00-03:00") == datetime(2026, 12, 3, 20, 15, tzinfo=UTC)


def test_instante_iso_sem_fracao_e_em_utc():
    brasilia = timezone(timedelta(hours=-3))
    assert instante_iso(datetime(2026, 12, 3, 17, 15, 0, 999999, tzinfo=brasilia)) == "2026-12-03T20:15:00Z"


# --- POST /alertas -------------------------------------------------------------------------------------------------

def alerta(**campos):
    base = {"id_origem": "a1b2c3-1", "site": "butanta", "quarto": "quarto101", "tipo": "queda",
            "inicio": "2026-12-03T20:15:00Z", "id_pulseira": "a1b2c3"}
    base.update(campos)
    return {nome: valor for nome, valor in base.items() if valor is not ...}


def test_alerta_valido_comeca_ativo():
    convertido = validar_alerta(alerta())
    assert (convertido["estado"], convertido["fim"], convertido["detalhe"]) == ("ativo", None, None)


def test_alerta_encerrado_valido():
    convertido = validar_alerta(alerta(estado="cancelado", fim="2026-12-03T20:15:09Z"))
    assert convertido["fim"] == datetime(2026, 12, 3, 20, 15, 9, tzinfo=UTC)


@pytest.mark.parametrize("campos, mensagem", [
    ({"tipo": "vestivel_offline"}, "o campo tipo deve ser um de: queda, ajuda"),
    ({"estado": "reconhecido"}, "o campo estado deve ser um de: ativo, resolvido, cancelado"),
    ({"fim": "2026-12-03T20:16:00Z"}, "alerta ativo não tem fim"),
    ({"estado": "resolvido"}, "alerta resolvido precisa do campo fim"),
    ({"estado": "resolvido", "fim": "2026-12-03T20:00:00Z"}, "fim antes do início"),
    ({"id_pulseira": "A1B2C3"}, "o campo id_pulseira deve ter 6 hexadecimais minúsculos"),
    ({"inicio": ...}, "campo obrigatório ausente: inicio"),
    ({"id_origem": 17}, "o campo id_origem deve ser um texto"),
])
def test_alerta_invalido(campos, mensagem):
    with pytest.raises(ErroRequisicao) as erro:
        validar_alerta(alerta(**campos))
    assert erro.value.status == 400
    assert erro.value.mensagem.startswith(mensagem)
