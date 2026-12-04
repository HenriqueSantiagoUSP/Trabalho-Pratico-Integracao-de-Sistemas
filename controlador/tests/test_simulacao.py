"""Simulação do quarto (hub/simulacao.py). Testes no PC; com semente, os resultados são reprodutíveis."""

from datetime import UTC, datetime, timedelta

import pytest
from hub import simulacao
from hub.simulacao import DA_PULSEIRA, Quarto

INICIO = datetime(2026, 12, 3, 0, 0, tzinfo=UTC)


def simular(quarto: Quarto, horas: float, passo=timedelta(minutes=1)):
    leituras, alertas = [], []
    momento = quarto.agora + passo
    fim = quarto.agora + timedelta(hours=horas)       # calculado antes: quarto.agora avança a cada passo
    while momento <= fim:
        novas, mudancas = quarto.passo(momento)
        leituras += novas
        alertas += mudancas
        momento += passo
    return leituras, alertas


def test_mesma_semente_mesmo_resultado():
    a = simular(Quarto(INICIO, pulseira="a1b2c3", semente=7, alertas_por_hora=20), 2)
    b = simular(Quarto(INICIO, pulseira="a1b2c3", semente=7, alertas_por_hora=20), 2)
    assert a == b


def test_uma_temperatura_por_passo_dentro_da_faixa():
    quarto = Quarto(INICIO, semente=1)
    temperaturas = [leitura for leitura in simular(quarto, 3)[0] if leitura.tipo == "temperatura"]
    assert len(temperaturas) == 180
    assert all(19.0 <= leitura.valor <= 26.0 for leitura in temperaturas)
    assert all(round(leitura.valor, 1) == leitura.valor for leitura in temperaturas)


def test_portas_e_presenca_alternam_em_pares_e_em_ordem():
    leituras = simular(Quarto(INICIO, semente=2), 6)[0]
    assert leituras == sorted(leituras, key=lambda leitura: leitura.ocorrido_em)
    for sensor, primeiro in simulacao.ESTADO_INICIAL.items():
        estados = [leitura.estado for leitura in leituras if (leitura.tipo, leitura.lugar) == sensor]
        assert len(estados) > 2, sensor
        esperado = simulacao.OUTRO_ESTADO[primeiro]
        for estado in estados:                       # nunca dois iguais seguidos: aberta, fechada, aberta…
            assert estado == esperado
            esperado = simulacao.OUTRO_ESTADO[estado]


def test_alertas_de_um_dia():
    alertas = simular(Quarto(INICIO, pulseira="a1b2c3", semente=3, alertas_por_hora=6), 24)[1]
    novos = [alerta for alerta in alertas if alerta.estado == "ativo"]
    encerrados = [alerta for alerta in alertas if alerta.estado != "ativo"]
    assert 60 <= len(novos) <= 250                   # ~6 por hora, mais os de temperatura
    assert len({alerta.id_origem for alerta in novos}) == len(novos)
    por_origem = {alerta.id_origem: alerta for alerta in novos}
    for fim in encerrados:
        inicio = por_origem[fim.id_origem]
        assert (fim.tipo, fim.inicio) == (inicio.tipo, inicio.inicio)
        assert fim.fim >= fim.inicio
        if fim.tipo in ("queda", "ajuda"):
            assert fim.estado == "cancelado" and fim.fim - fim.inicio <= timedelta(seconds=15)
        else:
            assert fim.estado == "resolvido"
    quedas = [alerta for alerta in novos if alerta.tipo == "queda"]
    assert quedas and all(alerta.id_origem.startswith("a1b2c3-") and alerta.id_pulseira == "a1b2c3"
                          for alerta in quedas)
    assert all(alerta.detalhe for alerta in novos)


def test_sem_pulseira_nao_ha_alerta_da_pulseira():
    alertas = simular(Quarto(INICIO, pulseira=None, semente=4, alertas_por_hora=30), 12)[1]
    assert alertas and not any(alerta.tipo in DA_PULSEIRA for alerta in alertas)


def test_alerta_de_temperatura_com_histerese():
    quarto = Quarto(INICIO, semente=5, alertas_por_hora=0)
    quarto.temperatura = 25.8
    _, alertas = quarto.passo(INICIO + timedelta(minutes=1))
    (aberto,) = alertas
    assert (aberto.tipo, aberto.estado) == ("temperatura", "ativo") and aberto.detalhe.endswith("°C")
    quarto.temperatura = 25.3                          # entre os dois limites: continua aberto
    assert quarto.passo(INICIO + timedelta(minutes=2))[1] == []
    quarto.temperatura = 24.5
    (resolvido,) = quarto.passo(INICIO + timedelta(minutes=3))[1]
    assert (resolvido.id_origem, resolvido.estado) == (aberto.id_origem, "resolvido")


def test_numeracao_continua_depois_de_reiniciar():
    quarto = Quarto(INICIO, pulseira="a1b2c3", semente=6, alertas_por_hora=60, seq_inicial=41)
    quedas = [alerta for alerta in simular(quarto, 2)[1] if alerta.tipo in ("queda", "ajuda")]
    assert quedas and min(int(alerta.id_origem.split("-")[1]) for alerta in quedas) >= 42


@pytest.mark.parametrize("tipo", list(simulacao.PESOS_ALERTA))
def test_detalhe_de_cada_tipo(tipo):
    assert Quarto(INICIO, semente=8)._detalhe(tipo, INICIO)
