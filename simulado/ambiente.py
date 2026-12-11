"""Ambiente de Aprendizado por Reforço: um simulado adaptativo de uma área do ENEM."""

import numpy as np
import pandas as pd

from simulado.config import QUESTOES_POR_AREA
from simulado.tri import Estimativa, chance_de_acerto

N_ACOES = 5
NOMES_ACOES = ["muito fácil", "fácil", "média", "difícil", "muito difícil"]
CORTES_NIVEL = np.array([-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0])
N_FAIXAS = len(CORTES_NIVEL) + 1


class Simulado:
    """Simulado adaptativo de uma área.

    Estado: faixa do nível estimado (10 faixas) combinada com o número de questões restantes.
    Ação: nível de dificuldade da próxima questão, definido pelos quintis do parâmetro ``b`` da área.
    Recompensa: redução do erro quadrático entre o nível estimado e o nível verdadeiro do aluno.
    """

    def __init__(self, banco: pd.DataFrame, area: str, n_questoes: int = QUESTOES_POR_AREA) -> None:
        questoes = banco[banco.area == area].reset_index(drop=True)
        self.area = area
        self.questoes = questoes
        self.ids = questoes.id.to_numpy()
        self.a = questoes.a.to_numpy()
        self.b = questoes.b.to_numpy()
        self.c = questoes.c.to_numpy()
        self.n_questoes = min(n_questoes, len(questoes))
        self.dificuldade = pd.qcut(questoes.b, N_ACOES, labels=False).to_numpy()
        self.n_estados = N_FAIXAS * (self.n_questoes + 1)

    def reset(self, rng: np.random.Generator, theta: float | None = None) -> int:
        self.rng = rng
        self.theta = rng.normal() if theta is None else theta
        self.usadas = np.zeros(len(self.b), dtype=bool)
        self.estimativa = Estimativa()
        self.respondidas = 0
        self.historico: list[tuple[str, bool]] = []
        return self.estado

    @property
    def estado(self) -> int:
        faixa = int(np.searchsorted(CORTES_NIVEL, self.estimativa.nivel))
        restantes = self.n_questoes - self.respondidas
        return restantes * N_FAIXAS + faixa

    @property
    def terminou(self) -> bool:
        return self.respondidas >= self.n_questoes

    def proxima_questao(self, acao: int) -> int:
        """Reserva uma questão inédita do nível pedido, ou do nível mais próximo disponível."""
        for distancia in range(N_ACOES):
            for nivel in sorted({acao - distancia, acao + distancia}):
                livres = np.flatnonzero((self.dificuldade == nivel) & ~self.usadas)
                if len(livres):
                    indice = int(self.rng.choice(livres))
                    self.usadas[indice] = True
                    return indice
        raise RuntimeError("Não há mais questões disponíveis nesta área.")

    def registrar(self, indice: int, acertou: bool) -> None:
        self.estimativa.registrar(acertou, self.a[indice], self.b[indice], self.c[indice])
        self.respondidas += 1
        self.historico.append((self.ids[indice], acertou))

    def step(self, acao: int) -> tuple[int, float, bool, dict]:
        """Aplica uma questão ao aluno simulado e devolve ``(estado, recompensa, terminou, info)``."""
        erro_antes = (self.estimativa.nivel - self.theta) ** 2
        indice = self.proxima_questao(acao)
        chance = chance_de_acerto(self.theta, self.a[indice], self.b[indice], self.c[indice])
        acertou = bool(self.rng.random() < chance)
        self.registrar(indice, acertou)
        erro_depois = (self.estimativa.nivel - self.theta) ** 2
        info = {"questao": self.ids[indice], "acertou": acertou}
        return self.estado, erro_antes - erro_depois, self.terminou, info


def regra_perto_do_nivel(sim: Simulado) -> int:
    """Política de referência: a dificuldade cuja mediana de ``b`` está mais perto do nível estimado."""
    medianas = [np.median(sim.b[sim.dificuldade == nivel]) for nivel in range(N_ACOES)]
    return int(np.argmin([abs(m - sim.estimativa.nivel) for m in medianas]))
