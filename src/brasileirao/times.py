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


# Os nomes canônicos não têm acento (são chaves); na tela aparecem assim:
_EXIBICAO = {
    'America-MG': 'América-MG', 'America-RN': 'América-RN', 'Athletico-PR': 'Athletico-PR',
    'Atletico-GO': 'Atlético-GO', 'Atletico-MG': 'Atlético-MG', 'Avai': 'Avaí',
    'Botafogo-RJ': 'Botafogo', 'Ceara': 'Ceará', 'Criciuma': 'Criciúma', 'Cuiaba': 'Cuiabá',
    'Goias': 'Goiás', 'Gremio': 'Grêmio', 'Gremio Prudente': 'Grêmio Prudente',
    'Nautico': 'Náutico', 'Parana': 'Paraná', 'Santo Andre': 'Santo André',
    'Sao Caetano': 'São Caetano', 'Sao Paulo': 'São Paulo', 'Vitoria': 'Vitória',
}
_FEMININOS = {'Chapecoense', 'Ponte Preta', 'Portuguesa'}


def nome_exibicao(time: str) -> str:
    return _EXIBICAO.get(time, time)


def com_artigo(time: str, artigo: str = 'o') -> str:
    """'o Flamengo', 'a Chapecoense'; aceita contrações: do/da, no/na."""
    if time in _FEMININOS:
        artigo = artigo[:-1] + 'a'
    return f'{artigo} {nome_exibicao(time)}'
