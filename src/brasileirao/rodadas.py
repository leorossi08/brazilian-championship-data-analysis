"""A temporada vista rodada a rodada, sem usar nada que ainda não tinha acontecido.

Há partidas adiadas por semanas. Por isso a "rodada N" é um instante no calendário
(quando o grosso da rodada terminou), e não o conjunto de jogos com número até N.
"""
import pandas as pd

from .analise import classificacao

JANELA_DIAS = 4  # jogos até 4 dias da data mediana fazem parte do bloco principal da rodada


def datas_de_corte(partidas: pd.DataFrame, temporada: int) -> pd.Series:
    """Para cada rodada, a data até a qual os resultados são conhecidos."""
    ano = partidas[partidas['temporada'] == temporada].dropna(subset=['rodada'])
    cortes = {}
    for rodada, jogos in ano.groupby('rodada'):
        mediana = jogos['data'].median().normalize()
        bloco = jogos[(jogos['data'] - mediana).abs() <= pd.Timedelta(days=JANELA_DIAS)]
        cortes[int(rodada)] = (bloco if len(bloco) else jogos)['data'].max()
    if not cortes:
        return pd.Series(dtype='datetime64[ns]')
    serie = pd.Series(cortes).sort_index().cummax()
    serie.iloc[-1] = ano['data'].max()  # na última rodada, a temporada está completa
    return serie


def ate_a_rodada(linhas: pd.DataFrame, partidas: pd.DataFrame, temporada: int, rodada: int) -> pd.DataFrame:
    """Recorta partidas (ou linhas por time) ao que se sabia ao fim da rodada."""
    corte = datas_de_corte(partidas, temporada)[rodada]
    return linhas[(linhas['temporada'] == temporada) & (linhas['data'] <= corte)]


def classificacao_na_rodada(partidas: pd.DataFrame, times: pd.DataFrame,
                            temporada: int, rodada: int) -> pd.DataFrame:
    """Mesma pontuação e desempate da classificação final; quem não jogou aparece zerado."""
    jogados = ate_a_rodada(times, partidas, temporada, rodada)
    tabela = classificacao(jogados, temporada)
    clubes = times.loc[times['temporada'] == temporada, 'time'].unique()
    ausentes = sorted(set(clubes) - set(tabela['time']))
    if ausentes:
        zeros = pd.DataFrame({'time': ausentes}).assign(**dict.fromkeys(tabela.columns[1:], 0))
        tabela = pd.concat([tabela, zeros]).sort_values(
            ['Pts', 'V', 'SG', 'GP'], ascending=False, kind='stable', ignore_index=True)
        tabela.index += 1
    return tabela


def evolucao_posicoes(partidas: pd.DataFrame, times: pd.DataFrame, temporada: int) -> pd.DataFrame:
    """Uma linha por (rodada, time) com posição, pontos e jogos."""
    quadros = []
    for rodada in datas_de_corte(partidas, temporada).index:
        tabela = classificacao_na_rodada(partidas, times, temporada, rodada)
        quadros.append(tabela[['time', 'Pts', 'J']].assign(posicao=tabela.index, rodada=rodada))
    return pd.concat(quadros, ignore_index=True)
