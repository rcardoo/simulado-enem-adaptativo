"""Resultado do simulado por área e geração do relatório em PDF."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
from fpdf import FPDF

from simulado.ambiente import Simulado
from simulado.config import AREAS
from simulado.tri import nota_enem

MARGEM_ACIMA_DO_NIVEL = 0.5
MAX_HABILIDADES = 5

TINTA = (33, 37, 41)
CINZA = (108, 117, 125)
LINHA = (222, 226, 230)
FUNDO = (246, 247, 249)
AZUL_ESCURO = (27, 42, 74)
BRANCO = (255, 255, 255)
VERMELHO = (176, 42, 55)
COR_AREA = {"LC": (37, 99, 235), "CH": (234, 88, 12), "CN": (22, 163, 74), "MT": (124, 58, 237)}
ESCALA = (200, 1000)
FONTES = {"": Path("C:/Windows/Fonts/segoeui.ttf"), "B": Path("C:/Windows/Fonts/segoeuib.ttf")}
SUBSTITUICOES_LATIN1 = {"–": "-", "—": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "…": "..."}
LIMITE_TABELA_SIMPLES = 16
ALTURA_LINHA = 5.6
ALTURA_CABECALHO = 7


@dataclass
class ResultadoArea:
    area: str
    nota: float
    nota_min: float
    nota_max: float
    acertos: int
    respondidas: int
    revisar: pd.DataFrame
    erradas: pd.DataFrame


def resultado_da_area(sim: Simulado, respostas: dict[str, str], habilidades: pd.DataFrame) -> ResultadoArea:
    """Resume o desempenho do aluno em uma área.

    As habilidades para revisar consideram apenas erros em questões do nível do aluno ou mais fáceis,
    porque errar uma questão muito acima do nível é esperado e pouco informativo.
    """
    estimativa = sim.estimativa
    feitas = sim.questoes.set_index("id").loc[[questao for questao, _ in sim.historico]].copy()
    feitas["resposta"] = [respostas[questao] for questao in feitas.index]
    feitas["acertou"] = [acertou for _, acertou in sim.historico]
    erradas = feitas[~feitas.acertou]

    foco = erradas[erradas.b <= estimativa.nivel + MARGEM_ACIMA_DO_NIVEL]
    if foco.empty:
        foco = erradas
    nomes = habilidades[habilidades.area == sim.area].set_index("habilidade").texto
    revisar = (
        foco.groupby("habilidade").size().rename("erros").sort_values(ascending=False).head(MAX_HABILIDADES)
    ).reset_index()
    revisar["texto"] = revisar.habilidade.map(nomes).fillna("")

    return ResultadoArea(
        area=sim.area,
        nota=nota_enem(estimativa.nivel),
        nota_min=nota_enem(estimativa.nivel - estimativa.incerteza),
        nota_max=nota_enem(estimativa.nivel + estimativa.incerteza),
        acertos=int(feitas.acertou.sum()),
        respondidas=len(feitas),
        revisar=revisar,
        erradas=erradas.reset_index()[["id", "habilidade", "resposta", "gabarito"]],
    )


def _clarear(cor: tuple[int, int, int], quanto: float) -> tuple[int, ...]:
    return tuple(int(canal + (255 - canal) * quanto) for canal in cor)


class _Relatorio(FPDF):
    def __init__(self) -> None:
        super().__init__()
        self.fonte = "Helvetica"
        if all(arquivo.exists() for arquivo in FONTES.values()):
            for estilo, arquivo in FONTES.items():
                self.add_font("Segoe", estilo, str(arquivo))
            self.fonte = "Segoe"
        self.set_auto_page_break(True, margin=22)
        self.set_margins(16, 16, 16)

    def normalize_text(self, text: str) -> str:
        if self.fonte == "Helvetica":
            for original, substituto in SUBSTITUICOES_LATIN1.items():
                text = text.replace(original, substituto)
            text = text.encode("latin-1", "replace").decode("latin-1")
        return super().normalize_text(text)

    def texto(self, tamanho: float, negrito: bool = False, cor: tuple = TINTA) -> None:
        self.set_font(self.fonte, "B" if negrito else "", tamanho)
        self.set_text_color(*cor)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_draw_color(*LINHA)
        self.line(16, self.get_y(), 194, self.get_y())
        self.ln(1.5)
        self.texto(7.5, cor=CINZA)
        self.cell(
            150,
            4,
            "Estimativa feita com o mesmo modelo (TRI) que o INEP usa. Não é a nota oficial do ENEM. "
            "Questões: ENEM 2022 e 2023 (INEP).",
        )
        self.cell(0, 4, f"Página {self.page_no()}/{{nb}}", align="R")

    def topo(self, nome: str, subtitulo: str) -> None:
        self.set_fill_color(*AZUL_ESCURO)
        self.rect(0, 0, 210, 38, "F")
        self.set_xy(16, 10)
        self.texto(20, True, BRANCO)
        self.cell(0, 10, "Relatório do Simulado ENEM", new_x="LMARGIN", new_y="NEXT")
        self.texto(10.5, cor=(200, 210, 230))
        partes = [parte for parte in (nome, subtitulo, f"{date.today():%d/%m/%Y}") if parte]
        self.cell(0, 6, "   ·   ".join(partes), new_x="LMARGIN", new_y="NEXT")
        self.set_y(48)

    def titulo_secao(self, texto: str) -> None:
        self.texto(11.5, True)
        self.cell(0, 7, texto, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def regua(self, x: float, y: float, largura: float, resultado: ResultadoArea, cor: tuple) -> None:
        inicio, fim = ESCALA

        def posicao(nota: float) -> float:
            return x + largura * (min(max(nota, inicio), fim) - inicio) / (fim - inicio)

        self.set_fill_color(*LINHA)
        self.rect(x, y, largura, 2.4, "F", round_corners=True, corner_radius=1.2)
        self.set_fill_color(*_clarear(cor, 0.55))
        esquerda, direita = posicao(resultado.nota_min), posicao(resultado.nota_max)
        self.rect(esquerda, y, max(direita - esquerda, 1.5), 2.4, "F", round_corners=True, corner_radius=1.2)
        self.set_fill_color(*cor)
        self.set_draw_color(*BRANCO)
        self.set_line_width(0.6)
        self.ellipse(posicao(resultado.nota) - 2.2, y - 1.0, 4.4, 4.4, "DF")
        self.set_line_width(0.2)
        self.texto(7, cor=CINZA)
        for marca in range(inicio, fim + 1, 200):
            self.set_xy(posicao(marca) - 6, y + 4)
            self.cell(12, 3, str(marca), align="C")

    def cartao_area(self, resultado: ResultadoArea) -> None:
        cor = COR_AREA[resultado.area]
        x, y, largura, altura = 16, self.get_y(), 178, 40
        self.set_fill_color(*FUNDO)
        self.rect(x, y, largura, altura, "F", round_corners=True, corner_radius=3)
        self.set_fill_color(*cor)
        self.rect(x, y, 2.2, altura, "F")

        self.set_xy(x + 8, y + 5)
        self.texto(13, True, cor)
        self.cell(0, 6, AREAS[resultado.area])
        self.set_xy(x + 8, y + 13)
        self.texto(30, True)
        self.cell(40, 13, f"{resultado.nota:.0f}")
        self.set_xy(x + 8, y + 27)
        self.texto(8.5, cor=CINZA)
        self.cell(48, 4, "nota estimada")
        self.set_xy(x + 8, y + 31.5)
        self.cell(48, 4, f"provavelmente entre {resultado.nota_min:.0f} e {resultado.nota_max:.0f}")

        self.regua(x + 62, y + 17, 106, resultado, cor)
        self.set_xy(x + 62, y + 29)
        self.texto(9, cor=CINZA)
        self.cell(0, 5, "Acertos: ", new_x="END")
        self.texto(9, True)
        percentual = resultado.acertos / resultado.respondidas
        self.cell(0, 5, f"{resultado.acertos} de {resultado.respondidas} questões ({percentual:.0%})")
        self.set_y(y + altura + 7)

    def habilidades_para_revisar(self, resultado: ResultadoArea) -> None:
        cor = COR_AREA[resultado.area]
        self.titulo_secao("Assuntos para revisar")
        if resultado.revisar.empty:
            self.texto(10, cor=CINZA)
            self.multi_cell(0, 5.5, "Nenhum erro em questões do seu nível. Muito bem!", new_x="LMARGIN", new_y="NEXT")
            self.ln(4)
            return
        self.texto(8.5, cor=CINZA)
        self.multi_cell(
            0,
            4.5,
            "Habilidades da Matriz do ENEM em que você mais errou, "
            "considerando as questões do seu nível ou mais fáceis.",
            align="L",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        self.ln(2)
        for _, habilidade in resultado.revisar.iterrows():
            y = self.get_y()
            self.set_fill_color(*_clarear(cor, 0.82))
            self.rect(16, y + 0.6, 13, 5.6, "F", round_corners=True, corner_radius=1.5)
            self.set_xy(16, y + 0.6)
            self.texto(8.5, True, cor)
            self.cell(13, 5.6, f"H{habilidade.habilidade}", align="C")
            self.set_xy(32, y)
            self.texto(9.5)
            self.multi_cell(138, 5, habilidade.texto, align="L", new_x="LMARGIN", new_y="NEXT")
            fim = self.get_y()
            self.set_xy(174, y)
            self.texto(8.5, cor=CINZA)
            self.cell(20, 6.5, "1 erro" if habilidade.erros == 1 else f"{habilidade.erros} erros", align="R")
            self.set_y(max(fim, y + 7) + 2.5)
        self.ln(3)

    def questoes_erradas(self, resultado: ResultadoArea) -> None:
        erradas = resultado.erradas
        if erradas.empty:
            return
        total = len(erradas)
        duas_colunas = total > LIMITE_TABELA_SIMPLES
        linhas_por_coluna = (total + 1) // 2 if duas_colunas else total
        if self.get_y() + 8 + ALTURA_CABECALHO + linhas_por_coluna * ALTURA_LINHA > 275:
            self.add_page()
        self.titulo_secao(f"Questões que você errou ({total})")

        tabela = erradas.assign(ano=erradas.id.str[:4], numero=erradas.id.str[5:].astype(int))
        linhas = [
            [f"ENEM {q.ano}", str(q.numero), q.resposta, q.gabarito, f"H{q.habilidade}"]
            for _, q in tabela.sort_values(["ano", "numero"]).iterrows()
        ]
        if duas_colunas:
            colunas = [("Prova", 22), ("Questão", 16), ("Marcou", 16), ("Certa", 16), ("Hab.", 14)]
            blocos = [(16, linhas[:linhas_por_coluna]), (110, linhas[linhas_por_coluna:])]
        else:
            colunas = [("Prova", 40), ("Questão", 30), ("Você marcou", 36), ("Resposta certa", 36), ("Habilidade", 36)]
            blocos = [(16, linhas)]

        topo = self.get_y()
        for x, bloco in blocos:
            self.set_xy(x, topo)
            self.set_fill_color(*AZUL_ESCURO)
            self.texto(8.5, True, BRANCO)
            for nome, largura in colunas:
                self.cell(largura, ALTURA_CABECALHO, nome, fill=True, align="C")
            for i, valores in enumerate(bloco):
                self.set_xy(x, topo + ALTURA_CABECALHO + i * ALTURA_LINHA)
                self.set_fill_color(*(FUNDO if i % 2 == 0 else BRANCO))
                for j, ((_, largura), valor) in enumerate(zip(colunas, valores, strict=True)):
                    self.texto(9, negrito=j == 3, cor=VERMELHO if j == 2 else TINTA)
                    self.cell(largura, ALTURA_LINHA, valor, fill=True, align="C")
        self.set_y(topo + ALTURA_CABECALHO + linhas_por_coluna * ALTURA_LINHA + 4)

    def resumo(self, resultados: list[ResultadoArea]) -> None:
        self.titulo_secao("Resumo")
        largura, espaco, y = 42, 3.33, self.get_y()
        for k, resultado in enumerate(resultados):
            x = 16 + k * (largura + espaco)
            cor = COR_AREA[resultado.area]
            self.set_fill_color(*FUNDO)
            self.rect(x, y, largura, 30, "F", round_corners=True, corner_radius=3)
            self.set_fill_color(*cor)
            self.rect(x, y, largura, 1.6, "F")
            self.set_xy(x, y + 4)
            self.texto(8.5, True, cor)
            self.cell(largura, 5, AREAS[resultado.area], align="C")
            self.set_xy(x, y + 10)
            self.texto(20, True)
            self.cell(largura, 10, f"{resultado.nota:.0f}", align="C")
            self.set_xy(x, y + 21)
            self.texto(8, cor=CINZA)
            self.cell(largura, 4, f"{resultado.acertos} de {resultado.respondidas} acertos", align="C")
        self.set_y(y + 36)
        if len(resultados) == len(AREAS):
            media = sum(r.nota for r in resultados) / len(resultados)
            self.texto(10, cor=CINZA)
            self.cell(0, 6, "Média das quatro áreas (sem a redação): ", new_x="END")
            self.texto(10, True)
            self.cell(0, 6, f"{media:.0f}", new_x="LMARGIN", new_y="NEXT")
        self.ln(4)
        self.texto(9, cor=CINZA)
        self.multi_cell(
            0,
            4.8,
            "Nas próximas páginas está o detalhe de cada área: a sua nota numa régua de 200 a 1000, "
            "os assuntos para revisar e a lista das questões que você errou.",
            align="L",
            new_x="LMARGIN",
            new_y="NEXT",
        )


def gerar_pdf(resultados: list[ResultadoArea], nome: str = "") -> bytes:
    """Gera o relatório em PDF: uma página por área e, com mais de uma área, uma página de resumo."""
    pdf = _Relatorio()
    pdf.add_page()
    varias_areas = len(resultados) > 1
    if len(resultados) == len(AREAS):
        subtitulo = "ENEM completo"
    elif varias_areas:
        subtitulo = f"{len(resultados)} áreas"
    else:
        subtitulo = AREAS[resultados[0].area]
    pdf.topo(nome, subtitulo)
    if varias_areas:
        pdf.resumo(resultados)
    for resultado in resultados:
        if varias_areas:
            pdf.add_page()
        pdf.cartao_area(resultado)
        pdf.habilidades_para_revisar(resultado)
        pdf.questoes_erradas(resultado)
    return bytes(pdf.output())
