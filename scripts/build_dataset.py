"""Baixa as fontes (se faltarem) e gera data/processed/partidas.parquet.

Uso: python scripts/build_dataset.py [--atualizar]
--atualizar baixa de novo o CSV do football-data, que muda a cada rodada.
"""
import json
import sys
import urllib.request
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))

from brasileirao import caminhos, carga, dados, qualidade  # noqa: E402

# Commit fixo: a mesma execução dá sempre o mesmo resultado.
ADAODUQUE = ('https://raw.githubusercontent.com/adaoduque/Brasileirao_Dataset/'
             '15f027c3be337bb130d6ae94436b5cdca737377c/')
# Posse e chutes que faltam em 2024 e 2026 (Sofascore, via leeofernandes1980).
SOFASCORE = ('https://raw.githubusercontent.com/leeofernandes1980/brasileirao-dataset/'
             '422b32966ea3158ebf716a24ce627ea018a18266/dashboard/public/data/json/')
FONTES = {
    'campeonato-brasileiro-full.csv': ADAODUQUE + 'campeonato-brasileiro-full.csv',
    'campeonato-brasileiro-estatisticas-full.csv': ADAODUQUE + 'campeonato-brasileiro-estatisticas-full.csv',
    'brasileirao-2025.json': ADAODUQUE + 'data/brasileirao-2025.json',
    'football-data-BRA.csv': 'https://www.football-data.co.uk/new/BRA.csv',
}


def baixar(atualizar: bool) -> None:
    caminhos.DADOS_BRUTOS.mkdir(parents=True, exist_ok=True)
    for nome, url in FONTES.items():
        destino = caminhos.DADOS_BRUTOS / nome
        if destino.exists() and not (atualizar and nome.startswith('football-data')):
            continue
        print(f'baixando {nome}')
        with urllib.request.urlopen(url, timeout=60) as resposta:
            destino.write_bytes(resposta.read())


def baixar_sofascore() -> None:
    """Os JSONs originais têm 16 MB; guarda só as colunas e temporadas usadas."""
    destino = caminhos.DADOS_BRUTOS / 'sofascore-2024-2026.csv'
    if destino.exists():
        return
    print(f'baixando {destino.name}')
    tabelas = {}
    for nome in ('partidas_resumo', 'estatisticas', 'cartoes'):
        with urllib.request.urlopen(f'{SOFASCORE}{nome}.json', timeout=120) as resposta:
            tabelas[nome] = pd.DataFrame(json.load(resposta))
    jogos = tabelas['partidas_resumo']
    jogos = jogos[jogos['temporada'].isin([2024, 2026])]
    jogos = jogos[['partida_id', 'temporada', 'rodada', 'mandante', 'visitante',
                   'gols_mandante', 'gols_visitante']]
    estatisticas = dados.vermelhos_pelos_lances(tabelas['estatisticas'], tabelas['cartoes'], jogos)
    colunas = dados.ESTATISTICAS_SOFASCORE
    for lado in dados.LADOS:
        do_lado = estatisticas.query('clube == @lado')[['partida_id', *colunas]]
        do_lado = do_lado.rename(columns={c: f'{lado}_{c}' for c in colunas})
        jogos = jogos.merge(do_lado, on='partida_id', how='left', validate='1:1')
    jogos.drop(columns='partida_id').to_csv(destino, index=False)


def main() -> None:
    baixar('--atualizar' in sys.argv)
    baixar_sofascore()
    historico = pd.concat([
        dados.ler_adaoduque(caminhos.DADOS_BRUTOS),
        dados.ler_json_temporada(caminhos.DADOS_BRUTOS / 'brasileirao-2025.json', 2025),
    ], ignore_index=True)
    partidas = dados.montar_partidas(
        historico, dados.ler_football_data(caminhos.DADOS_BRUTOS / 'football-data-BRA.csv'))

    partidas = dados.completar_estatisticas(
        partidas, dados.ler_sofascore(caminhos.DADOS_BRUTOS / 'sofascore-2024-2026.csv'))
    carga.validar_partidas(partidas)  # não grava uma tabela inválida
    caminhos.PARTIDAS.parent.mkdir(parents=True, exist_ok=True)
    partidas.to_parquet(caminhos.PARTIDAS, index=False)
    (caminhos.RAIZ / 'docs' / 'qualidade.md').write_text(
        qualidade.relatorio_markdown(partidas), encoding='utf-8')
    print(f'{len(partidas)} partidas em {caminhos.PARTIDAS.relative_to(caminhos.RAIZ)}')


if __name__ == '__main__':
    main()
