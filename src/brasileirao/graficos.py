"""Figuras Plotly. Recebem dados prontos e devolvem a figura; não conhecem o Streamlit."""
import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

from .analise import RESULTADOS, resumo_resultados

# Divergente: azul (bom), cinza (neutro), vermelho (ruim).
CORES = {'Vitória': '#2a78d6', 'Empate': '#a8a69f', 'Derrota': '#e34948'}


def barras_resultado(grupos: dict[str, pd.DataFrame], titulo: str) -> Figure | None:
    """Uma barra 100% empilhada por grupo, com a amostra no rótulo.

    Grupos vazios são omitidos; devolve None se todos forem vazios.
    """
    partes = [
        resumo_resultados(linhas).assign(grupo=f'{nome} (n={len(linhas)})')
        for nome, linhas in grupos.items() if len(linhas)
    ]
    if not partes:
        return None

    dados = pd.concat(partes)
    figura = px.bar(
        dados, x='percentual', y='grupo', color='resultado', orientation='h',
        title=titulo, color_discrete_map=CORES, text='percentual',
        category_orders={'resultado': RESULTADOS, 'grupo': dados['grupo'].unique().tolist()},
        hover_data={'jogos': True, 'percentual': ':.1f', 'grupo': False})
    figura.update_traces(texttemplate='%{text:.0f}%', textposition='inside',
                         marker_line_color='white', marker_line_width=2)
    figura.update_layout(
        # Margens fixas: com as padrão, um gráfico de uma barra ficava sem área útil.
        height=110 + 55 * len(partes), margin=dict(t=90, b=10, l=10, r=10),
        xaxis_title=None, yaxis_title=None,
        xaxis_visible=False, legend_title_text=None,
        legend=dict(orientation='h', y=1.02, yanchor='bottom', x=0))
    return figura


def linhas_mando(evolucao: pd.DataFrame) -> Figure:
    """Recebe a saída de analise.mando_por_temporada."""
    figura = px.line(evolucao.reset_index(), x='temporada', y=RESULTADOS,
                     markers=True, color_discrete_map=CORES,
                     title='Resultados em casa, temporada a temporada (%)')
    figura.update_layout(hovermode='x unified', yaxis_title=None, xaxis_title=None,
                         legend_title_text=None)
    figura.update_traces(hovertemplate='%{y:.1f}%')
    return figura
