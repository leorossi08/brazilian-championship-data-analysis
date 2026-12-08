"""Leitura e validação da tabela final de partidas."""
from pathlib import Path

import pandas as pd

from . import caminhos
from .dados import CHAVE, colunas_estatisticas

OBRIGATORIAS = [*CHAVE, 'data', 'gols_mandante', 'gols_visitante']
COMO_GERAR = 'Gere o arquivo com: python scripts/build_dataset.py'


def validar_partidas(partidas: pd.DataFrame) -> pd.DataFrame:
    """Devolve a própria tabela ou levanta ValueError dizendo o que está errado."""
    faltando = [c for c in [*OBRIGATORIAS, 'rodada', *colunas_estatisticas()] if c not in partidas]
    if faltando:
        raise ValueError(f'Colunas ausentes: {", ".join(faltando)}')
    if partidas.empty:
        raise ValueError('A tabela de partidas está vazia.')

    nulas = [c for c in OBRIGATORIAS if partidas[c].isna().any()]
    if nulas:
        raise ValueError(f'Valores nulos em colunas obrigatórias: {", ".join(nulas)}')
    if (partidas[['gols_mandante', 'gols_visitante']] < 0).any(axis=None):
        raise ValueError('Há placares negativos.')

    repetidas = partidas[partidas.duplicated(CHAVE)]
    if not repetidas.empty:
        exemplo = repetidas[CHAVE].head(3).to_dict('records')
        raise ValueError(f'{len(repetidas)} partidas repetidas, por exemplo: {exemplo}')
    return partidas


def carregar_partidas(caminho: Path = caminhos.PARTIDAS) -> pd.DataFrame:
    if not caminho.exists():
        raise FileNotFoundError(f'Arquivo não encontrado: {caminho}. {COMO_GERAR}')
    return validar_partidas(pd.read_parquet(caminho))
