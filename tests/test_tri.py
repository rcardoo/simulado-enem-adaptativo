import numpy as np
import pytest

from simulado.tri import Estimativa, chance_de_acerto, nota_enem


def test_chance_de_acerto_cresce_com_o_nivel():
    niveis = np.linspace(-3, 3, 13)
    chances = chance_de_acerto(niveis, a=1.5, b=0.0, c=0.2)
    assert np.all(np.diff(chances) > 0)


def test_chance_de_acerto_fica_entre_o_chute_e_um():
    assert chance_de_acerto(-10, a=2.0, b=0.0, c=0.2) == pytest.approx(0.2, abs=1e-6)
    assert chance_de_acerto(10, a=2.0, b=0.0, c=0.2) == pytest.approx(1.0, abs=1e-6)


def test_nota_enem_na_media_e_500():
    assert nota_enem(0.0) == 500
    assert nota_enem(1.0) == 600


def test_estimativa_comeca_na_media():
    assert Estimativa().nivel == pytest.approx(0.0, abs=1e-9)


def test_acerto_aumenta_e_erro_diminui_o_nivel_estimado():
    acertou, errou = Estimativa(), Estimativa()
    acertou.registrar(True, a=1.5, b=0.0, c=0.2)
    errou.registrar(False, a=1.5, b=0.0, c=0.2)
    assert acertou.nivel > 0 > errou.nivel


def test_incerteza_diminui_com_respostas():
    estimativa = Estimativa()
    inicial = estimativa.incerteza
    for acertou in (True, False, True, False):
        estimativa.registrar(acertou, a=1.5, b=0.0, c=0.2)
    assert estimativa.incerteza < inicial
