from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader

from simulado import relatorio
from simulado.ambiente import Simulado, regra_perto_do_nivel
from simulado.config import AREAS, ORDEM_AREAS
from simulado.relatorio import gerar_pdf, resultado_da_area


def _aplicar(banco, habilidades, rng, area, acertar):
    sim = Simulado(banco, area)
    sim.reset(rng)
    respostas = {}
    while not sim.terminou:
        indice = sim.proxima_questao(regra_perto_do_nivel(sim))
        questao = sim.questoes.iloc[indice]
        acertou = acertar(sim.respondidas)
        respostas[questao.id] = (
            questao.gabarito if acertou else next(letra for letra in "ABCDE" if letra != questao.gabarito)
        )
        sim.registrar(indice, acertou)
    return resultado_da_area(sim, respostas, habilidades)


def test_resultado_conta_acertos_e_erros(banco, habilidades, rng):
    resultado = _aplicar(banco, habilidades, rng, "LC", lambda i: i % 3 != 0)
    assert resultado.respondidas == 45
    assert resultado.acertos == 30
    assert len(resultado.erradas) == 15
    assert resultado.nota_min < resultado.nota < resultado.nota_max
    assert len(resultado.revisar) <= 5


def test_quem_acerta_tudo_tem_nota_maior(banco, habilidades, rng):
    bom = _aplicar(banco, habilidades, rng, "MT", lambda i: True)
    fraco = _aplicar(banco, habilidades, rng, "MT", lambda i: False)
    assert bom.nota > fraco.nota
    assert bom.erradas.empty and bom.revisar.empty


@pytest.mark.parametrize("fonte_do_sistema", [True, False], ids=["fonte-do-sistema", "fonte-reserva"])
@pytest.mark.parametrize("areas", [["CH"], ORDEM_AREAS], ids=["uma-area", "enem-completo"])
def test_pdf_e_gerado(banco, habilidades, rng, monkeypatch, areas, fonte_do_sistema):
    if not fonte_do_sistema:
        monkeypatch.setattr(relatorio, "FONTES", {"": Path("inexistente.ttf"), "B": Path("inexistente.ttf")})
    resultados = [_aplicar(banco, habilidades, rng, area, lambda i: i % 2 == 0) for area in areas]
    pdf = gerar_pdf(resultados, "Aluno Teste")

    assert pdf.startswith(b"%PDF")
    paginas = PdfReader(BytesIO(pdf)).pages
    paginas_minimas = len(areas) + 1 if len(areas) > 1 else 1
    assert len(paginas) >= paginas_minimas
    texto = "\n".join(pagina.extract_text() for pagina in paginas)
    assert "Aluno Teste" in texto
    for area in areas:
        assert AREAS[area] in texto
