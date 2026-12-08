import pandas as pd
import pytest

from brasileirao import carga


@pytest.fixture
def tabela(criar_partida):
    return pd.DataFrame([criar_partida()])


def test_tabela_valida_passa(tabela):
    assert carga.validar_partidas(tabela) is tabela


@pytest.mark.parametrize('estragar, mensagem', [
    (lambda t: t.drop(columns='gols_mandante'), 'Colunas ausentes'),
    (lambda t: t.iloc[0:0], 'vazia'),
    (lambda t: t.assign(mandante=None), 'nulos'),
    (lambda t: t.assign(gols_visitante=-1), 'negativos'),
    (lambda t: pd.concat([t, t]), 'repetidas'),
])
def test_tabela_invalida_explica_o_motivo(tabela, estragar, mensagem):
    with pytest.raises(ValueError, match=mensagem):
        carga.validar_partidas(estragar(tabela))


def test_arquivo_ausente_diz_como_gerar(tmp_path):
    with pytest.raises(FileNotFoundError, match='build_dataset.py'):
        carga.carregar_partidas(tmp_path / 'nao_existe.parquet')
