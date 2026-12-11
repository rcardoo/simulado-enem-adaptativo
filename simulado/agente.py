"""Agente de Q-learning tabular e avaliação de políticas em alunos simulados."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from simulado.ambiente import N_ACOES, Simulado, regra_perto_do_nivel

Politica = Callable[[Simulado], int]


@dataclass(frozen=True)
class ConfigTreino:
    episodios: int = 20_000
    epsilon_inicial: float = 1.0
    epsilon_final: float = 0.05
    gama: float = 1.0
    semente: int = 0


def treinar(sim: Simulado, config: ConfigTreino = ConfigTreino()) -> np.ndarray:
    """Treina uma tabela Q com exploração ε-gulosa decrescente e taxa de aprendizado 1/n."""
    rng = np.random.default_rng(config.semente)
    tabela = np.zeros((sim.n_estados, N_ACOES))
    visitas = np.zeros_like(tabela)
    for episodio in range(config.episodios):
        progresso = episodio / max(config.episodios - 1, 1)
        epsilon = config.epsilon_inicial + (config.epsilon_final - config.epsilon_inicial) * progresso
        estado, terminou = sim.reset(rng), False
        while not terminou:
            acao = int(rng.integers(N_ACOES)) if rng.random() < epsilon else int(np.argmax(tabela[estado]))
            proximo, recompensa, terminou, _ = sim.step(acao)
            visitas[estado, acao] += 1
            alvo = recompensa if terminou else recompensa + config.gama * tabela[proximo].max()
            tabela[estado, acao] += (alvo - tabela[estado, acao]) / visitas[estado, acao]
            estado = proximo
    return tabela


def escolher_acao(tabela: np.ndarray, sim: Simulado) -> int:
    """Ação gulosa da tabela; em estados nunca visitados no treino, usa a regra de referência."""
    linha = tabela[sim.estado]
    if not linha.any():
        return regra_perto_do_nivel(sim)
    return int(np.argmax(linha))


def politica_aleatoria(sim: Simulado) -> int:
    return int(sim.rng.integers(N_ACOES))


def erro_medio(sim: Simulado, politica: Politica, alunos: int = 2_000, semente: int = 12_345) -> float:
    """Erro absoluto médio da nota estimada, em pontos da escala do ENEM."""
    rng = np.random.default_rng(semente)
    erros = []
    for _ in range(alunos):
        sim.reset(rng)
        while not sim.terminou:
            sim.step(politica(sim))
        erros.append(abs(sim.estimativa.nivel - sim.theta) * 100)
    return float(np.mean(erros))
