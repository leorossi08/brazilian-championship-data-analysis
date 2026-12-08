import numpy as np
import pandas as pd
import pytest

from brasileirao import carga, dados, qualidade

DOIS_LADOS = dict(mandante_chutes=10.0, visitante_chutes=8.0,
                  mandante_chutes_no_alvo=4.0, visitante_chutes_no_alvo=3.0,
                  mandante_posse_de_bola=55.0, visitante_posse_de_bola=45.0)


def tabela(criar_partida, **valores):
    return pd.DataFrame([criar_partida(**{**DOIS_LADOS, **valores})])


def test_zero_real_e_ausencia_sao_aceitos(criar_partida):
    carga.validar_partidas(tabela(criar_partida, mandante_cartao_vermelho=0.0,
                                  visitante_cartao_vermelho=0.0))
    carga.validar_partidas(pd.DataFrame([criar_partida()]))  # tudo nulo


@pytest.mark.parametrize('valores, mensagem', [
    (dict(mandante_chutes=-1.0), 'chutes negativo'),
    (dict(mandante_chutes_no_alvo=11.0), 'acima do total'),
    (dict(mandante_posse_de_bola=101.0), 'acima de 100'),
    (dict(mandante_posse_de_bola=70.0), 'não soma 100'),
    (dict(visitante_chutes=np.nan), 'um lado só'),
])
def test_estatistica_invalida_e_recusada(criar_partida, valores, mensagem):
    with pytest.raises(ValueError, match=mensagem):
        carga.validar_partidas(tabela(criar_partida, **valores))


def test_cobertura_conta_zero_como_dado_e_nulo_como_ausencia(criar_partida):
    partidas = pd.DataFrame([
        criar_partida('Bahia', 'Santos', mandante_cartao_vermelho=0.0),
        criar_partida('Santos', 'Bahia'),
    ])
    linha = qualidade.cobertura_por_temporada(partidas).loc[2022]
    assert (linha['partidas'], linha['cartao_vermelho'], linha['chutes_no_alvo']) == (2, 1, 0)


def test_placar_divergente_entre_fontes_para_o_processo(criar_partida):
    nossa = pd.DataFrame([criar_partida(placar=(1, 0))])
    outra = pd.DataFrame([criar_partida(placar=(2, 0))])
    with pytest.raises(ValueError, match='divergem'):
        dados.conferir_placares(nossa, outra, 'teste')


def test_jogo_a_noite_no_brasil_nao_vira_o_dia_seguinte():
    data = dados.data_de_brasilia(pd.Series(['03/12/2026']), pd.Series(['00:30']))
    assert data[0] == pd.Timestamp('2026-12-02')


def test_dataset_gerado_passa_na_validacao_e_registra_a_fonte():
    partidas = carga.carregar_partidas()
    com_stats = partidas['mandante_chutes'].notna()
    assert partidas.loc[com_stats, 'fonte_estatisticas'].notna().all()
    assert partidas.loc[~com_stats, 'fonte_estatisticas'].isna().all()
