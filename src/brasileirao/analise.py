"""Análises usadas pelo dashboard e pelo notebook."""
from pathlib import Path

import numpy as np
import pandas as pd

from .dados import ESTATISTICAS

CAMINHO_PARTIDAS = Path(__file__).resolve().parents[2] / 'data' / 'processed' / 'partidas.parquet'
RESULTADOS = ['Vitória', 'Empate', 'Derrota']


def carregar_partidas() -> pd.DataFrame:
    return pd.read_parquet(CAMINHO_PARTIDAS)


def por_time(partidas: pd.DataFrame) -> pd.DataFrame:
    """Cada partida vira duas linhas, uma do ponto de vista de cada time.

    Colunas `_pro` são do time da linha; `_contra`, do adversário.
    """
    lados = []
    for eu, outro, mando in (('mandante', 'visitante', 'Casa'), ('visitante', 'mandante', 'Fora')):
        nomes = {eu: 'time', outro: 'adversario', f'gols_{eu}': 'gols_pro', f'gols_{outro}': 'gols_contra'}
        for coluna in ESTATISTICAS:
            nomes[f'{eu}_{coluna}'] = f'{coluna}_pro'
            nomes[f'{outro}_{coluna}'] = f'{coluna}_contra'
        lados.append(partidas.rename(columns=nomes).assign(mando=mando))

    times = pd.concat(lados, ignore_index=True)
    times['resultado'] = np.select(
        [times['gols_pro'] > times['gols_contra'], times['gols_pro'] == times['gols_contra']],
        ['Vitória', 'Empate'], default='Derrota')
    return times


def resumo_resultados(linhas: pd.DataFrame) -> pd.DataFrame:
    """Jogos e percentual de cada resultado, sempre nas três categorias."""
    jogos = linhas['resultado'].value_counts().reindex(RESULTADOS, fill_value=0)
    total = jogos.sum()
    return pd.DataFrame({
        'resultado': RESULTADOS,
        'jogos': jogos.to_numpy(),
        'percentual': (jogos / total * 100).to_numpy() if total else 0.0,
    })


def teve_mais(times: pd.DataFrame, estatistica: str) -> pd.DataFrame:
    """Jogos em que o time superou o adversário. Dado nulo nunca entra."""
    return times[times[f'{estatistica}_pro'] > times[f'{estatistica}_contra']]


def contra_ataque(times: pd.DataFrame) -> pd.DataFrame:
    """Menos posse e mais chutes que o adversário."""
    menos_posse = times['posse_de_bola_pro'] < times['posse_de_bola_contra']
    return times[menos_posse & (times['chutes_pro'] > times['chutes_contra'])]


def classificacao(times: pd.DataFrame, temporada: int) -> pd.DataFrame:
    """Tabela calculada pelos placares (não aplica punições do STJD).

    Desempate: pontos, vitórias, saldo e gols pró.
    """
    ano = times[times['temporada'] == temporada]
    ano = ano.assign(
        v=ano['resultado'] == 'Vitória',
        e=ano['resultado'] == 'Empate',
        d=ano['resultado'] == 'Derrota')
    tabela = ano.groupby('time', as_index=False).agg(
        J=('resultado', 'size'), V=('v', 'sum'), E=('e', 'sum'), D=('d', 'sum'),
        GP=('gols_pro', 'sum'), GC=('gols_contra', 'sum'))
    tabela['SG'] = tabela['GP'] - tabela['GC']
    tabela['Pts'] = 3 * tabela['V'] + tabela['E']
    tabela = tabela.sort_values(['Pts', 'V', 'SG', 'GP'], ascending=False, ignore_index=True)
    tabela.index += 1
    return tabela[['time', 'Pts', 'J', 'V', 'E', 'D', 'GP', 'GC', 'SG']]


def mando_por_temporada(times: pd.DataFrame) -> pd.DataFrame:
    """Percentual de resultados do mandante em cada temporada."""
    casa = times[times['mando'] == 'Casa']
    tabela = pd.crosstab(casa['temporada'], casa['resultado'], normalize='index') * 100
    return tabela.reindex(columns=RESULTADOS, fill_value=0.0)
