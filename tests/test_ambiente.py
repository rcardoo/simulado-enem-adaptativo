import numpy as np
import pytest

from simulado.agente import ConfigTreino, escolher_acao, politica_aleatoria, treinar
from simulado.ambiente import N_ACOES, Simulado, regra_perto_do_nivel
from simulado.config import ORDEM_AREAS, QUESTOES_POR_AREA


@pytest.mark.parametrize("area", ORDEM_AREAS)
def test_episodio_tem_45_questoes_sem_repeticao(banco, rng, area):
    sim = Simulado(banco, area)
    sim.reset(rng)
    while not sim.terminou:
        sim.step(politica_aleatoria(sim))
    questoes = [questao for questao, _ in sim.historico]
    assert len(questoes) == QUESTOES_POR_AREA
    assert len(set(questoes)) == QUESTOES_POR_AREA


def test_recompensa_total_e_a_reducao_do_erro(banco, rng):
    sim = Simulado(banco, "LC")
    sim.reset(rng, theta=0.8)
    erro_inicial = (sim.estimativa.nivel - sim.theta) ** 2
    total = 0.0
    while not sim.terminou:
        _, recompensa, _, _ = sim.step(regra_perto_do_nivel(sim))
        total += recompensa
    erro_final = (sim.estimativa.nivel - sim.theta) ** 2
    assert total == pytest.approx(erro_inicial - erro_final)


def test_estados_ficam_dentro_da_tabela(banco, rng):
    sim = Simulado(banco, "MT")
    estado = sim.reset(rng)
    while not sim.terminou:
        assert 0 <= estado < sim.n_estados
        estado, _, _, _ = sim.step(politica_aleatoria(sim))
    assert 0 <= estado < sim.n_estados


def test_cada_nivel_de_dificuldade_tem_questoes(banco):
    sim = Simulado(banco, "CN")
    assert set(sim.dificuldade) == set(range(N_ACOES))


def test_estado_nao_visitado_usa_a_regra(banco, rng):
    sim = Simulado(banco, "CH")
    sim.reset(rng)
    tabela = np.zeros((sim.n_estados, N_ACOES))
    assert escolher_acao(tabela, sim) == regra_perto_do_nivel(sim)


def test_treino_curto_gera_tabela_valida(banco):
    sim = Simulado(banco, "LC", n_questoes=10)
    tabela = treinar(sim, ConfigTreino(episodios=50))
    assert tabela.shape == (sim.n_estados, N_ACOES)
    assert np.isfinite(tabela).all()
    assert tabela.any()
