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


def partida(temporada=2022, **valores):
    linha = {'temporada': temporada}
    for lado in ('mandante', 'visitante'):
        for coluna in dados.ESTATISTICAS:
            linha[f'{lado}_{coluna}'] = valores.get(f'{lado}_{coluna}', 0.0)
    return pd.DataFrame([linha])


def test_partida_sem_chutes_fica_toda_nula():
    limpa = dados.marcar_ausentes(partida())
    assert np.isnan(limpa.loc[0, 'mandante_cartao_vermelho'])


def test_zero_real_e_preservado_quando_ha_dados():
    limpa = dados.marcar_ausentes(partida(mandante_chutes=10.0, visitante_chutes=8.0))
    assert limpa.loc[0, 'mandante_cartao_vermelho'] == 0


def test_chutes_no_alvo_antes_de_2017_e_nulo():
    limpa = dados.marcar_ausentes(
        partida(2016, mandante_chutes=10.0, mandante_chutes_no_alvo=3.0))
    assert np.isnan(limpa.loc[0, 'mandante_chutes_no_alvo'])
