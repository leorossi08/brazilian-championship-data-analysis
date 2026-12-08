"""O que as páginas Streamlit compartilham: carga com cache, filtros e pequenos blocos."""
import pandas as pd
import streamlit as st

from . import analise, carga
from . import componentes as ui


# cache_data: o Streamlit reexecuta o script a cada clique; isto evita reler o arquivo.
@st.cache_data
def carregar() -> tuple[pd.DataFrame, pd.DataFrame]:
    partidas = carga.carregar_partidas()
    return partidas, analise.por_time(partidas)


def filtros() -> tuple[int | None, str | None]:
    """Temporada e time escolhidos na barra lateral (None = todos)."""
    return st.session_state.get('temporada'), st.session_state.get('time')


def desenhar_filtros(partidas: pd.DataFrame, times: pd.DataFrame) -> None:
    anos = sorted(partidas['temporada'].unique().tolist(), reverse=True)
    temporada = st.sidebar.selectbox('Temporada', anos, index=None, placeholder='Todas', key='temporada')
    # Só aparece quem jogou no ano escolhido.
    opcoes = analise.times_disponiveis(times, temporada)
    escolhido = st.session_state.get('time')
    st.session_state['time'] = escolhido if escolhido in opcoes else None
    st.sidebar.selectbox('Time', opcoes, index=None, placeholder='Todos', key='time',
                         format_func=ui.nome_exibicao)


def grafico(figura) -> None:
    st.plotly_chart(figura, width='stretch', config={'displayModeBar': False})


def placares(grupos: dict[str, pd.DataFrame]) -> None:
    html = ui.placares(grupos)
    if html:
        st.html(html)
    else:
        st.info('Não há posse nem chutes registrados neste recorte, só os placares.')


def nota_de_cobertura(partidas: pd.DataFrame) -> str:
    """Diz de onde vêm os números e onde a coleta é parcial ou de outro provedor."""
    alvo = analise.cobertura(partidas, 'mandante_chutes_no_alvo')
    anos_alvo = alvo.index[alvo['com_dado'] > 0]
    nota = (f'Chutes no alvo: {ui.intervalo_anos(anos_alvo)}.' if len(anos_alvo)
            else 'Sem chutes no alvo neste período.')
    for temporada, ano in partidas.groupby('temporada'):
        com = ano[ano['mandante_posse_de_bola'].notna()]
        if len(com) and len(com) < 0.9 * len(ano):
            nota += (f' De {temporada} há posse e chutes de {len(com)} das {len(ano)} partidas '
                     f'(rodadas {com["rodada"].min()} a {com["rodada"].max()}).')
    outro = sorted(partidas.loc[partidas['fonte_estatisticas'] == 'sofascore', 'temporada'].unique())
    if outro:
        nota += f' Os dados de {ui.intervalo_anos(outro)} vêm de outro provedor, que mede um pouco diferente.'
    return nota
