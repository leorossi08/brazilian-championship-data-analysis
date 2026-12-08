import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from brasileirao import analise  # noqa: E402
from brasileirao.escudos import PADRAO, escudo  # noqa: E402

# Divergente: azul (bom), cinza (neutro), vermelho (ruim).
CORES = {'Vitória': '#2a78d6', 'Empate': '#a8a69f', 'Derrota': '#e34948'}

st.set_page_config(page_title='Análise do Brasileirão', page_icon='⚽', layout='wide')


# cache_data: o Streamlit reexecuta o script a cada clique; isto evita reler o arquivo.
@st.cache_data
def carregar():
    partidas = analise.carregar_partidas()
    return partidas, analise.por_time(partidas)


def barras_resultado(grupos: dict, titulo: str):
    """Uma barra 100% empilhada por grupo, com o tamanho da amostra no rótulo."""
    partes = []
    for nome, linhas in grupos.items():
        if len(linhas):
            partes.append(analise.resumo_resultados(linhas).assign(grupo=f'{nome} (n={len(linhas)})'))
    if not partes:
        st.info(f'Sem dados para: {titulo}')
        return

    dados = pd.concat(partes)
    figura = px.bar(
        dados, x='percentual', y='grupo', color='resultado', orientation='h',
        title=titulo, color_discrete_map=CORES, text='percentual',
        category_orders={'resultado': analise.RESULTADOS, 'grupo': dados['grupo'].unique().tolist()},
        hover_data={'jogos': True, 'percentual': ':.1f', 'grupo': False})
    figura.update_traces(texttemplate='%{text:.0f}%', textposition='inside',
                         marker_line_color='white', marker_line_width=2)
    figura.update_layout(
        height=130 + 55 * len(partes), xaxis_title=None, yaxis_title=None,
        xaxis_visible=False, legend_title_text=None,
        legend=dict(orientation='h', y=1.02, yanchor='bottom', x=0))
    st.plotly_chart(figura, width='stretch')


partidas, times = carregar()

# --- Filtros ---------------------------------------------------------------
st.sidebar.image(PADRAO, width=100)
st.sidebar.title('Filtros')
anos = sorted(partidas['temporada'].unique().tolist(), reverse=True)
temporada = st.sidebar.selectbox('Temporada', anos, index=None, placeholder='Todas')
if temporada:
    times_do_ano = times[times['temporada'] == temporada]
    partidas = partidas[partidas['temporada'] == temporada]
else:
    times_do_ano = times
time = st.sidebar.selectbox(
    'Time', sorted(times_do_ano['time'].unique()), index=None, placeholder='Todos')
recorte = times_do_ano[times_do_ano['time'] == time] if time else times_do_ano
periodo = str(temporada) if temporada else f'{anos[-1]}–{anos[0]}'

# --- Resumo ----------------------------------------------------------------
if time:
    col_escudo, col_titulo = st.columns([1, 8])
    col_escudo.image(escudo(time), width=90)
    col_titulo.title(f'{time} · {periodo}')
    contagem = recorte['resultado'].value_counts()
    valores = {
        'Jogos': len(recorte),
        'Vitórias': contagem.get('Vitória', 0),
        'Empates': contagem.get('Empate', 0),
        'Derrotas': contagem.get('Derrota', 0),
        'Gols pró': recorte['gols_pro'].sum(),
        'Gols contra': recorte['gols_contra'].sum(),
    }
else:
    st.title(f'📊 Brasileirão Série A · {periodo}')
    gols = partidas['gols_mandante'].sum() + partidas['gols_visitante'].sum()
    valores = {
        'Partidas': f'{len(partidas):,}'.replace(',', '.'),
        'Gols': f'{gols:,}'.replace(',', '.'),
        'Gols por partida': f'{gols / len(partidas):.2f}'.replace('.', ','),
    }
for coluna, (rotulo, valor) in zip(st.columns(len(valores)), valores.items()):
    coluna.metric(rotulo, valor)

# --- Mando de campo --------------------------------------------------------
st.header('🏟️ Mando de campo')
casa = recorte[recorte['mando'] == 'Casa']
if time:
    barras_resultado({'Casa': casa, 'Fora': recorte[recorte['mando'] == 'Fora']},
                     f'{time}: em casa e fora')
else:
    barras_resultado({'Mandante': casa}, 'Resultado do mandante')

if not temporada:
    evolucao = analise.mando_por_temporada(recorte)
    # Anos sem jogos (time fora da Série A) aparecem como falha na linha.
    evolucao = evolucao.reindex(pd.RangeIndex(evolucao.index.min(), evolucao.index.max() + 1, name='temporada'))
    figura = px.line(evolucao.reset_index(), x='temporada', y=analise.RESULTADOS,
                     markers=True, color_discrete_map=CORES,
                     title='Resultados em casa, temporada a temporada (%)')
    figura.update_layout(hovermode='x unified', yaxis_title=None, xaxis_title=None, legend_title_text=None)
    figura.update_traces(hovertemplate='%{y:.1f}%')
    st.plotly_chart(figura, width='stretch')

# --- Classificação ---------------------------------------------------------
if temporada:
    st.header(f'🏆 Classificação {temporada}')
    st.dataframe(analise.classificacao(times, temporada), width='stretch')
    st.caption('Calculada pelos placares; não considera punições aplicadas pelo STJD.')
elif not time:
    st.header('🏆 Mais vitórias no período')
    mais_vitorias = recorte[recorte['resultado'] == 'Vitória']['time'].value_counts().head(5)
    for coluna, (nome, total) in zip(st.columns(5), mais_vitorias.items()):
        coluna.image(escudo(nome), width=80)
        coluna.metric(nome, total)

# --- Desempenho no jogo ----------------------------------------------------
st.header('🔍 O que acompanha a vitória?')
sujeito = f'o {time}' if time else 'o time'
st.caption(
    f'Resultado quando {sujeito} superou o adversário em cada critério. '
    'Há estatísticas de 2015 a 2023 e em 2025 (chutes no alvo só a partir de 2017); '
    '2024 e 2026 têm apenas placares.')
barras_resultado({
    'Mais posse': analise.teve_mais(recorte, 'posse_de_bola'),
    'Mais chutes': analise.teve_mais(recorte, 'chutes'),
    'Mais chutes no alvo': analise.teve_mais(recorte, 'chutes_no_alvo'),
    'Menos posse e mais chutes': analise.contra_ataque(recorte),
}, 'Resultado por critério')

# --- Dados -----------------------------------------------------------------
st.header('Partidas')
if time:
    partidas = partidas[(partidas['mandante'] == time) | (partidas['visitante'] == time)]
st.dataframe(partidas, width='stretch', hide_index=True)
