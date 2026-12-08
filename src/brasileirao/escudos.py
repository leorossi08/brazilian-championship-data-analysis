"""Endereços dos escudos. Times sem escudo usam o logo do campeonato."""

PADRAO = 'https://logospng.org/download/brasileirao-serie-a/logo-brasileirao-512.png'

# time -> pasta no logodetimes.com
_PASTAS = {
    'America-MG': 'america-mineiro', 'Athletico-PR': 'atletico-paranaense',
    'Atletico-GO': 'atletico-goianiense', 'Atletico-MG': 'atletico-mineiro',
    'Avai': 'avai', 'Bahia': 'bahia', 'Botafogo-RJ': 'botafogo',
    'Bragantino': 'red-bull-bragantino', 'CSA': 'csa', 'Ceara': 'ceara',
    'Chapecoense': 'chapecoense', 'Corinthians': 'corinthians',
    'Coritiba': 'coritiba', 'Cruzeiro': 'cruzeiro', 'Cuiaba': 'cuiaba',
    'Flamengo': 'flamengo', 'Fluminense': 'fluminense', 'Fortaleza': 'fortaleza',
    'Goias': 'goias', 'Gremio': 'gremio', 'Internacional': 'internacional',
    'Juventude': 'juventude', 'Mirassol': 'mirassol', 'Palmeiras': 'palmeiras',
    'Parana': 'parana', 'Remo': 'remo', 'Santos': 'santos',
    'Sao Paulo': 'sao-paulo', 'Sport': 'sport-recife', 'Vasco': 'vasco-da-gama',
    'Vitoria': 'vitoria',
}
# arquivos que fogem do padrão logo-<pasta>-512.png
_ARQUIVOS = {
    'Atletico-GO': 'logo-atletico-goianiense-com-estrela-512.png',
    'Goias': 'logo-goias-esporte-clube-512.png',
}


def escudo(time: str) -> str:
    pasta = _PASTAS.get(time)
    if pasta is None:
        return PADRAO
    arquivo = _ARQUIVOS.get(time, f'logo-{pasta}-512.png')
    return f'https://logodetimes.com/times/{pasta}/{arquivo}'
