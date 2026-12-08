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
    assert all(isinstance(alerta.detalhe, dict) for alerta in novos)      # objeto JSON do protocolo do projeto


def test_sem_pulseira_nao_ha_alerta_da_pulseira():
    alertas = simular(Quarto(INICIO, pulseira=None, semente=4, alertas_por_hora=30), 12)[1]
    assert alertas and not any(alerta.tipo in DA_PULSEIRA for alerta in alertas)


def test_alerta_de_temperatura_com_histerese():
    quarto = Quarto(INICIO, semente=5, alertas_por_hora=0)
    quarto.temperatura = 25.8
    _, alertas = quarto.passo(INICIO + timedelta(minutes=1))
    (aberto,) = alertas
    assert (aberto.tipo, aberto.estado) == ("temperatura", "ativo")
    assert aberto.detalhe["valor"] >= simulacao.LIMITE_TEMPERATURA and aberto.detalhe["limite"] == 25.5
    quarto.temperatura = 25.3                          # entre os dois limites: continua aberto
    assert quarto.passo(INICIO + timedelta(minutes=2))[1] == []
    quarto.temperatura = 24.5
    (resolvido,) = quarto.passo(INICIO + timedelta(minutes=3))[1]
    assert (resolvido.id_origem, resolvido.estado) == (aberto.id_origem, "resolvido")


def test_numeracao_continua_depois_de_reiniciar():
    quarto = Quarto(INICIO, pulseira="a1b2c3", semente=6, alertas_por_hora=60, seq_inicial=41)
    quedas = [alerta for alerta in simular(quarto, 2)[1] if alerta.tipo in ("queda", "ajuda")]
    assert quedas and min(int(alerta.id_origem.split("-")[1]) for alerta in quedas) >= 42


# os campos do detalhe de cada tipo, como no protocolo do projeto integrativo
CAMPOS_DO_DETALHE = {"queda": {"a2", "prob"}, "ajuda": set(), "banheiro_prolongado": {"porta", "min"},
                     "inatividade": {"min"}, "saida_noturna": {"porta", "min_sem_presenca"},
                     "bateria_baixa": {"pulseira", "bateria_mV"}, "pulseira_offline": {"pulseira", "ultimo_contato_s"}}


@pytest.mark.parametrize("tipo", list(simulacao.PESOS_ALERTA))
def test_detalhe_de_cada_tipo(tipo):
    detalhe = Quarto(INICIO, pulseira="a1b2c3", semente=8)._detalhe(tipo, INICIO)
    assert set(detalhe) == CAMPOS_DO_DETALHE[tipo]


def test_estado_dos_dispositivos():
    quarto = Quarto(INICIO, pulseira="a1b2c3", semente=9, alertas_por_hora=0)
    simular(quarto, 1)
    estados = quarto.tirar_estados()
    assert (estados[0].dispositivo, estados[0].estado, estados[0].fw) == ("hub", "online", simulacao.FIRMWARE_HUB)
    resumos = [estado for estado in estados if estado.dispositivo == "pulseira"]
    assert len(resumos) == 13                       # um no começo e um a cada 5 min, por 1 h
    assert all(estado.estado == "online" and estado.id_pulseira == "a1b2c3" for estado in resumos)
    assert all(-80 <= estado.rssi <= -50 and 0 <= estado.atividade <= 0.6 for estado in resumos)
    baterias = [estado.bateria_mv for estado in resumos]
    assert baterias == sorted(baterias, reverse=True)     # a bateria só desce
    assert quarto.tirar_estados() == []                   # tirar esquece os já tirados


def test_pulseira_offline_durante_o_alerta():
    quarto = Quarto(INICIO, pulseira="a1b2c3", semente=10, alertas_por_hora=40)
    alertas = simular(quarto, 6)[1]
    offline = [alerta for alerta in alertas if alerta.tipo == "pulseira_offline"]
    assert offline
    estados = [estado for estado in quarto.tirar_estados() if estado.dispositivo == "pulseira"]
    inicio = next(alerta for alerta in offline if alerta.estado == "ativo")
    (caiu,) = [estado for estado in estados if estado.ocorrido_em == inicio.inicio]
    assert caiu.estado == "offline" and caiu.bateria_mv is None
    fim = next((alerta for alerta in offline if alerta.estado == "resolvido" and alerta.id_origem == inicio.id_origem),
               None)
    if fim:
        voltou = [estado for estado in estados if estado.ocorrido_em == fim.fim]
        assert voltou and voltou[0].estado == "online"


def test_sem_pulseira_so_o_hub_informa_estado():
    quarto = Quarto(INICIO, pulseira=None, semente=11)
    simular(quarto, 1)
    assert [estado.dispositivo for estado in quarto.tirar_estados()] == ["hub"]
