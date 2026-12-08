"""Baixa as fontes (se faltarem) e gera data/processed/partidas.parquet.

Uso: python scripts/build_dataset.py [--atualizar]
--atualizar baixa de novo o CSV do football-data, que muda a cada rodada.
"""
import sys
import urllib.request
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'src'))

from brasileirao import dados  # noqa: E402

BRUTOS = RAIZ / 'data' / 'raw'
SAIDA = RAIZ / 'data' / 'processed' / 'partidas.parquet'

# Commit fixo: a mesma execução dá sempre o mesmo resultado.
ADAODUQUE = ('https://raw.githubusercontent.com/adaoduque/Brasileirao_Dataset/'
             '15f027c3be337bb130d6ae94436b5cdca737377c/')
FONTES = {
    'campeonato-brasileiro-full.csv': ADAODUQUE + 'campeonato-brasileiro-full.csv',
    'campeonato-brasileiro-estatisticas-full.csv': ADAODUQUE + 'campeonato-brasileiro-estatisticas-full.csv',
    'brasileirao-2025.json': ADAODUQUE + 'data/brasileirao-2025.json',
    'football-data-BRA.csv': 'https://www.football-data.co.uk/new/BRA.csv',
}


def baixar(atualizar: bool) -> None:
    BRUTOS.mkdir(parents=True, exist_ok=True)
    for nome, url in FONTES.items():
        destino = BRUTOS / nome
        if destino.exists() and not (atualizar and nome.startswith('football-data')):
            continue
        print(f'baixando {nome}')
        with urllib.request.urlopen(url, timeout=60) as resposta:
            destino.write_bytes(resposta.read())


def main() -> None:
    baixar('--atualizar' in sys.argv)
    historico = pd.concat([
        dados.ler_adaoduque(BRUTOS),
        dados.ler_json_temporada(BRUTOS / 'brasileirao-2025.json', 2025),
    ], ignore_index=True)
    partidas = dados.montar_partidas(
        historico, dados.ler_football_data(BRUTOS / 'football-data-BRA.csv'))

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    partidas.to_parquet(SAIDA, index=False)
    print(f'{len(partidas)} partidas em {SAIDA.relative_to(RAIZ)}')


if __name__ == '__main__':
    main()
