import numpy as np
import pandas as pd
import pytest

from brasileirao import dados
from brasileirao.times import padronizar_time


def test_apelidos_viram_o_mesmo_time():
    assert padronizar_time('Botafogo') == padronizar_time('Botafogo RJ') == 'Botafogo-RJ'


def test_time_desconhecido_falha():
    with pytest.raises(ValueError):
        padronizar_time('Time Inventado')


def test_percentual_vira_numero_e_vazio_vira_nulo():
    resultado = dados.para_numero(pd.Series(['40%', '9%', 'None', '']))
    assert resultado[:2].tolist() == [40.0, 9.0]
    assert resultado[2:].isna().all()


def test_temporada_2020_termina_em_2021():
    datas = pd.to_datetime(pd.Series(['2021-02-25', '2021-05-29', '2026-01-28']))
    assert dados.temporada_da_data(datas).tolist() == [2020, 2021, 2026]


@pytest.fixture
def partida_zerada(criar_partida):
    """Como a fonte entrega um jogo sem coleta: tudo zero."""
    def criar(temporada=2022, **valores):
        zeros = dict.fromkeys(dados.colunas_estatisticas(), 0.0)
        return pd.DataFrame([criar_partida(temporada=temporada, **{**zeros, **valores})])
    return criar


def test_partida_sem_chutes_fica_toda_nula(partida_zerada):
    limpa = dados.marcar_ausentes(partida_zerada())
    assert np.isnan(limpa.loc[0, 'mandante_cartao_vermelho'])


def test_zero_real_e_preservado_quando_ha_dados(partida_zerada):
    limpa = dados.marcar_ausentes(partida_zerada(mandante_chutes=10.0, visitante_chutes=8.0))
    assert limpa.loc[0, 'mandante_cartao_vermelho'] == 0


def test_chutes_no_alvo_antes_de_2017_e_nulo(partida_zerada):
    limpa = dados.marcar_ausentes(
        partida_zerada(2016, mandante_chutes=10.0, mandante_chutes_no_alvo=3.0))
    assert np.isnan(limpa.loc[0, 'mandante_chutes_no_alvo'])


def test_completar_so_preenche_o_que_falta(criar_partida):
    partidas = pd.DataFrame([
        criar_partida('Bahia', 'Santos', mandante_chutes=10.0),
        criar_partida('Santos', 'Bahia'),
    ])
    partidas['rodada'] = pd.array([1, None], dtype='Int64')
    extra = partidas[dados.CHAVE].assign(
        rodada=7, mandante_chutes=3.0, visitante_chutes=4.0,
        mandante_posse_de_bola=60.0, visitante_posse_de_bola=40.0)

    completa = dados.completar_estatisticas(partidas, extra)

    assert completa['mandante_chutes'].tolist() == [10.0, 3.0]
    assert completa['rodada'].tolist() == [1, 7]
    assert completa['mandante_chutes_no_alvo'].isna().all()


def test_vermelho_ausente_vem_da_lista_de_cartoes():
    jogos = pd.DataFrame({'partida_id': [1, 2], 'mandante': ['Bahia', 'Bahia'], 'visitante': ['Santos', 'Remo']})
    estatisticas = pd.DataFrame({
        'partida_id': [1, 1, 2, 2], 'clube': ['mandante', 'visitante'] * 2,
        'chutes': [10, 8, 9, 7], 'cartao_vermelho': [None, None, None, None]}).astype({'cartao_vermelho': float})
    cartoes = pd.DataFrame({'partida_id': [1, 1], 'clube': ['Santos', 'Bahia'], 'cartao': ['Vermelho', 'Amarelo']})

    vermelhos = dados.vermelhos_pelos_lances(estatisticas, cartoes, jogos)['cartao_vermelho']

    assert vermelhos[:2].tolist() == [0, 1]
    assert vermelhos[2:].isna().all()  # sem lista de cartões, continua ausente
