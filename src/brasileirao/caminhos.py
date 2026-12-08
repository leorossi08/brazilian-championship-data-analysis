"""Único lugar que sabe onde os dados ficam."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DADOS_BRUTOS = RAIZ / 'data' / 'raw'
PARTIDAS = RAIZ / 'data' / 'processed' / 'partidas.parquet'
