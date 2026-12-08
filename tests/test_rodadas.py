import pandas as pd
import pytest

from brasileirao import analise, carga, previsao, rodadas


@pytest.fixture
def adiado(criar_partida):
    """A partida da rodada 1 entre Gremio e Vasco só aconteceu um mês depois."""
    jogos = [
        (1, '2022-04-10', 'Bahia', 'Santos', (1, 0)),
        (1, '2022-04-10', 'Remo', 'Sport', (0, 0)),
        (1, '2022-05-20', 'Gremio', 'Vasco', (5, 0)),
        (2, '2022-04-17', 'Santos', 'Bahia', (2, 0)),
        (2, '2022-04-17', 'Sport', 'Remo', (1, 0)),
        (3, '2022-05-27', 'Bahia', 'Remo', (1, 0)),
    ]
    linhas = []
    for rodada, data, casa, fora, placar in jogos:
        linha = criar_partida(casa, fora, placar)
        linha.update(rodada=rodada, data=pd.Timestamp(data))
        linhas.append(linha)
    return pd.DataFrame(linhas)


def test_jogo_adiado_so_conta_quando_aconteceu(adiado):
    times = analise.por_time(adiado)
    na_rodada_2 = rodadas.classificacao_na_rodada(adiado, times, 2022, 2).set_index('time')
    assert na_rodada_2.loc['Gremio', 'J'] == 0  # ainda não tinha jogado
    assert na_rodada_2.loc['Santos', 'J'] == 2
    assert len(na_rodada_2) == 6  # todos aparecem


def test_ultima_rodada_bate_com_a_classificacao_final():
    partidas = carga.carregar_partidas()
    times = analise.por_time(partidas)
    for ano in (2003, 2020, 2026):
        ultima = rodadas.datas_de_corte(partidas, ano).index[-1]
        na_rodada = rodadas.classificacao_na_rodada(partidas, times, ano, ultima)
        pd.testing.assert_frame_equal(na_rodada, analise.classificacao(times, ano), check_dtype=False)


def test_previsao_nao_le_resultados_futuros():
    partidas = carga.carregar_partidas()
    antes = previsao.probabilidades(partidas, 2025, 10, simulacoes=500)
    alterado = partidas.copy()
    corte = rodadas.datas_de_corte(partidas, 2025)[10]
    futuro = (alterado['temporada'] > 2025) | ((alterado['temporada'] == 2025) & (alterado['data'] > corte))
    alterado.loc[futuro, ['gols_mandante', 'gols_visitante']] = [9, 0]
    pd.testing.assert_series_equal(antes, previsao.probabilidades(alterado, 2025, 10, simulacoes=500))


def test_probabilidades_somam_um_e_temporada_decidida_da_certeza():
    partidas = carga.carregar_partidas()
    meio = previsao.probabilidades(partidas, 2026, 19, simulacoes=500)
    assert meio.sum() == pytest.approx(1)
    fim = previsao.probabilidades(partidas, 2026, 38, simulacoes=100)
    assert fim.index[0] == 'Flamengo' and fim.iloc[0] == 1


def test_primeira_temporada_nao_tem_previsao():
    with pytest.raises(ValueError, match='temporada anterior'):
        previsao.probabilidades(carga.carregar_partidas(), 2003, 10)
