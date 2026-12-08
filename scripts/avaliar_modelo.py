"""Valida a previsão de título em temporadas que não escolheram os parâmetros.

Uso: python scripts/avaliar_modelo.py
Parâmetro escolhido em 2007–2018; desempenho medido em 2019 em diante.
Grava docs/modelo.md e data/processed/avaliacao_modelo.csv.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))

from brasileirao import caminhos, carga  # noqa: E402
from brasileirao.analise import classificacao, por_time  # noqa: E402
from brasileirao.previsao import PESO_PRIOR, probabilidades  # noqa: E402
from brasileirao.rodadas import classificacao_na_rodada  # noqa: E402

TREINO, RODADAS, PESOS = range(2007, 2019), (5, 10, 19, 28, 34), (8, 20, 30, 45, 70)
EMPATE_TECNICO = 0.02  # diferença de log-loss no treino que não justifica trocar o peso
PISO = 1e-3  # evita log(0) quando o campeão não venceu nenhuma simulação


def baseline_por_posicao(partidas, times, rodada) -> np.ndarray:
    """Linha de base: com que frequência o N-ésimo colocado nesta rodada foi campeão (no treino)."""
    contagem = np.full(24, 0.1)  # suavização
    for ano in TREINO:
        campeao = classificacao(times, ano).loc[1, 'time']
        tabela = classificacao_na_rodada(partidas, times, ano, rodada)
        contagem[tabela.index[tabela['time'] == campeao][0] - 1] += 1
    return contagem


def notas(prob: pd.Series, campeao: str) -> tuple[float, float]:
    """Brier (0 = perfeito) e log-loss; menores são melhores."""
    real = (prob.index == campeao).astype(float)
    return float(((prob - real) ** 2).sum()), float(-np.log(max(prob[campeao], PISO)))


def avaliar(partidas, times, anos, peso, bases) -> pd.DataFrame:
    linhas = []
    for ano in anos:
        campeao = classificacao(times, ano).loc[1, 'time']
        for rodada in RODADAS:
            modelo = probabilidades(partidas, ano, rodada, peso_prior=peso, simulacoes=4000)
            tabela = classificacao_na_rodada(partidas, times, ano, rodada)
            freq = bases[rodada][:len(tabela)]
            base = pd.Series(freq / freq.sum(), index=tabela['time'].to_list())
            uniforme = pd.Series(1 / len(tabela), index=base.index)
            for nome, prob in (('modelo', modelo), ('posição', base), ('uniforme', uniforme)):
                brier, perda = notas(prob, campeao)
                linhas.append({'temporada': ano, 'rodada': rodada, 'metodo': nome,
                               'brier': brier, 'log_loss': perda, 'p_campeao': prob[campeao]})
    return pd.DataFrame(linhas)


def main() -> None:
    partidas = carga.carregar_partidas()
    times = por_time(partidas)
    teste = range(2019, int(partidas['temporada'].max()) + 1)
    bases = {r: baseline_por_posicao(partidas, times, r) for r in RODADAS}

    treino = {}
    for peso in PESOS:
        r = avaliar(partidas, times, TREINO, peso, bases)
        treino[peso] = r[r['metodo'] == 'modelo']['log_loss'].mean()
    melhor = min(treino, key=treino.get)
    print('log-loss no treino por peso:', {k: round(v, 3) for k, v in treino.items()})
    if treino[PESO_PRIOR] - treino[melhor] > EMPATE_TECNICO:
        print(f'ATENÇÃO: o melhor peso no treino é {melhor}, mas previsao.PESO_PRIOR é {PESO_PRIOR}.')

    resultado = avaliar(partidas, times, teste, PESO_PRIOR, bases)
    resultado.to_csv(caminhos.PARTIDAS.with_name('avaliacao_modelo.csv'), index=False)
    por_rodada = resultado.groupby(['rodada', 'metodo'])[['brier', 'log_loss', 'p_campeao']].mean()
    geral = resultado.groupby('metodo')[['brier', 'log_loss', 'p_campeao']].mean()

    texto = [
        '# Validação da previsão de campeão', '',
        'Gerado por `python scripts/avaliar_modelo.py`.', '',
        f'Peso da força inicial escolhido em {TREINO.start}–{TREINO.stop - 1}; '
        f'desempenho medido em {teste.start}–{teste.stop - 1} ({len(teste)} campeões).', '',
        'Brier e log-loss: menor é melhor. `p_campeao` é a probabilidade média dada a quem acabou campeão.', '',
        '| rodada | método | Brier | log-loss | p_campeao |', '| --- | --- | --- | --- | --- |',
    ]
    for (rodada, metodo), l in por_rodada.iterrows():
        texto.append(f'| {rodada} | {metodo} | {l.brier:.3f} | {l.log_loss:.3f} | {l.p_campeao:.0%} |')
    for metodo, l in geral.iterrows():
        texto.append(f'| todas | {metodo} | {l.brier:.3f} | {l.log_loss:.3f} | {l.p_campeao:.0%} |')
    texto += [
        '', '## Limitações', '',
        f'- São só {len(teste)} temporadas de teste: diferenças pequenas entre métodos não são conclusivas.',
        '- Usa apenas gols; não considera elenco, lesões, técnico, calendário paralelo nem punições.',
        '- Forças fixas durante a simulação: a incerteza real é maior que a mostrada.',
        '- Desempenho passado não garante desempenho em temporadas futuras.',
    ]
    (caminhos.RAIZ / 'docs' / 'modelo.md').write_text('\n'.join(texto) + '\n', encoding='utf-8')
    print(geral.round(3).to_string())
    print(por_rodada.round(3).to_string())


if __name__ == '__main__':
    main()
