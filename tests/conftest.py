import numpy as np
import pandas as pd
import pytest

from brasileirao.dados import colunas_estatisticas


@pytest.fixture
def criar_partida():
    """Fábrica de partida: estatísticas nulas, salvo as informadas."""
    def criar(mandante='Bahia', visitante='Santos', placar=(0, 0), temporada=2022, **valores):
        linha = {
            'temporada': temporada, 'rodada': 1, 'data': pd.Timestamp(temporada, 6, 1),
            'mandante': mandante, 'visitante': visitante,
            'gols_mandante': placar[0], 'gols_visitante': placar[1],
        }
        linha.update(dict.fromkeys(colunas_estatisticas(), np.nan))
        linha.update(valores)
        return linha
    return criar
