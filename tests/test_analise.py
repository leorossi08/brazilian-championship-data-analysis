import numpy as np
import pandas as pd
import pytest

from brasileirao import analise
from brasileirao.dados import ESTATISTICAS


def jogo(mandante, visitante, placar, posse=(np.nan, np.nan), chutes=(np.nan, np.nan)):
    linha = {'temporada': 2022, 'mandante': mandante, 'visitante': visitante,
             'gols_mandante': placar[0], 'gols_visitante': placar[1]}
    for coluna in ESTATISTICAS:
        linha[f'mandante_{coluna}'] = linha[f'visitante_{coluna}'] = np.nan
    linha['mandante_posse_de_bola'], linha['visitante_posse_de_bola'] = posse
    linha['mandante_chutes'], linha['visitante_chutes'] = chutes
    return linha


@pytest.fixture
def times():
    return analise.por_time(pd.DataFrame([
        jogo('Bahia', 'Santos', (0, 0)),
        jogo('Santos', 'Bahia', (2, 1), posse=(35.0, 65.0), chutes=(12, 9)),
    ]))


def test_cada_time_ve_o_proprio_resultado(times):
    santos = times[times['time'] == 'Santos']
    assert sorted(santos['resultado']) == ['Empate', 'Vitória']


def test_filtrar_time_nunca_traz_o_adversario(times):
    bahia = times[times['time'] == 'Bahia']
    assert analise.teve_mais(bahia, 'posse_de_bola')['resultado'].tolist() == ['Derrota']
    assert analise.teve_mais(bahia, 'chutes').empty


def test_jogo_sem_estatistica_conta_no_mando_mas_nao_na_posse(times):
    casa = times[times['mando'] == 'Casa']
    assert analise.resumo_resultados(casa)['jogos'].sum() == 2
    assert len(analise.teve_mais(times, 'posse_de_bola')) == 1


def test_contra_ataque(times):
    assert analise.contra_ataque(times)['time'].tolist() == ['Santos']


def test_resumo_vazio_nao_quebra(times):
    assert analise.resumo_resultados(times.iloc[0:0])['percentual'].tolist() == [0, 0, 0]


CAMPEOES = {
    2003: 'Cruzeiro', 2004: 'Santos', 2005: 'Corinthians', 2006: 'Sao Paulo',
    2007: 'Sao Paulo', 2008: 'Sao Paulo', 2009: 'Flamengo', 2010: 'Fluminense',
    2011: 'Corinthians', 2012: 'Fluminense', 2013: 'Cruzeiro', 2014: 'Cruzeiro',
    2015: 'Corinthians', 2016: 'Palmeiras', 2017: 'Corinthians', 2018: 'Palmeiras',
    2019: 'Flamengo', 2020: 'Flamengo', 2021: 'Atletico-MG', 2022: 'Palmeiras',
    2023: 'Palmeiras', 2024: 'Botafogo-RJ', 2025: 'Flamengo',
}


def test_campeoes_calculados_batem_com_os_oficiais():
    """Confere o dataset gerado de ponta a ponta."""
    times = analise.por_time(analise.carregar_partidas())
    calculados = {ano: analise.classificacao(times, ano).loc[1, 'time'] for ano in CAMPEOES}
    assert calculados == CAMPEOES
