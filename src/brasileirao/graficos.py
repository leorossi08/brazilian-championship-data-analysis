"""Figuras Plotly. Recebem dados prontos e devolvem a figura; não conhecem o Streamlit."""
import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure, Scatter

from .analise import RESULTADOS, resumo_resultados
from .times import nome_exibicao

# Verde e vermelho pedem um segundo sinal (daltonismo): sempre há rótulo ou posição fixa.
CORES = {'Vitória': '#1c9a60', 'Empate': '#9aa5a0', 'Derrota': '#de4b3a'}
# Sem cores de fundo, texto ou grade: o tema do Streamlit (claro ou escuro) cuida delas.
CAMPEAO, VICE, NEUTRO, APAGADO = '#f2b705', '#4a8fd6', '#7f8f87', 'rgba(128,140,134,.35)'


def _limpar(figura: Figure, altura: int) -> Figure:
    figura.update_layout(height=altura, margin=dict(t=10, b=40, l=10, r=110), showlegend=False)
    figura.update_xaxes(showgrid=False, zeroline=False, fixedrange=True)
    figura.update_yaxes(zeroline=False, fixedrange=True)
    return figura


def _rotular(figura: Figure, x: float, y: float, texto: str) -> None:
    """Nome na ponta da linha, no lugar de legenda."""
    figura.add_annotation(x=x, y=y, text=texto, showarrow=False, xanchor='left', xshift=8,
                          font=dict(size=13))


def mando_casa_fora(evolucao: pd.DataFrame) -> Figure:
    """Quanto o mandante e o visitante venceram em cada temporada."""
    figura = Figure()
    for coluna, nome in (('Derrota', 'Visitante venceu'), ('Vitória', 'Mandante venceu')):
        figura.add_trace(Scatter(
            x=evolucao.index, y=evolucao[coluna], name=nome, mode='lines',
            line=dict(color=CORES[coluna], width=3),
            fill='tonexty' if coluna == 'Vitória' else None, fillcolor='rgba(28,154,96,.12)',
            hovertemplate='%{y:.0f}%'))
        _rotular(figura, evolucao.index[-1], evolucao[coluna].iloc[-1], nome.split()[0])
    _limpar(figura, 320).update_layout(hovermode='x unified')
    figura.update_yaxes(ticksuffix='%', rangemode='tozero')
    return figura


def corrida_do_titulo(pontos: pd.DataFrame, campeao: str, vice: str) -> Figure:
    """Campeão em destaque, vice em segundo plano, os demais ao fundo."""
    figura = Figure()
    demais = [t for t in pontos.columns if t not in (campeao, vice)]
    estilos = [(t, APAGADO, 1) for t in demais] + [(vice, VICE, 2.5), (campeao, CAMPEAO, 5)]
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
                    color=[CAMPEAO if c else NEUTRO for c in campeao]),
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


def posicoes_por_rodada(evolucao: pd.DataFrame, rodada: int, destaque: list[str]) -> Figure:
    """Uma linha por clube até a rodada escolhida; o nome fica na ponta, na posição atual."""
    visivel = evolucao[evolucao['rodada'] <= rodada]
    clubes = visivel['time'].nunique()
    cores = dict(zip(destaque, (CAMPEAO, VICE), strict=False))
    figura = Figure()
    # Os destacados são desenhados por último, por cima.
    for time in sorted(visivel['time'].unique(), key=lambda t: t in cores):
        linha = visivel[visivel['time'] == time]
        figura.add_trace(Scatter(
            x=linha['rodada'], y=linha['posicao'], name=nome_exibicao(time),
            mode='lines+markers' if rodada == 1 else 'lines',
            line=dict(color=cores.get(time, APAGADO), width=4 if time in cores else 1.5),
            customdata=linha[['Pts', 'J']],
            hovertemplate=(f'<b>{nome_exibicao(time)}</b><br>Rodada %{{x}}: %{{y}}º<br>'
                           '%{customdata[0]} pts em %{customdata[1]} jogos<extra></extra>')))
        atual = linha.iloc[-1]
        _rotular(figura, atual['rodada'], atual['posicao'],
                 f'{atual["posicao"]}º {nome_exibicao(time)}')
    _limpar(figura, 90 + 24 * clubes).update_layout(
        hovermode='closest', margin=dict(r=150), hoverdistance=30)
    figura.update_yaxes(range=[clubes + 0.7, 0.3], dtick=1, showgrid=False)
    figura.update_xaxes(title='Rodada', range=[0.8, max(rodada, 2) + 0.2])
    return figura


def resultados_por_temporada(tabela: pd.DataFrame, parciais: set[int]) -> Figure:
    """Saída de analise.por_temporada, com barras de erro; anos de cobertura parcial vazados."""
    figura = Figure()
    # Formato além da cor: verde e vermelho se confundem para daltônicos.
    for coluna, nome, cor, forma in (('vitorias', 'Venceu', CORES['Vitória'], 'circle'),
                                     ('derrotas', 'Perdeu', CORES['Derrota'], 'diamond')):
        figura.add_trace(Scatter(
            x=tabela['temporada'], y=tabela[coluna], name=nome, mode='markers',
            marker=dict(color=cor, size=10, symbol=[
                f'{forma}-open' if a in parciais else forma for a in tabela['temporada']]),
            error_y=dict(type='data', symmetric=False, color=cor, thickness=1.5,
                         array=tabela[f'{coluna}_max'] - tabela[coluna],
                         arrayminus=tabela[coluna] - tabela[f'{coluna}_min']),
            customdata=tabela['jogos'],
            hovertemplate=f'{nome}: %{{y:.0f}}% de %{{customdata}} jogos'))
    _limpar(figura, 340).update_layout(
        hovermode='x unified', showlegend=True, legend=dict(orientation='h', y=1.12, x=0),
        margin=dict(t=40, r=20))
    figura.update_yaxes(ticksuffix='%', rangemode='tozero')
    figura.update_xaxes(dtick=1 if len(tabela) < 8 else 2)
    return figura
