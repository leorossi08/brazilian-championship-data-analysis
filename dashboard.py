"""Interface Streamlit: menu lateral, filtros comuns e uma página por assunto.

Uso: streamlit run dashboard.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from brasileirao import componentes as ui  # noqa: E402
from brasileirao import tela  # noqa: E402
from brasileirao.escudos import PADRAO  # noqa: E402

st.set_page_config(page_title='O que ganha jogo no Brasileirão', page_icon=PADRAO)
st.html(ui.estilo())

pagina = st.navigation([
    st.Page('paginas/visao_geral.py', title='Visão geral', default=True),
    st.Page('paginas/classificacao.py', title='Classificação por rodada'),
    st.Page('paginas/previsao.py', title='Previsão de campeão'),
    st.Page('paginas/analises.py', title='Análises'),
])
try:
    partidas, times = tela.carregar()
except (FileNotFoundError, ValueError) as erro:
    st.error(str(erro))
    st.stop()

tela.desenhar_filtros(partidas, times)
pagina.run()
