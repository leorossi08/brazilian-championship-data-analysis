import pandas as pd
import pytest

from brasileirao import analise, carga


@pytest.fixture
def partidas(criar_partida):
    return pd.DataFrame([
        criar_partida('Bahia', 'Santos', (0, 0)),
        criar_partida('Santos', 'Bahia', (2, 1),
                      mandante_posse_de_bola=35.0, visitante_posse_de_bola=65.0,
                      mandante_chutes=12.0, visitante_chutes=9.0),
    ])


@pytest.fixture
def times(partidas):
    return analise.por_time(partidas)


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


def test_recorte_filtra_temporada_e_time(criar_partida):
    partidas = pd.DataFrame([
        criar_partida('Bahia', 'Santos', temporada=2021),
        criar_partida('Bahia', 'Santos', temporada=2022),
        criar_partida('Gremio', 'Vasco', temporada=2022),
    ])
    times = analise.por_time(partidas)

    tudo = analise.Recorte.criar(partidas, times)
    assert (tudo.periodo, len(tudo.partidas), len(tudo.linhas)) == ('2021–2022', 3, 6)

    santos = analise.Recorte.criar(partidas, times, 2022, 'Santos')
    assert (santos.periodo, len(santos.partidas)) == ('2022', 1)
    assert santos.linhas['time'].tolist() == ['Santos']
    assert analise.times_disponiveis(times, 2021) == ['Bahia', 'Santos']


def test_resumos_do_time(times, partidas):
    santos = times[times['time'] == 'Santos']
    assert analise.resumo_do_time(santos) == {
        'Jogos': 2, 'Vitórias': 1, 'Empates': 1, 'Derrotas': 0, 'Gols pró': 2, 'Gols contra': 1}
    assert analise.total_de_gols(partidas) == 3
    assert analise.mais_vitorias(times).to_dict() == {'Santos': 1}


def test_evolucao_do_mando_deixa_anos_sem_jogos_nulos(criar_partida):
    times = analise.por_time(pd.DataFrame([
        criar_partida(placar=(1, 0), temporada=2020),
        criar_partida(temporada=2022),
    ]))
    evolucao = analise.mando_por_temporada(times)
    assert evolucao.loc[2020].tolist() == [100, 0, 0]
    assert evolucao.loc[2021].isna().all()


CAMPEOES = {
    2003: 'Cruzeiro', 2004: 'Santos', 2005: 'Corinthians', 2006: 'Sao Paulo',
    2007: 'Sao Paulo', 2008: 'Sao Paulo', 2009: 'Flamengo', 2010: 'Fluminense',
    2011: 'Corinthians', 2012: 'Fluminense', 2013: 'Cruzeiro', 2014: 'Cruzeiro',
    2015: 'Corinthians', 2016: 'Palmeiras', 2017: 'Corinthians', 2018: 'Palmeiras',
    2019: 'Flamengo', 2020: 'Flamengo', 2021: 'Atletico-MG', 2022: 'Palmeiras',
    2023: 'Palmeiras', 2024: 'Botafogo-RJ', 2025: 'Flamengo', 2026: 'Flamengo',
}


def test_campeoes_calculados_batem_com_os_oficiais():
    """Confere o dataset gerado de ponta a ponta."""
    times = analise.por_time(carga.carregar_partidas())
    calculados = {ano: analise.classificacao(times, ano).loc[1, 'time'] for ano in CAMPEOES}
    assert calculados == CAMPEOES


def test_corrida_acumula_pontos_na_ordem_das_datas(criar_partida):
    partidas = pd.DataFrame([
        criar_partida('Santos', 'Bahia', (1, 0)),
        criar_partida('Bahia', 'Santos', (0, 0)),
    ])
    partidas['data'] = pd.to_datetime(['2022-08-01', '2022-05-01'])  # fora de ordem
    pontos = analise.corrida(analise.por_time(partidas), 2022)
    assert pontos['Santos'].tolist() == [1, 4]
    assert analise.lider_desde(pontos, 'Santos') == 1
    assert analise.lider_desde(pontos, 'Bahia') is None


def test_trajetoria_deixa_nulo_o_ano_fora_da_serie_a(criar_partida):
    times = analise.por_time(pd.DataFrame([
        criar_partida('Santos', 'Bahia', (1, 0), temporada=2020),
        criar_partida('Gremio', 'Bahia', (1, 0), temporada=2021),
        criar_partida('Santos', 'Bahia', (0, 1), temporada=2022),
    ]))
    posicoes = analise.trajetoria(times, 'Santos')['posicao']
    assert posicoes.loc[2020] == 1 and posicoes.loc[2022] == 2
    assert pd.isna(posicoes.loc[2021])


def test_intervalo_encolhe_com_mais_jogos_e_aceita_zero():
    pouco, muito = analise.intervalo_wilson(5, 10), analise.intervalo_wilson(500, 1000)
    assert muito[1] - muito[0] < pouco[1] - pouco[0]
    assert pouco[0] < 50 < pouco[1]
    assert analise.intervalo_wilson(0, 10)[0] == 0
    assert analise.intervalo_wilson(0, 0) == (0.0, 100.0)


def test_temporada_sem_a_estatistica_nao_entra(times, criar_partida):
    sem = analise.por_time(pd.DataFrame([criar_partida(temporada=2005)]))
    tudo = pd.concat([times, sem])
    assert analise.amostra_comum(tudo).empty  # falta chutes no alvo em todas
    anos = analise.por_temporada(analise.teve_mais(tudo, 'posse_de_bola'), minimo=1)
    assert anos['temporada'].tolist() == [2022]
    assert analise.por_temporada(tudo).empty  # menos que o mínimo de jogos
