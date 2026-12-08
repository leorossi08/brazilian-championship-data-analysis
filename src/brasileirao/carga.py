"""Leitura e validação da tabela final de partidas."""
from pathlib import Path

import pandas as pd

from . import caminhos
from .dados import CHAVE, ESTATISTICAS, LADOS, colunas_estatisticas

OBRIGATORIAS = [*CHAVE, 'data', 'gols_mandante', 'gols_visitante']
COMO_GERAR = 'Gere o arquivo com: python scripts/build_dataset.py'


# Só limites que são impossíveis de violar; o resto vira aviso em qualidade.py.
PERCENTUAIS = ('posse_de_bola', 'precisao_passes')
FOLGA_POSSE = 2  # arredondamento: os dois lados somam de 98 a 102


def problemas_nas_estatisticas(partidas: pd.DataFrame) -> list[str]:
    problemas = []

    def anotar(linhas: pd.Series, descricao: str) -> None:
        if linhas.any():
            problemas.append(f'{descricao} em {int(linhas.sum())} partida(s)')

    for coluna in ESTATISTICAS:
        casa, fora = partidas[f'mandante_{coluna}'], partidas[f'visitante_{coluna}']
        anotar((casa < 0) | (fora < 0), f'{coluna} negativo')
        anotar(casa.isna() != fora.isna(), f'{coluna} preenchido de um lado só')
        if coluna in PERCENTUAIS:
            anotar((casa > 100) | (fora > 100), f'{coluna} acima de 100')
    for lado in LADOS:
        anotar(partidas[f'{lado}_chutes_no_alvo'] > partidas[f'{lado}_chutes'],
               f'chutes no alvo do {lado} acima do total de chutes')
    soma = partidas['mandante_posse_de_bola'] + partidas['visitante_posse_de_bola']
    anotar((soma - 100).abs() > FOLGA_POSSE, 'posse dos dois lados não soma 100')
    return problemas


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

    if (partidas['mandante'] == partidas['visitante']).any():
        raise ValueError('Há time jogando contra si mesmo.')
    problemas = problemas_nas_estatisticas(partidas)
    if problemas:
        raise ValueError('Estatísticas inválidas: ' + '; '.join(problemas))

    repetidas = partidas[partidas.duplicated(CHAVE)]
    if not repetidas.empty:
        exemplo = repetidas[CHAVE].head(3).to_dict('records')
        raise ValueError(f'{len(repetidas)} partidas repetidas, por exemplo: {exemplo}')
    return partidas


def carregar_partidas(caminho: Path = caminhos.PARTIDAS) -> pd.DataFrame:
    if not caminho.exists():
        raise FileNotFoundError(f'Arquivo não encontrado: {caminho}. {COMO_GERAR}')
    return validar_partidas(pd.read_parquet(caminho))
