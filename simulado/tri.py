"""Modelo logístico de três parâmetros da TRI e estimativa EAP do nível do aluno."""

import numpy as np

FATOR_ESCALA = 1.7
GRADE = np.linspace(-4, 4, 161)
PRIORI = np.exp(-(GRADE**2) / 2)
PRIORI /= PRIORI.sum()


def chance_de_acerto(theta, a, b, c):
    """Probabilidade de um aluno de nível ``theta`` acertar um item de parâmetros ``a``, ``b`` e ``c``."""
    return c + (1 - c) / (1 + np.exp(-FATOR_ESCALA * a * (theta - b)))


def nota_enem(theta: float) -> float:
    """Converte o nível ``theta`` para a escala aproximada do ENEM."""
    return 500 + 100 * theta


class Estimativa:
    """Distribuição a posteriori do nível do aluno, atualizada a cada resposta."""

    def __init__(self) -> None:
        self.prob = PRIORI.copy()

    def registrar(self, acertou: bool, a: float, b: float, c: float) -> None:
        p = chance_de_acerto(GRADE, a, b, c)
        self.prob *= p if acertou else 1 - p
        self.prob /= self.prob.sum()

    @property
    def nivel(self) -> float:
        return float((GRADE * self.prob).sum())

    @property
    def incerteza(self) -> float:
        return float(np.sqrt(((GRADE - self.nivel) ** 2 * self.prob).sum()))
