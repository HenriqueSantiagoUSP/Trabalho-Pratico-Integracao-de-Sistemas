"""
Simulação do hub de um quarto: os sensores e os alertas, com o Faker como fonte dos dados fictícios.

A cada passo(agora), o quarto devolve o que "aconteceu" desde o passo anterior:
- **temperatura**: uma leitura por passo, em passeio aleatório (começa em 22,5 °C, passos de até 0,3 °C, presa entre
  19 e 26 °C), como o simulador da central do projeto integrativo;
- **portas e presença**: cada sensor alterna entre os dois estados (aberta/fechada, detectada/livre), ficando em
  cada um por um tempo sorteado (DURACOES). Cada mudança vira uma leitura com o instante em que aconteceu, então
  um passo longo (o histórico) pode ter várias;
- **alertas**:
  - temperatura acima de LIMITE_TEMPERATURA abre um alerta, resolvido quando ela volta para baixo de
    VOLTA_TEMPERATURA (histerese, como no hub);
  - os outros tipos são sorteados (ALERTAS_POR_HORA em média, pesos em PESOS_ALERTA), um de cada tipo por vez;
  - queda e pedido de ajuda: CHANCE_ESTOU_BEM % são cancelados pelo residente em 5 a 15 s; os outros ficam ativos
    para um cuidador atender pela API (o hub não os encerra);
  - os demais são resolvidos pelo próprio hub em 1 a 5 min;
  - o detalhe de cada alerta é um objeto no formato do protocolo do projeto (ex.: queda {"a2": 7.88, "prob": 0.97});
- **estado dos dispositivos** (tirar_estados): o hub informa que está online ao começar; a pulseira manda um resumo
  a cada RESUMO_PULSEIRA (bateria, sinal, atividade), fica offline durante um alerta pulseira_offline e volta com um
  resumo novo quando ele termina.

O Faker (pt_BR) sorteia tudo (tempos, tipos, desfechos, detalhes). O estado dos dispositivos usa um gerador próprio,
para não mudar a sequência das leituras e dos alertas. Com uma semente, a simulação é reprodutível.
"""

import random
from collections import OrderedDict
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from faker import Faker

# quanto tempo cada sensor fica em cada estado antes de mudar, em segundos: (mínimo, máximo)
DURACOES = {
    ("porta", "quarto"): {"aberta": (5, 60), "fechada": (60, 900)},
    ("porta", "banheiro"): {"aberta": (5, 60), "fechada": (120, 1200)},
    ("presenca", "quarto"): {"detectada": (10, 120), "livre": (30, 600)},
}
ESTADO_INICIAL = {("porta", "quarto"): "fechada", ("porta", "banheiro"): "fechada", ("presenca", "quarto"): "livre"}
OUTRO_ESTADO = {"aberta": "fechada", "fechada": "aberta", "detectada": "livre", "livre": "detectada"}

TEMPERATURA_INICIAL = 22.5
TEMPERATURA_MINIMA, TEMPERATURA_MAXIMA = 19.0, 26.0
PASSO_TEMPERATURA = 0.3
LIMITE_TEMPERATURA = 25.5     # °C: a partir daqui, alerta de temperatura
VOLTA_TEMPERATURA = 25.0      # °C: até aqui, o alerta é resolvido

PESOS_ALERTA = OrderedDict([
    ("queda", 30), ("ajuda", 10), ("banheiro_prolongado", 15), ("inatividade", 10), ("saida_noturna", 10),
    ("bateria_baixa", 5), ("pulseira_offline", 5),
])
DA_PULSEIRA = {"queda", "ajuda", "bateria_baixa", "pulseira_offline"}   # só com uma pulseira no quarto
CHANCE_ESTOU_BEM = 30          # % das quedas e pedidos de ajuda cancelados pelo residente

FIRMWARE_HUB = "0.1.0"
RESUMO_PULSEIRA = timedelta(minutes=5)      # o resumo da pulseira, como no protocolo do projeto
BATERIA_INICIAL_MV, BATERIA_MINIMA_MV = 4100, 3300


@dataclass(frozen=True)
class Leitura:
    tipo: str
    lugar: str
    ocorrido_em: datetime
    estado: str | None = None
    valor: float | None = None


@dataclass(frozen=True)
class Alerta:
    id_origem: str
    tipo: str
    estado: str
    inicio: datetime
    fim: datetime | None = None
    id_pulseira: str | None = None
    detalhe: dict | None = None      # objeto JSON do protocolo do projeto


