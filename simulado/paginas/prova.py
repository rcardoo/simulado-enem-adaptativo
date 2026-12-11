"""Página do simulado: escolha do modo, aplicação das questões e resultado."""

import json
import re

import numpy as np
import pandas as pd
import streamlit as st

from simulado.agente import escolher_acao
from simulado.ambiente import NOMES_ACOES, Simulado
from simulado.config import AREAS, ARQUIVO_AGENTES, ARQUIVO_BANCO, ARQUIVO_HABILIDADES, ORDEM_AREAS
from simulado.relatorio import gerar_pdf, resultado_da_area

LETRAS = "ABCDE"


@st.cache_data
def carregar_dados() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, np.ndarray]]:
    banco = pd.read_csv(ARQUIVO_BANCO)
    habilidades = pd.read_csv(ARQUIVO_HABILIDADES)
    agentes = dict(np.load(ARQUIVO_AGENTES))
    return banco, habilidades, agentes


def _sem_letra_inicial(texto: str, letra: str) -> str:
    return re.sub(rf"^{letra}\s+(?=[A-ZÀ-Úa-zà-ú])", "", texto.strip())


def _escapar_cifrao(texto: str) -> str:
    return texto.replace("$", r"\$")


def _proxima_questao(sim: Simulado) -> None:
    _, _, agentes = carregar_dados()
    acao = escolher_acao(agentes[sim.area], sim)
    st.session_state.questao = sim.proxima_questao(acao)
    st.session_state.acao = acao


def _area_atual() -> Simulado:
    estado = st.session_state
    return estado.simulados[estado.areas[estado.indice_area]]


def _comecar(areas: list[str], nome: str) -> None:
    banco, _, _ = carregar_dados()
    rng = np.random.default_rng()
    estado = st.session_state
    estado.nome = nome
    estado.areas = areas
    estado.indice_area = 0
    estado.respostas = {}
    estado.simulados = {}
    for area in areas:
        sim = Simulado(banco, area)
        sim.reset(rng)
        estado.simulados[area] = sim
    _proxima_questao(_area_atual())
    estado.fase = "prova"


def _responder(letra: str) -> None:
    estado = st.session_state
    sim = _area_atual()
    questao = sim.questoes.iloc[estado.questao]
    estado.respostas[questao.id] = letra
    sim.registrar(estado.questao, letra == questao.gabarito)
    if not sim.terminou:
        _proxima_questao(sim)
    elif estado.indice_area + 1 < len(estado.areas):
        estado.indice_area += 1
        _proxima_questao(_area_atual())
    else:
        estado.fase = "fim"


def _encerrar() -> None:
    st.session_state.fase = "fim"


def _tela_inicio() -> None:
    st.title("📝 Simulado ENEM adaptativo")
    st.markdown(
        "Responda questões **reais** do ENEM (2022 e 2023). A cada resposta, um **agente de inteligência "
        "artificial** escolhe a próxima questão: mais difícil se você acertou, mais fácil se errou. "
        "No final, você baixa um **relatório em PDF** com a sua nota estimada e os assuntos para revisar."
    )
    st.caption(
        "Projeto de estudo de Aprendizado por Reforço. Veja como foi feito em **Sobre o projeto**, "
        "no menu do topo (em telas pequenas, no botão »)."
    )
    nome = st.text_input("Seu nome (opcional, aparece no relatório)")
    modo = st.radio(
        "Que simulado você quer fazer?", ["Uma área (45 questões)", "ENEM completo (180 questões, as 4 áreas)"]
    )
    if modo.startswith("Uma"):
        areas = [st.selectbox("Área", ORDEM_AREAS, format_func=AREAS.get)]
    else:
        areas = ORDEM_AREAS
        st.caption(
            "Ordem: Linguagens → Humanas → Natureza → Matemática, como no ENEM. "
            "Você pode encerrar quando quiser e ver o relatório do que já respondeu."
        )
    st.button("Começar", type="primary", on_click=_comecar, args=(areas, nome.strip()))


def _tela_prova() -> None:
    estado = st.session_state
    sim = _area_atual()
    questao = sim.questoes.iloc[estado.questao]
    respondidas = sum(s.respondidas for s in estado.simulados.values())
    total = sum(s.n_questoes for s in estado.simulados.values())

    progresso = f"**{AREAS[sim.area]}** · questão {sim.respondidas + 1} de {sim.n_questoes}"
    if len(estado.areas) > 1:
        progresso += f" · {respondidas + 1} de {total} no total"
    st.caption(progresso)
    st.progress(respondidas / total)
    st.caption(f"🤖 O agente escolheu uma questão **{NOMES_ACOES[estado.acao]}** para você (ENEM {questao.ano}).")

    st.markdown(_escapar_cifrao(questao.enunciado))
    alternativas = [_sem_letra_inicial(t, LETRAS[i]) for i, t in enumerate(json.loads(questao.alternativas))]
    escolha = st.radio(
        "Sua resposta",
        range(len(alternativas)),
        index=None,
        key=f"resposta_{questao.id}",
        format_func=lambda i: _escapar_cifrao(f"{LETRAS[i]}) {alternativas[i]}"),
    )

    coluna_responder, coluna_encerrar = st.columns(2)
    coluna_responder.button(
        "Responder",
        type="primary",
        disabled=escolha is None,
        width="stretch",
        on_click=_responder,
        args=(LETRAS[escolha] if escolha is not None else "",),
    )
    coluna_encerrar.button("Encerrar e ver relatório", width="stretch", on_click=_encerrar, disabled=respondidas == 0)


def _tela_resultado() -> None:
    estado = st.session_state
    _, habilidades, _ = carregar_dados()
    st.title("📊 Seu resultado")
    resultados = [
        resultado_da_area(estado.simulados[area], estado.respostas, habilidades)
        for area in estado.areas
        if estado.simulados[area].respondidas > 0
    ]

    for resultado in resultados:
        st.subheader(AREAS[resultado.area])
        coluna_nota, coluna_acertos = st.columns(2)
        coluna_nota.metric("Nota estimada", f"{resultado.nota:.0f}")
        coluna_acertos.metric("Acertos", f"{resultado.acertos} de {resultado.respondidas}")
        st.caption(f"Provavelmente entre **{resultado.nota_min:.0f}** e **{resultado.nota_max:.0f}**.")
        if not resultado.revisar.empty:
            st.markdown("**Assuntos para revisar**")
            for _, habilidade in resultado.revisar.iterrows():
                erros = "erro" if habilidade.erros == 1 else "erros"
                st.markdown(f"- **H{habilidade.habilidade}** ({habilidade.erros} {erros}): {habilidade.texto}")

    st.divider()
    st.download_button(
        "📄 Baixar relatório em PDF",
        data=gerar_pdf(resultados, estado.nome),
        file_name="relatorio_simulado_enem.pdf",
        mime="application/pdf",
        type="primary",
    )
    st.caption(
        "Envie o PDF para o seu professor ou use para organizar seus estudos. "
        "A nota é uma estimativa e não substitui a nota oficial do ENEM."
    )
    if st.button("Fazer outro simulado"):
        estado.clear()
        st.rerun()


def pagina_simulado() -> None:
    fase = st.session_state.get("fase", "inicio")
    if fase == "inicio":
        _tela_inicio()
    elif fase == "prova":
        _tela_prova()
    else:
        _tela_resultado()
