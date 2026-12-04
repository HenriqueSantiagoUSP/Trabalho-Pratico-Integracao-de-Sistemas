"""
Simulação dos sensores do hub.

Fase 2: só a temperatura, em passeio aleatório, como o simulador da central do projeto integrativo (começa em
22,5 °C, passos de até 0,3 °C, presa entre 19 e 26 °C, uma casa decimal). Fase 3: portas, presença e alertas, com
o Faker.
"""

import random


class Temperatura:
    def __init__(self, inicial: float = 22.5, minima: float = 19.0, maxima: float = 26.0,
                 passo: float = 0.3, semente: int | None = None):
        self.valor = inicial
        self.minima = minima
        self.maxima = maxima
        self.passo = passo
        self.aleatorio = random.Random(semente)

    def proxima(self) -> float:
        self.valor = min(self.maxima, max(self.minima, self.valor + self.aleatorio.uniform(-self.passo, self.passo)))
        return round(self.valor, 1)
