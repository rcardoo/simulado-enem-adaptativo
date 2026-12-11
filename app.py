"""Simulado ENEM adaptativo com Aprendizado por Reforço.

Execute com:
    streamlit run app.py
"""

import streamlit as st

from simulado.config import AUTOR, URL_AUTOR
from simulado.paginas.prova import pagina_simulado
from simulado.paginas.sobre import pagina_sobre

st.set_page_config(page_title="Simulado ENEM adaptativo", page_icon="📝", layout="centered")

navegacao = st.navigation(
    [
        st.Page(pagina_simulado, title="Simulado", icon="📝", default=True),
        st.Page(pagina_sobre, title="Sobre o projeto", icon="ℹ️", url_path="sobre"),
    ],
    position="top",
)
navegacao.run()

st.divider()
st.caption(f"Desenvolvido por [{AUTOR}]({URL_AUTOR}) · Projeto de estudo de Aprendizado por Reforço")
