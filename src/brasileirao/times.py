"""Nomes canônicos dos times: cada fonte escreve de um jeito."""

TIMES = frozenset({
    'America-MG', 'America-RN', 'Athletico-PR', 'Atletico-GO', 'Atletico-MG',
    'Avai', 'Bahia', 'Barueri', 'Botafogo-RJ', 'Bragantino', 'Brasiliense',
    'CSA', 'Ceara', 'Chapecoense', 'Corinthians', 'Coritiba', 'Criciuma',
    'Cruzeiro', 'Cuiaba', 'Figueirense', 'Flamengo', 'Fluminense', 'Fortaleza',
    'Goias', 'Gremio', 'Gremio Prudente', 'Guarani', 'Internacional',
    'Ipatinga', 'Joinville', 'Juventude', 'Mirassol', 'Nautico', 'Palmeiras',
    'Parana', 'Paysandu', 'Ponte Preta', 'Portuguesa', 'Remo', 'Santa Cruz',
    'Santo Andre', 'Santos', 'Sao Caetano', 'Sao Paulo', 'Sport', 'Vasco',
    'Vitoria',
})

APELIDOS = {
    # football-data.co.uk
    'America MG': 'America-MG',
    'Atletico GO': 'Atletico-GO',
    'Botafogo RJ': 'Botafogo-RJ',
    'Chapecoense-SC': 'Chapecoense',
    'Flamengo RJ': 'Flamengo',
    'Sport Recife': 'Sport',
    # JSON de 2025
    'Atlético-MG': 'Atletico-MG',
    'Botafogo': 'Botafogo-RJ',
    'Ceará SC': 'Ceara',
    'EC Vitória': 'Vitoria',
    'Grêmio': 'Gremio',
    'São Paulo': 'Sao Paulo',
    'Vasco da Gama': 'Vasco',
}


def padronizar_time(nome: str) -> str:
    """Devolve o nome canônico; falha em nomes desconhecidos."""
    nome = nome.strip()
    canonico = APELIDOS.get(nome, nome)
    if canonico not in TIMES:
        raise ValueError(f'Time desconhecido: {nome!r}. Adicione-o em times.py.')
    return canonico
