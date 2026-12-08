"""Interface Streamlit. Uso: streamlit run dashboard.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from brasileirao import analise, carga, graficos  # noqa: E402
from brasileirao.escudos import PADRAO, escudo  # noqa: E402


# cache_data: o Streamlit reexecuta o script a cada clique; isto evita reler o arquivo.
@st.cache_data
def carregar() -> tuple[pd.DataFrame, pd.DataFrame]:
    partidas = carga.carregar_partidas()
    return partidas, analise.por_time(partidas)


def milhar(numero: int) -> str:
    return f'{numero:,}'.replace(',', '.')


def mostrar_barras(grupos: dict[str, pd.DataFrame], titulo: str) -> None:
    figura = graficos.barras_resultado(grupos, titulo)
    if figura is None:
        st.info(f'Sem dados para: {titulo}')
    else:
        st.plotly_chart(figura, width='stretch')


def filtros(partidas: pd.DataFrame, times: pd.DataFrame) -> analise.Recorte:
    st.sidebar.image(PADRAO, width=100)
    st.sidebar.title('Filtros')
    anos = sorted(partidas['temporada'].unique().tolist(), reverse=True)
    temporada = st.sidebar.selectbox('Temporada', anos, index=None, placeholder='Todas')
    time = st.sidebar.selectbox(
        'Time', analise.times_disponiveis(times, temporada), index=None, placeholder='Todos')
    return analise.Recorte.criar(partidas, times, temporada, time)


def secao_resumo(recorte: analise.Recorte) -> None:
    if recorte.time:
        col_escudo, col_titulo = st.columns([1, 8])
        col_escudo.image(escudo(recorte.time), width=90)
        col_titulo.title(f'{recorte.time} · {recorte.periodo}')
        valores = analise.resumo_do_time(recorte.linhas)
    else:
        st.title(f'📊 Brasileirão Série A · {recorte.periodo}')
        jogos = len(recorte.partidas)
        gols = analise.total_de_gols(recorte.partidas)
        valores = {
            'Partidas': milhar(jogos),
            'Gols': milhar(gols),
            'Gols por partida': f'{gols / jogos:.2f}'.replace('.', ','),
        }
    for coluna, (rotulo, valor) in zip(st.columns(len(valores)), valores.items(), strict=True):
        coluna.metric(rotulo, valor)


def secao_mando(recorte: analise.Recorte) -> None:
    st.header('🏟️ Mando de campo')
    linhas = recorte.linhas
    casa = linhas[linhas['mando'] == 'Casa']
    if recorte.time:
        mostrar_barras({'Casa': casa, 'Fora': linhas[linhas['mando'] == 'Fora']},
                       f'{recorte.time}: em casa e fora')
    else:
        mostrar_barras({'Mandante': casa}, 'Resultado do mandante')

    if not recorte.temporada:
        evolucao = analise.mando_por_temporada(linhas)
        st.plotly_chart(graficos.linhas_mando(evolucao), width='stretch')


def secao_classificacao(recorte: analise.Recorte, times: pd.DataFrame) -> None:
    if recorte.temporada:
        st.header(f'🏆 Classificação {recorte.temporada}')
        st.dataframe(analise.classificacao(times, recorte.temporada), width='stretch')
        st.caption('Calculada pelos placares; não considera punições aplicadas pelo STJD.')
    elif not recorte.time:
        st.header('🏆 Mais vitórias no período')
        lideres = analise.mais_vitorias(recorte.linhas)
        for coluna, (nome, total) in zip(st.columns(5), lideres.items(), strict=False):
            coluna.image(escudo(nome), width=80)
            coluna.metric(nome, total)


def secao_desempenho(recorte: analise.Recorte) -> None:
    st.header('🔍 O que acompanha a vitória?')
    sujeito = f'o {recorte.time}' if recorte.time else 'o time'
    st.caption(
        f'Resultado quando {sujeito} superou o adversário em cada critério. '
        'Há estatísticas de 2015 a 2023 e em 2025 (chutes no alvo só a partir de 2017); '
        '2024 e 2026 têm apenas placares.')
    mostrar_barras(analise.criterios(recorte.linhas), 'Resultado por critério')


def main() -> None:
    st.set_page_config(page_title='Análise do Brasileirão', page_icon='⚽', layout='wide')
    try:
        partidas, times = carregar()
    except (FileNotFoundError, ValueError) as erro:
        st.error(str(erro))
        st.stop()

    recorte = filtros(partidas, times)
    secao_resumo(recorte)
    secao_mando(recorte)
    secao_classificacao(recorte, times)
    secao_desempenho(recorte)
    st.header('Partidas')
    st.dataframe(recorte.partidas, width='stretch', hide_index=True)


main()
