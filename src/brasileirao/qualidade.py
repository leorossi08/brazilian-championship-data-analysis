"""Relatório de cobertura e avisos. Não altera nem descarta nada."""
import pandas as pd

from .analise import por_time
from .dados import ESTATISTICAS


def cobertura_por_temporada(partidas: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por temporada: total de partidas e quantas têm cada estatística."""
    por_ano = partidas.groupby('temporada')
    tabela = pd.DataFrame({'partidas': por_ano.size()})
    for coluna in ESTATISTICAS:
        tabela[coluna] = por_ano[f'mandante_{coluna}'].count()
    return tabela


def avisos(partidas: pd.DataFrame) -> list[str]:
    """Coisas suspeitas que podem ser legítimas: ficam registradas, sem correção."""
    encontrados = []

    mais_gols = sum(int((partidas[f'gols_{lado}'] > partidas[f'{lado}_chutes_no_alvo']).sum())
                    for lado in ('mandante', 'visitante'))
    if mais_gols:
        encontrados.append(f'{mais_gols} casos de um time com mais gols que chutes no alvo '
                           '(gol contra explica).')

    sem_amarelo = int(((partidas['mandante_cartao_amarelo'] == 0)
                       & (partidas['visitante_cartao_amarelo'] == 0)).sum())
    if sem_amarelo:
        encontrados.append(f'{sem_amarelo} partidas sem nenhum cartão amarelo: raro, mas possível; '
                           'pode ser falha de coleta.')

    for temporada, ano in partidas.groupby('temporada'):
        clubes = ano['mandante'].nunique()
        if len(ano) != clubes * (clubes - 1):
            encontrados.append(f'{temporada}: {len(ano)} partidas, e um turno e returno com '
                               f'{clubes} clubes teria {clubes * (clubes - 1)}.')

    times = por_time(partidas).dropna(subset=['rodada'])
    repetidas = times[times.duplicated(['temporada', 'time', 'rodada'])]
    if len(repetidas):
        anos = ', '.join(str(a) for a in sorted(repetidas['temporada'].unique()))
        encontrados.append(f'{len(repetidas)} casos de um time com dois jogos na mesma rodada ({anos}).')

    return encontrados


def relatorio_markdown(partidas: pd.DataFrame) -> str:
    tabela = cobertura_por_temporada(partidas)
    cabecalho = ['temporada', 'partidas', *ESTATISTICAS]
    linhas = [
        '# Qualidade e cobertura dos dados',
        '',
        'Gerado por `python scripts/build_dataset.py`; não edite à mão.',
        '',
        'Cada célula é `partidas com o dado (percentual)`. `0` significa **não coletado**, '
        'não que o valor seja zero.',
        '',
        '| ' + ' | '.join(cabecalho) + ' |',
        '|' + ' --- |' * len(cabecalho),
    ]
    for temporada, linha in tabela.iterrows():
        celulas = [f'{linha[c]} ({linha[c] / linha["partidas"]:.0%})' if linha[c] else '0'
                   for c in ESTATISTICAS]
        linhas.append(f'| {temporada} | {linha["partidas"]} | ' + ' | '.join(celulas) + ' |')

    linhas += ['', '## Fonte das estatísticas', '', '| temporada | fonte | partidas | rodadas |',
               '| --- | --- | --- | --- |']
    com_fonte = partidas.dropna(subset=['fonte_estatisticas'])
    for (temporada, fonte), g in com_fonte.groupby(['temporada', 'fonte_estatisticas']):
        linhas.append(f'| {temporada} | {fonte} | {len(g)} | {g["rodada"].min()}–{g["rodada"].max()} |')

    linhas += ['', '## Avisos (nada foi corrigido nem descartado)', '']
    linhas += [f'- {aviso}' for aviso in avisos(partidas)]
    return '\n'.join(linhas) + '\n'
