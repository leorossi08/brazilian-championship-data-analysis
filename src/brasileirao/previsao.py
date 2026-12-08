"""Probabilidade de título: gols de Poisson + simulação do restante do campeonato.

Entradas, para a rodada N de uma temporada:
  - resultados da própria temporada até o corte da rodada;
  - temporadas anteriores (força inicial e média de gols em casa e fora);
  - o calendário que falta, que num turno e returno são os confrontos ainda não jogados.
Nenhum resultado posterior ao corte é lido.
"""
import numpy as np
import pandas as pd

from .analise import por_time
from .rodadas import ate_a_rodada

PESO_PRIOR = 30      # "jogos" que vale a força herdada do passado (ver scripts/avaliar_modelo.py)
HERANCA = 0.7        # quanto da diferença para a média o time leva de um ano para o outro
SIMULACOES = 10_000
TEMPORADAS_DE_MEDIA = 3


def _forcas(linhas: pd.DataFrame, media: float) -> pd.DataFrame:
    """Ataque e defesa relativos à média da liga (1 = mediano)."""
    g = linhas.groupby('time')[['gols_pro', 'gols_contra']].mean()
    return pd.DataFrame({'ataque': g['gols_pro'] / media, 'defesa': g['gols_contra'] / media})


def forcas_iniciais(partidas: pd.DataFrame, temporada: int) -> pd.DataFrame:
    """Força de cada clube antes da estreia, só com temporadas anteriores."""
    clubes = sorted(partidas.loc[partidas['temporada'] == temporada, 'mandante'].unique())
    passado = partidas[partidas['temporada'] < temporada]
    anterior = por_time(passado[passado['temporada'] == temporada - 1])
    media = anterior['gols_pro'].mean()
    forcas = (_forcas(anterior, media) - 1) * HERANCA + 1

    # Quem subiu recebe a força típica dos que subiram em anos anteriores.
    novatos = []
    for ano in sorted(passado['temporada'].unique())[1:]:
        atual = por_time(passado[passado['temporada'] == ano])
        antes = set(passado.loc[passado['temporada'] == ano - 1, 'mandante'])
        novatos.append(_forcas(atual, atual['gols_pro'].mean()).drop(index=antes, errors='ignore'))
    tipico = (pd.concat(novatos).mean() if novatos
              else pd.Series({'ataque': 0.9, 'defesa': 1.1}))

    forcas = forcas.reindex(clubes)
    return forcas.fillna(tipico)


def probabilidades(partidas: pd.DataFrame, temporada: int, rodada: int, *,
                   peso_prior: float = PESO_PRIOR, simulacoes: int = SIMULACOES,
                   semente: int = 7) -> pd.Series:
    """Fração das simulações em que cada time termina em primeiro."""
    if temporada <= partidas['temporada'].min():
        raise ValueError('Sem temporada anterior para estimar a força inicial dos times.')

    iniciais = forcas_iniciais(partidas, temporada)
    clubes = iniciais.index.to_list()
    indice = {c: i for i, c in enumerate(clubes)}

    recentes = partidas[partidas['temporada'].between(temporada - TEMPORADAS_DE_MEDIA, temporada - 1)]
    gols_casa, gols_fora = recentes['gols_mandante'].mean(), recentes['gols_visitante'].mean()
    media = (gols_casa + gols_fora) / 2

    jogados = ate_a_rodada(partidas, partidas, temporada, rodada)
    linhas = por_time(jogados)
    soma = linhas.groupby('time')[['gols_pro', 'gols_contra']].sum().reindex(clubes, fill_value=0)
    n = linhas['time'].value_counts().reindex(clubes, fill_value=0)
    ataque = (soma['gols_pro'] / media + peso_prior * iniciais['ataque']) / (n + peso_prior)
    defesa = (soma['gols_contra'] / media + peso_prior * iniciais['defesa']) / (n + peso_prior)

    # Situação atual
    pontos = np.zeros(len(clubes))
    vitorias, saldo, pro = pontos.copy(), pontos.copy(), pontos.copy()
    for t, g in linhas.groupby('time'):
        i = indice[t]
        pontos[i] = 3 * (g['resultado'] == 'Vitória').sum() + (g['resultado'] == 'Empate').sum()
        vitorias[i] = (g['resultado'] == 'Vitória').sum()
        saldo[i] = (g['gols_pro'] - g['gols_contra']).sum()
        pro[i] = g['gols_pro'].sum()

    feitos = set(zip(jogados['mandante'], jogados['visitante'], strict=True))
    faltam = [(indice[a], indice[b]) for a in clubes for b in clubes if a != b and (a, b) not in feitos]

    rng = np.random.default_rng(semente)
    p, v, s, f = (np.tile(x, (simulacoes, 1)) for x in (pontos, vitorias, saldo, pro))
    for casa, fora in faltam:
        gc = rng.poisson(gols_casa * ataque.iloc[casa] * defesa.iloc[fora], simulacoes)
        gf = rng.poisson(gols_fora * ataque.iloc[fora] * defesa.iloc[casa], simulacoes)
        for eu, meus, deles in ((casa, gc, gf), (fora, gf, gc)):
            p[:, eu] += 3 * (meus > deles) + (meus == deles)
            v[:, eu] += meus > deles
            s[:, eu] += meus - deles
            f[:, eu] += meus

    # Mesmo desempate da classificação: pontos, vitórias, saldo, gols pró; sorteio no fim.
    nota = p * 1e10 + v * 1e7 + (s + 500) * 1e4 + f * 10 + rng.random(p.shape)
    campeoes = np.bincount(nota.argmax(axis=1), minlength=len(clubes))
    return pd.Series(campeoes / simulacoes, index=clubes).sort_values(ascending=False)