@dataclass(frozen=True)
class EstadoDispositivo:
    """Estado do hub ou da pulseira (protocolo do projeto: tópicos status e pulseira/<id>)."""
    dispositivo: str                 # 'hub' ou 'pulseira'
    estado: str                      # 'online' ou 'offline'
    ocorrido_em: datetime
    id_pulseira: str | None = None
    fw: str | None = None
    bateria_mv: int | None = None
    rssi: int | None = None
    atividade: float | None = None


class Quarto:
    def __init__(self, inicio: datetime, pulseira: str | None = None, semente: int | None = None,
                 alertas_por_hora: float = 6.0, seq_inicial: int = 0):
        self.fake = Faker("pt_BR")
        if semente is not None:
            self.fake.seed_instance(semente)
        self.pulseira = pulseira
        self.alertas_por_hora = alertas_por_hora
        self.seq = seq_inicial                  # numeração dos alertas da pulseira: '<pulseira>-<seq>'
        self.agora = inicio
        self.temperatura = TEMPERATURA_INICIAL
        self.estado = dict(ESTADO_INICIAL)
        self.proxima_mudanca = {sensor: inicio + self._sortear(DURACOES[sensor][estado])
                                for sensor, estado in self.estado.items()}
        # alertas que o hub ainda vai encerrar: tipo → (alerta, quando encerrar ou None, estado final)
        self.abertos: dict[str, tuple[Alerta, datetime | None, str]] = {}
        # estado dos dispositivos: gerador próprio, para não mexer na sequência do Faker
        self.aleatorio = random.Random(None if semente is None else semente + 1_000_000)
        self.estados = [EstadoDispositivo("hub", "online", inicio, fw=FIRMWARE_HUB)]
        self.pulseira_online = True
        self.bateria = BATERIA_INICIAL_MV
        self.proximo_resumo = inicio

    def _sortear(self, faixa: tuple[float, float]) -> timedelta:
        return timedelta(seconds=self.fake.random.uniform(*faixa))

    def passo(self, agora: datetime) -> tuple[list[Leitura], list[Alerta]]:
        """O que aconteceu entre o passo anterior e `agora`: leituras (em ordem) e mudanças de alertas."""
        leituras = self._portas_e_presenca(agora)
        leituras.append(self._temperatura(agora))
        alertas = self._alerta_de_temperatura(agora, leituras[-1].valor)
        alertas += self._encerrar_vencidos(agora)
        alertas += self._sortear_alerta(agora)
        self._resumos_da_pulseira(agora)
        self.agora = agora
        return sorted(leituras, key=lambda leitura: leitura.ocorrido_em), alertas

    def tirar_estados(self) -> list[EstadoDispositivo]:
        """Os estados dos dispositivos gerados desde a última chamada (e os esquece)."""
        estados, self.estados = sorted(self.estados, key=lambda estado: estado.ocorrido_em), []
        return estados

    def _resumo(self, quando: datetime) -> EstadoDispositivo:
        self.bateria = max(BATERIA_MINIMA_MV, self.bateria - self.aleatorio.randint(0, 2))
        return EstadoDispositivo("pulseira", "online", quando, id_pulseira=self.pulseira, bateria_mv=self.bateria,
                                 rssi=self.aleatorio.randint(-80, -50),
                                 atividade=round(self.aleatorio.uniform(0, 0.6), 2))

    def _resumos_da_pulseira(self, agora: datetime) -> None:
        if not self.pulseira:
            return
        while self.pulseira_online and self.proximo_resumo <= agora:
            self.estados.append(self._resumo(self.proximo_resumo))
            self.proximo_resumo += RESUMO_PULSEIRA

    def _pulseira_mudou(self, online: bool, quando: datetime) -> None:
        """pulseira_offline começou (offline) ou terminou (online, com um resumo novo)."""
        self.pulseira_online = online
        if online:
            self.estados.append(self._resumo(quando))
            self.proximo_resumo = quando + RESUMO_PULSEIRA
        else:
            self.estados.append(EstadoDispositivo("pulseira", "offline", quando, id_pulseira=self.pulseira))

    def _portas_e_presenca(self, agora: datetime) -> list[Leitura]:
        leituras = []
        for sensor in DURACOES:
            while self.proxima_mudanca[sensor] <= agora:
                quando = self.proxima_mudanca[sensor]
                self.estado[sensor] = novo = OUTRO_ESTADO[self.estado[sensor]]
                leituras.append(Leitura(*sensor, quando, estado=novo))
                self.proxima_mudanca[sensor] = quando + self._sortear(DURACOES[sensor][novo])
        return leituras

    def _temperatura(self, agora: datetime) -> Leitura:
        variacao = self.fake.random.uniform(-PASSO_TEMPERATURA, PASSO_TEMPERATURA)
        self.temperatura = min(TEMPERATURA_MAXIMA, max(TEMPERATURA_MINIMA, self.temperatura + variacao))
        return Leitura("temperatura", "quarto", agora, valor=round(self.temperatura, 1))

    def _alerta_de_temperatura(self, agora: datetime, valor: float) -> list[Alerta]:
        aberto = self.abertos.get("temperatura")
        if aberto is None and valor >= LIMITE_TEMPERATURA:
            alerta = Alerta(f"temperatura-{int(agora.timestamp())}", "temperatura", "ativo", agora,
                            detalhe={"valor": valor, "limite": LIMITE_TEMPERATURA})
            self.abertos["temperatura"] = (alerta, None, "resolvido")
            return [alerta]
        if aberto is not None and valor <= VOLTA_TEMPERATURA:
            del self.abertos["temperatura"]
            return [replace(aberto[0], estado="resolvido", fim=agora)]
        return []

    def _encerrar_vencidos(self, agora: datetime) -> list[Alerta]:
        encerrados = []
        for tipo, (alerta, fim, estado_final) in list(self.abertos.items()):
            if fim is not None and fim <= agora:
                encerrados.append(replace(alerta, estado=estado_final, fim=fim))
                del self.abertos[tipo]
                if tipo == "pulseira_offline":
                    self._pulseira_mudou(True, fim)
        return encerrados

    def _sortear_alerta(self, agora: datetime) -> list[Alerta]:
        horas = (agora - self.agora).total_seconds() / 3600
        possiveis = OrderedDict((tipo, peso) for tipo, peso in PESOS_ALERTA.items()
                                if tipo not in self.abertos and (self.pulseira or tipo not in DA_PULSEIRA))
        if not possiveis or self.fake.random.random() >= self.alertas_por_hora * horas:
            return []
        tipo = self.fake.random_element(possiveis)
        self.seq += 1
        if tipo in ("queda", "ajuda"):
            id_origem = f"{self.pulseira}-{self.seq}"
        else:
            id_origem = f"{tipo}-{int(agora.timestamp())}"
        alerta = Alerta(id_origem, tipo, "ativo", agora,
                        id_pulseira=self.pulseira if tipo in DA_PULSEIRA else None,
                        detalhe=self._detalhe(tipo, agora))
        if tipo in ("queda", "ajuda"):
            if self.fake.boolean(chance_of_getting_true=CHANCE_ESTOU_BEM):
                self.abertos[tipo] = (alerta, agora + self._sortear((5, 15)), "cancelado")
            # senão fica ativo, à espera de um cuidador (atendido pela API, não pelo hub)
        else:
            self.abertos[tipo] = (alerta, agora + self._sortear((60, 300)), "resolvido")
            if tipo == "pulseira_offline":
                self._pulseira_mudou(False, agora)
        return [alerta]

    def _detalhe(self, tipo: str, agora: datetime) -> dict:
        """O detalhe do alerta, no formato do protocolo do projeto integrativo (docs/protocolo.md de lá)."""
        fake = self.fake
        return {
            # round: com mínimo e máximo, o pyfloat do Faker não respeita as casas (sairia 0.8599992262582006)
            "queda": lambda: {"a2": round(fake.random.uniform(4, 12), 2),
                              "prob": round(fake.random.uniform(0.6, 0.99), 2)},
            "ajuda": dict,
            "banheiro_prolongado": lambda: {"porta": "banheiro", "min": fake.random_int(20, 45)},
            "inatividade": lambda: {"min": fake.random_int(120, 240)},
            "saida_noturna": lambda: {"porta": "quarto", "min_sem_presenca": fake.random_int(10, 30)},
            "bateria_baixa": lambda: {"pulseira": self.pulseira, "bateria_mV": fake.random_int(3300, 3450)},
            "pulseira_offline": lambda: {"pulseira": self.pulseira, "ultimo_contato_s": fake.random_int(90, 300)},
        }[tipo]()
