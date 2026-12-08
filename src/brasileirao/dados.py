"""Leitura e limpeza das três fontes, até a tabela única de partidas."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .times import padronizar_time

ESTATISTICAS = [
    'chutes', 'chutes_no_alvo', 'posse_de_bola', 'passes', 'precisao_passes',
    'faltas', 'cartao_amarelo', 'cartao_vermelho', 'impedimentos', 'escanteios',
]
LADOS = ('mandante', 'visitante')
CHAVE = ['temporada', *LADOS]
PRIMEIRO_ANO_FOOTBALL_DATA = 2012
PRIMEIRO_ANO_JSON = 2025
# Antes disso a fonte registra quase só zeros em "chutes no alvo".
PRIMEIRO_ANO_CHUTES_NO_ALVO = 2017

NOMES_JSON = {
    'Chutes': 'chutes',
    'Chutes a gol': 'chutes_no_alvo',
    'Posse de bola': 'posse_de_bola',
    'Passes': 'passes',
    'Precisão de passe': 'precisao_passes',
    'Faltas': 'faltas',
    'Cartões amarelos': 'cartao_amarelo',
    'Cartões vermelhos': 'cartao_vermelho',
    'Impedimentos': 'impedimentos',
    'Escanteios': 'escanteios',
}


def colunas_estatisticas(estatisticas: list[str] = ESTATISTICAS) -> list[str]:
    """Nomes das colunas dos dois lados: mandante_chutes, ..., visitante_chutes."""
    return [f'{lado}_{coluna}' for lado in LADOS for coluna in estatisticas]


def para_numero(serie: pd.Series) -> pd.Series:
    """'40%' -> 40.0; '', 'None' e lixo viram nulo."""
    texto = serie.astype(str).str.rstrip('%')
    return pd.to_numeric(texto, errors='coerce').astype(float)


def temporada_da_data(data: pd.Series) -> pd.Series:
    """O campeonato de 2020 terminou em fevereiro de 2021."""
    atrasado = (data.dt.year == 2021) & (data.dt.month <= 2)
    return data.dt.year - atrasado.astype(int)


def marcar_ausentes(partidas: pd.DataFrame) -> pd.DataFrame:
    """Troca por nulo os zeros que significam 'ninguém coletou'."""
    df = partidas.copy()

    def zerado_nos_dois(coluna):
        return (df[f'mandante_{coluna}'].fillna(0) == 0) & (df[f'visitante_{coluna}'].fillna(0) == 0)

    def anular(linhas, colunas):
        df.loc[linhas, colunas_estatisticas(colunas)] = np.nan

    # Sem nenhum chute dos dois lados: a partida não tem estatística alguma.
    anular(zerado_nos_dois('chutes'), ESTATISTICAS)
    for coluna in ('chutes_no_alvo', 'posse_de_bola', 'passes', 'precisao_passes'):
        anular(zerado_nos_dois(coluna), [coluna])
    anular(df['temporada'] < PRIMEIRO_ANO_CHUTES_NO_ALVO, ['chutes_no_alvo'])
    return df


def ler_adaoduque(pasta: Path) -> pd.DataFrame:
    """Partidas de 2003 a 2024, com as estatísticas de cada lado em colunas."""
    partidas = pd.read_csv(pasta / 'campeonato-brasileiro-full.csv')
    stats = pd.read_csv(pasta / 'campeonato-brasileiro-estatisticas-full.csv')

    partidas['data'] = pd.to_datetime(partidas['data'], format='%d/%m/%Y')
    partidas['temporada'] = temporada_da_data(partidas['data'])
    partidas = partidas.rename(columns={
        'ID': 'partida_id', 'rodata': 'rodada',
        'mandante_Placar': 'gols_mandante', 'visitante_Placar': 'gols_visitante',
    })
    for lado in LADOS:
        partidas[lado] = partidas[lado].map(padronizar_time)

    stats['clube'] = stats['clube'].map(padronizar_time)
    for coluna in ESTATISTICAS:
        stats[coluna] = para_numero(stats[coluna])

    orfas = stats.merge(
        partidas.melt(id_vars='partida_id', value_vars=list(LADOS), value_name='clube'),
        on=['partida_id', 'clube'], how='left', indicator=True)
    if (orfas['_merge'] == 'left_only').any():
        exemplo = orfas.loc[orfas['_merge'] == 'left_only', ['partida_id', 'clube']].head(3)
        raise ValueError(f'Estatísticas sem partida correspondente:\n{exemplo.to_string(index=False)}')

    # Uma linha por (partida, clube) vira duas famílias de colunas na partida.
    for lado in LADOS:
        do_lado = stats[['partida_id', 'clube', *ESTATISTICAS]].rename(
            columns={'clube': lado, **{c: f'{lado}_{c}' for c in ESTATISTICAS}})
        partidas = partidas.merge(do_lado, on=['partida_id', lado], how='left', validate='1:1')
    return partidas


def ler_json_temporada(caminho: Path, temporada: int) -> pd.DataFrame:
    """Converte o JSON por rodada para o mesmo formato de ler_adaoduque."""
    rodadas = json.loads(caminho.read_text(encoding='utf-8'))
    linhas = []
    for rodada, jogos in rodadas.items():
        for jogo in jogos:
            dia, mes = jogo['date'].split('/')[:2]  # o ano às vezes falta
            linha = {
                'temporada': temporada,
                'rodada': int(rodada),
                'data': pd.Timestamp(temporada, int(mes), int(dia)),
            }
            for lado, chave in (('mandante', 'home'), ('visitante', 'away')):
                linha[lado] = padronizar_time(jogo['clubs'][chave])
                linha[f'gols_{lado}'] = int(jogo['goals'][chave])
                for item in jogo['stats']:
                    linha[f"{lado}_{NOMES_JSON[item['stat']]}"] = item[chave]
            linhas.append(linha)

    df = pd.DataFrame(linhas)
    for coluna in colunas_estatisticas():
        df[coluna] = para_numero(df[coluna])
    return df


def data_de_brasilia(dia: pd.Series, hora: pd.Series) -> pd.Series:
    """O football-data publica no horário de Londres; um jogo à noite virava o dia seguinte."""
    londres = pd.to_datetime(dia + ' ' + hora, format='%d/%m/%Y %H:%M').dt.tz_localize(
        'Europe/London', ambiguous=True, nonexistent='shift_forward')
    return londres.dt.tz_convert('America/Sao_Paulo').dt.tz_localize(None).dt.normalize()


def ler_football_data(caminho: Path) -> pd.DataFrame:
    """Resultados de 2012 em diante."""
    bruto = pd.read_csv(caminho, encoding='utf-8-sig').dropna(subset=['HG', 'AG'])
    return pd.DataFrame({
        'temporada': bruto['Season'].astype(int),
        'data': data_de_brasilia(bruto['Date'], bruto['Time']),
        'mandante': bruto['Home'].map(padronizar_time),
        'visitante': bruto['Away'].map(padronizar_time),
        'gols_mandante': bruto['HG'].astype(int),
        'gols_visitante': bruto['AG'].astype(int),
    })


def conferir_placares(nossa: pd.DataFrame, outra: pd.DataFrame, fonte: str) -> None:
    """Para quando duas fontes dão placares diferentes para a mesma partida."""
    junto = nossa.merge(outra, on=CHAVE, suffixes=('', '_outra'), validate='1:1')
    diverge = junto[(junto['gols_mandante'] != junto['gols_mandante_outra'])
                    | (junto['gols_visitante'] != junto['gols_visitante_outra'])]
    if not diverge.empty:
        exemplo = diverge[[*CHAVE, 'gols_mandante', 'gols_visitante']].head(3)
        raise ValueError(f'{len(diverge)} placares divergem de {fonte}:\n{exemplo.to_string(index=False)}')


def montar_partidas(historico: pd.DataFrame, resultados: pd.DataFrame) -> pd.DataFrame:
    """Une o histórico (com estatísticas) aos resultados do football-data.

    Até 2011 vale o histórico; de 2012 em diante o placar é do football-data
    e o histórico só contribui com rodada e estatísticas.
    """
    conferir_placares(historico[[*CHAVE, 'gols_mandante', 'gols_visitante']],
                      resultados[[*CHAVE, 'gols_mandante', 'gols_visitante']], 'football-data')
    colunas_stats = colunas_estatisticas()
    antigas = historico[historico['temporada'] < PRIMEIRO_ANO_FOOTBALL_DATA]
    complemento = historico[historico['temporada'] >= PRIMEIRO_ANO_FOOTBALL_DATA]

    recentes = resultados.merge(
        complemento[[*CHAVE, 'rodada', *colunas_stats]],
        on=CHAVE, how='left', validate='1:1')

    sem_par = complemento.merge(resultados[CHAVE], on=CHAVE, how='left', indicator=True)
    sem_par = sem_par[sem_par['_merge'] == 'left_only']
    if not sem_par.empty:
        raise ValueError(f'Partidas sem correspondência:\n{sem_par[CHAVE].to_string(index=False)}')

    colunas = [*CHAVE, 'rodada', 'data', 'gols_mandante', 'gols_visitante', *colunas_stats]
    partidas = pd.concat([antigas[colunas], recentes[colunas]], ignore_index=True)
    partidas['rodada'] = partidas['rodada'].astype('Int64')  # nula em 2026
    partidas = marcar_ausentes(partidas)
    partidas['fonte_estatisticas'] = np.where(
        partidas['temporada'] >= PRIMEIRO_ANO_JSON, 'adaoduque-json', 'adaoduque')
    partidas.loc[partidas['mandante_chutes'].isna(), 'fonte_estatisticas'] = None
    return partidas.sort_values(['data', 'mandante'], ignore_index=True)


# O que a fonte extra tem para 2024 e 2026 (não há chutes no alvo nem passes).
ESTATISTICAS_SOFASCORE = ['chutes', 'posse_de_bola', 'faltas', 'cartao_amarelo',
                          'cartao_vermelho', 'impedimentos', 'escanteios']


def vermelhos_pelos_lances(estatisticas: pd.DataFrame, cartoes: pd.DataFrame,
                           jogos: pd.DataFrame) -> pd.DataFrame:
    """Completa o vermelho ausente contando a lista de cartões do jogo.

    A fonte costuma omitir o número quando é zero, mas nem sempre. Sem lista de
    cartões para a partida, o valor continua ausente.
    """
    lados = pd.concat([jogos[['partida_id', lado]].rename(columns={lado: 'nome'}).assign(lado=lado)
                       for lado in LADOS])
    lances = cartoes[cartoes['partida_id'].isin(jogos['partida_id'])].merge(
        lados, left_on=['partida_id', 'clube'], right_on=['partida_id', 'nome'], how='left')
    if lances['lado'].isna().any():
        raise ValueError(f'{lances["lado"].isna().sum()} cartões de clube que não jogou a partida.')
    expulsoes = lances[lances['cartao'] == 'Vermelho'].groupby(['partida_id', 'lado']).size()

    df = estatisticas.copy()
    contagem = pd.Series(
        expulsoes.reindex(pd.MultiIndex.from_frame(df[['partida_id', 'clube']]), fill_value=0).to_numpy(),
        index=df.index)
    preencher = df['cartao_vermelho'].isna() & df['chutes'].notna() & df['partida_id'].isin(lances['partida_id'])
    df.loc[preencher, 'cartao_vermelho'] = contagem[preencher]
    return df


def ler_sofascore(caminho: Path) -> pd.DataFrame:
    """Rodada e estatísticas de 2024 e 2026."""
    df = pd.read_csv(caminho)
    for lado in LADOS:
        df[lado] = df[lado].map(padronizar_time)
    return df


def completar_estatisticas(partidas: pd.DataFrame, extra: pd.DataFrame) -> pd.DataFrame:
    """Preenche rodada e estatísticas apenas onde `partidas` não tem o dado."""
    sem_par = extra.merge(partidas[CHAVE], on=CHAVE, how='left', indicator=True)
    if (sem_par['_merge'] == 'left_only').any():
        raise ValueError(f'{(sem_par["_merge"] == "left_only").sum()} partidas da fonte extra sem par.')
    if 'gols_mandante' in extra:
        gols = ['gols_mandante', 'gols_visitante']
        conferir_placares(partidas[[*CHAVE, *gols]], extra[[*CHAVE, *gols]], 'Sofascore')
        extra = extra.drop(columns=gols)
    novo = partidas[CHAVE].merge(extra, on=CHAVE, how='left', validate='1:1')
    novo.index = partidas.index

    df = partidas.copy()
    df['rodada'] = df['rodada'].fillna(novo['rodada'].astype('Int64'))
    # Só aceita partidas sem dado nosso e com chutes e posse na outra fonte.
    colunas = [c for c in colunas_estatisticas(ESTATISTICAS_SOFASCORE) if c in novo]
    basicas = [c for c in colunas_estatisticas(['chutes', 'posse_de_bola']) if c in novo]
    sem_dado = df['mandante_chutes'].isna()
    completo = novo[basicas].notna().all(axis=1) & (novo['mandante_chutes'] > 0)
    df.loc[sem_dado & completo, colunas] = novo.loc[sem_dado & completo, colunas]
    df.loc[sem_dado & completo, 'fonte_estatisticas'] = 'sofascore'
    return df
