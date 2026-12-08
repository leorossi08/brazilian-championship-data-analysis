"""Regras de análise usadas pelo dashboard e pelo notebook. Sem leitura de arquivo nem tela."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .dados import ESTATISTICAS

RESULTADOS = ['Vitória', 'Empate', 'Derrota']


def por_time(partidas: pd.DataFrame) -> pd.DataFrame:
    """Cada partida vira duas linhas, uma do ponto de vista de cada time.

    Colunas `_pro` são do time da linha; `_contra`, do adversário.
    """
    lados = []
    for eu, outro, mando in (('mandante', 'visitante', 'Casa'), ('visitante', 'mandante', 'Fora')):
        nomes = {eu: 'time', outro: 'adversario', f'gols_{eu}': 'gols_pro', f'gols_{outro}': 'gols_contra'}
        for coluna in ESTATISTICAS:
            nomes[f'{eu}_{coluna}'] = f'{coluna}_pro'
            nomes[f'{outro}_{coluna}'] = f'{coluna}_contra'
        lados.append(partidas.rename(columns=nomes).assign(mando=mando))

    times = pd.concat(lados, ignore_index=True)
    times['resultado'] = np.select(
        [times['gols_pro'] > times['gols_contra'], times['gols_pro'] == times['gols_contra']],
        ['Vitória', 'Empate'], default='Derrota')
    return times


def intervalo_wilson(acertos: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de 95% para uma porcentagem, em pontos percentuais.

    Supõe partidas independentes. Não são (mesmos times, mesma temporada),
    então a incerteza real tende a ser maior.
    """
    if not total:
        return (0.0, 100.0)
    p = acertos / total
    denominador = 1 + z ** 2 / total
    centro = (p + z ** 2 / (2 * total)) / denominador
    meia = z * ((p * (1 - p) + z ** 2 / (4 * total)) / total) ** 0.5 / denominador
    return (100 * max(centro - meia, 0), 100 * min(centro + meia, 1))


def resumo_resultados(linhas: pd.DataFrame) -> pd.DataFrame:
    """Jogos e percentual de cada resultado, sempre nas três categorias."""
    jogos = linhas['resultado'].value_counts().reindex(RESULTADOS, fill_value=0)
    total = int(jogos.sum())
    baixo, alto = zip(*(intervalo_wilson(int(k), total) for k in jogos), strict=True)
    return pd.DataFrame({
        'resultado': RESULTADOS,
        'jogos': jogos.to_numpy(),
        'percentual': (jogos / total * 100).to_numpy() if total else 0.0,
        'ic_baixo': baixo,
        'ic_alto': alto,
    })


def teve_mais(times: pd.DataFrame, estatistica: str) -> pd.DataFrame:
    """Jogos em que o time superou o adversário. Dado nulo nunca entra."""
    return times[times[f'{estatistica}_pro'] > times[f'{estatistica}_contra']]


def contra_ataque(times: pd.DataFrame) -> pd.DataFrame:
    """Menos posse e mais chutes que o adversário."""
    menos_posse = times['posse_de_bola_pro'] < times['posse_de_bola_contra']
    return times[menos_posse & (times['chutes_pro'] > times['chutes_contra'])]


def classificacao(times: pd.DataFrame, temporada: int) -> pd.DataFrame:
    """Tabela calculada pelos placares (não aplica punições do STJD).

    Desempate: pontos, vitórias, saldo e gols pró.
    """
    ano = times[times['temporada'] == temporada]
    ano = ano.assign(
        v=ano['resultado'] == 'Vitória',
        e=ano['resultado'] == 'Empate',
        d=ano['resultado'] == 'Derrota')
    tabela = ano.groupby('time', as_index=False).agg(
        J=('resultado', 'size'), V=('v', 'sum'), E=('e', 'sum'), D=('d', 'sum'),
        GP=('gols_pro', 'sum'), GC=('gols_contra', 'sum'))
    tabela['SG'] = tabela['GP'] - tabela['GC']
    tabela['Pts'] = 3 * tabela['V'] + tabela['E']
    tabela = tabela.sort_values(['Pts', 'V', 'SG', 'GP'], ascending=False, ignore_index=True)
    tabela.index += 1
    return tabela[['time', 'Pts', 'J', 'V', 'E', 'D', 'GP', 'GC', 'SG']]


def mando_por_temporada(times: pd.DataFrame) -> pd.DataFrame:
    """Percentual de resultados em casa por temporada.

    Anos sem jogos no meio do período ficam nulos (time fora da Série A).
    """
    casa = times[times['mando'] == 'Casa']
    tabela = pd.crosstab(casa['temporada'], casa['resultado'], normalize='index') * 100
    tabela = tabela.reindex(columns=RESULTADOS, fill_value=0.0)
    anos = pd.RangeIndex(tabela.index.min(), tabela.index.max() + 1, name='temporada')
    return tabela.reindex(anos)


