"""Figuras Plotly. Recebem dados prontos e devolvem a figura; não conhecem o Streamlit."""
import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure, Scatter

from .analise import RESULTADOS, resumo_resultados
from .times import nome_exibicao

# Verde e vermelho pedem um segundo sinal (daltonismo): sempre há rótulo ou posição fixa.
CORES = {'Vitória': '#12784a', 'Empate': '#b9bfbb', 'Derrota': '#c93a2b'}
CAMPEAO, TINTA, APAGADO, GRADE = '#f2b705', '#10231a', '#d5dbd7', '#e6ebe8'


def _limpar(figura: Figure, altura: int) -> Figure:
    figura.update_layout(
        height=altura, margin=dict(t=10, b=40, l=10, r=110), showlegend=False,
        paper_bgcolor='white', plot_bgcolor='white', font=dict(color=TINTA))
    figura.update_xaxes(showgrid=False, zeroline=False, fixedrange=True)
    figura.update_yaxes(gridcolor=GRADE, zeroline=False, fixedrange=True)
    return figura


def _rotular(figura: Figure, x: float, y: float, texto: str) -> None:
    """Nome na ponta da linha, no lugar de legenda."""
    figura.add_annotation(x=x, y=y, text=texto, showarrow=False, xanchor='left', xshift=8,
                          font=dict(color=TINTA, size=13))


def mando_casa_fora(evolucao: pd.DataFrame) -> Figure:
    """Quanto o mandante e o visitante venceram em cada temporada."""
    figura = Figure()
    for coluna, nome in (('Derrota', 'Visitante venceu'), ('Vitória', 'Mandante venceu')):
        figura.add_trace(Scatter(
            x=evolucao.index, y=evolucao[coluna], name=nome, mode='lines',
            line=dict(color=CORES[coluna], width=3),
            fill='tonexty' if coluna == 'Vitória' else None, fillcolor='rgba(18,120,74,.08)',
            hovertemplate='%{y:.0f}%'))
        _rotular(figura, evolucao.index[-1], evolucao[coluna].iloc[-1], nome.split()[0])
    _limpar(figura, 320).update_layout(hovermode='x unified')
    figura.update_yaxes(ticksuffix='%', rangemode='tozero')
    return figura


def corrida_do_titulo(pontos: pd.DataFrame, campeao: str, vice: str) -> Figure:
    """Campeão em destaque, vice em segundo plano, os demais ao fundo."""
    figura = Figure()
    demais = [t for t in pontos.columns if t not in (campeao, vice)]
    estilos = [(t, APAGADO, 1) for t in demais] + [(vice, TINTA, 2), (campeao, CAMPEAO, 5)]
    for time, cor, largura in estilos:
        figura.add_trace(Scatter(
            x=pontos.index, y=pontos[time], name=nome_exibicao(time), mode='lines',
            line=dict(color=cor, width=largura),
            hoverinfo='skip' if time in demais else None,
            hovertemplate=None if time in demais else '%{y} pts'))
    ultimo = pontos.index[-1]
    for time in (campeao, vice):
        _rotular(figura, ultimo, pontos[time].iloc[-1], nome_exibicao(time))
    _limpar(figura, 420).update_layout(hovermode='x unified')
    figura.update_xaxes(title='Jogos disputados')
    figura.update_yaxes(title='Pontos', rangemode='tozero')
    return figura


def posicoes(trajetoria: pd.DataFrame) -> Figure:
    """Posição final ano a ano; o topo é o 1º lugar e as falhas são anos fora da Série A."""
    campeao = trajetoria['posicao'] == 1
    figura = Figure(Scatter(
        x=trajetoria.index, y=trajetoria['posicao'], mode='lines+markers+text',
        line=dict(color=APAGADO, width=2),
        marker=dict(size=[18 if c else 10 for c in campeao],
                    color=[CAMPEAO if c else TINTA for c in campeao]),
        text=[f'{p:.0f}º' if pd.notna(p) else '' for p in trajetoria['posicao']],
        textposition='top center', textfont=dict(size=11),
        customdata=trajetoria['pontos'],
        hovertemplate='%{x}: %{y}º, %{customdata} pts<extra></extra>'))
    _limpar(figura, 340).update_layout(margin=dict(r=20))
    figura.update_yaxes(range=[trajetoria['times'].max() + 1, -1.5], tickvals=[1, 4, 10, 17, 20])
    return figura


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
