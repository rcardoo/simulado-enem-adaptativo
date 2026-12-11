import json

from simulado.config import ORDEM_AREAS


def test_banco_tem_as_quatro_areas(banco):
    assert set(banco.area) == set(ORDEM_AREAS)
    assert banco.groupby("area").size().min() >= 80


def test_ids_sao_unicos(banco):
    assert banco.id.is_unique


def test_gabarito_e_alternativas_sao_validos(banco):
    assert banco.gabarito.isin(list("ABCDE")).all()
    assert banco.alternativas.map(lambda texto: len(json.loads(texto))).eq(5).all()


def test_parametros_tri_estao_preenchidos(banco):
    assert banco[["a", "b", "c"]].notna().all().all()
    assert (banco.a > 0).all()
    assert banco.c.between(0, 1).all()


def test_habilidades_cobrem_h1_a_h30_por_area(habilidades):
    for area in ORDEM_AREAS:
        assert sorted(habilidades[habilidades.area == area].habilidade) == list(range(1, 31))


def test_toda_questao_tem_nome_de_habilidade(banco, habilidades):
    chaves = set(zip(habilidades.area, habilidades.habilidade, strict=True))
    assert all(chave in chaves for chave in zip(banco.area, banco.habilidade, strict=True))