def criterios(times: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Os critérios comparados na análise: nome -> jogos que o atendem."""
    return {
        'Mais posse': teve_mais(times, 'posse_de_bola'),
        'Mais chutes': teve_mais(times, 'chutes'),
        'Mais chutes no alvo': teve_mais(times, 'chutes_no_alvo'),
        'Menos posse e mais chutes': contra_ataque(times),
    }


def resumo_do_time(times: pd.DataFrame) -> dict[str, int]:
    """Campanha das linhas de um time já filtrado."""
    contagem = times['resultado'].value_counts()
    return {
        'Jogos': len(times),
        'Vitórias': int(contagem.get('Vitória', 0)),
        'Empates': int(contagem.get('Empate', 0)),
        'Derrotas': int(contagem.get('Derrota', 0)),
        'Gols pró': int(times['gols_pro'].sum()),
        'Gols contra': int(times['gols_contra'].sum()),
    }


def total_de_gols(partidas: pd.DataFrame) -> int:
    return int(partidas['gols_mandante'].sum() + partidas['gols_visitante'].sum())


def mais_vitorias(times: pd.DataFrame, quantos: int = 5) -> pd.Series:
    return times.loc[times['resultado'] == 'Vitória', 'time'].value_counts().head(quantos)


@dataclass(frozen=True)
class Recorte:
    """O que os filtros selecionaram. Todas as seções da tela leem daqui."""

    temporada: int | None
    time: str | None
    partidas: pd.DataFrame  # uma linha por jogo
    linhas: pd.DataFrame    # uma linha por time por jogo (só o time, se houver)
    periodo: str

    @classmethod
    def criar(cls, partidas: pd.DataFrame, times: pd.DataFrame,
              temporada: int | None = None, time: str | None = None) -> 'Recorte':
        periodo = str(temporada or f"{times['temporada'].min()}–{times['temporada'].max()}")
        if temporada:
            partidas = partidas[partidas['temporada'] == temporada]
            times = times[times['temporada'] == temporada]
        if time:
            partidas = partidas[(partidas['mandante'] == time) | (partidas['visitante'] == time)]
            times = times[times['time'] == time]
        return cls(temporada, time, partidas, times, periodo)


def times_disponiveis(times: pd.DataFrame, temporada: int | None = None) -> list[str]:
    if temporada:
        times = times[times['temporada'] == temporada]
    return sorted(times['time'].unique())


def corrida(times: pd.DataFrame, temporada: int) -> pd.DataFrame:
    """Pontos acumulados: linha = enésimo jogo de cada time, coluna = time.

    Conta jogos disputados, não rodadas, porque partidas adiadas saem de ordem.
    """
    ano = times[times['temporada'] == temporada].sort_values('data', kind='stable')
    pontos = ano['resultado'].map({'Vitória': 3, 'Empate': 1, 'Derrota': 0})
    ano = ano.assign(
        jogo=ano.groupby('time').cumcount() + 1,
        pontos=pontos.groupby(ano['time']).cumsum())
    return ano.pivot(index='jogo', columns='time', values='pontos')


def lider_desde(pontos: pd.DataFrame, time: str) -> int | None:
    """A partir de qual jogo o time ficou sozinho ou empatado na ponta até o fim."""
    na_ponta = pontos[time] >= pontos.max(axis=1)
    if not na_ponta.iloc[-1]:
        return None
    fora = na_ponta[~na_ponta]
    return int(na_ponta.index[0] if fora.empty else fora.index[-1] + 1)


def trajetoria(times: pd.DataFrame, time: str) -> pd.DataFrame:
    """Posição final por temporada; anos fora da Série A ficam nulos."""
    linhas = {}
    for temporada in sorted(times.loc[times['time'] == time, 'temporada'].unique()):
        tabela = classificacao(times, temporada)
        posicao = tabela.index[tabela['time'] == time][0]
        linhas[int(temporada)] = {
            'posicao': posicao, 'times': len(tabela), 'pontos': tabela.loc[posicao, 'Pts']}
    tabela = pd.DataFrame.from_dict(linhas, orient='index')
    anos = pd.RangeIndex(times['temporada'].min(), times['temporada'].max() + 1, name='temporada')
    return tabela.reindex(anos)


def rebaixados(temporada: int) -> int:
    """Quantos caíam naquele ano: dois em 2003, quatro desde então."""
    return 2 if temporada == 2003 else 4


def cobertura(partidas: pd.DataFrame, coluna: str = 'mandante_posse_de_bola') -> pd.DataFrame:
    """Por temporada, quantas partidas existem e quantas têm o dado."""
    return partidas.groupby('temporada')[coluna].agg(partidas='size', com_dado='count')


MINIMO_POR_TEMPORADA = 100  # abaixo disso o percentual do ano não é mostrado
COLUNAS_DOS_CRITERIOS = ['posse_de_bola_pro', 'chutes_pro', 'chutes_no_alvo_pro']


def amostra_comum(times: pd.DataFrame) -> pd.DataFrame:
    """Só partidas que têm posse, chutes e chutes no alvo: os critérios ficam comparáveis."""
    return times.dropna(subset=COLUNAS_DOS_CRITERIOS)


def por_temporada(linhas: pd.DataFrame, minimo: int = MINIMO_POR_TEMPORADA) -> pd.DataFrame:
    """Vitórias e derrotas por ano, com denominador e intervalo; anos com poucos jogos ficam fora."""
    saida = []
    for temporada, ano in linhas.groupby('temporada'):
        if len(ano) < minimo:
            continue
        resumo = resumo_resultados(ano).set_index('resultado')
        saida.append({'temporada': int(temporada), 'jogos': len(ano), **{
            f'{nome}{sufixo}': resumo.loc[resultado, coluna]
            for resultado, nome in (('Vitória', 'vitorias'), ('Derrota', 'derrotas'))
            for coluna, sufixo in (('percentual', ''), ('ic_baixo', '_min'), ('ic_alto', '_max'))}})
    return pd.DataFrame(saida)
