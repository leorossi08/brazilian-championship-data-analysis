"""Classificação por rodada: a tabela como era em cada momento."""
import streamlit as st

from brasileirao import analise, graficos, rodadas, tela
from brasileirao import componentes as ui
from brasileirao.times import com_artigo

partidas, times = tela.carregar()
temporada, time = tela.filtros()
if not temporada:
    temporada = int(partidas['temporada'].max())
    st.caption(f'Sem temporada escolhida na barra lateral: mostrando {temporada}.')


@st.cache_data
def evolucao(ano: int):
    return rodadas.evolucao_posicoes(*tela.carregar(), ano)


cortes = rodadas.datas_de_corte(partidas, temporada)
if cortes.empty:
    st.info(f'Não há número de rodada nas partidas de {temporada}, então não dá para montar a evolução.')
    st.stop()

ultima = int(cortes.index[-1])
rodada = st.slider('Rodada', 1, ultima, ultima, key=f'rodada_tabela_{temporada}')
tabela = rodadas.classificacao_na_rodada(partidas, times, temporada, rodada)
lider, vice = tabela.loc[1], tabela.loc[2]
folga = int(lider['Pts'] - vice['Pts'])
sujeito = com_artigo(lider['time'])
sujeito = sujeito[0].upper() + sujeito[1:]
distancia = ('empatado em pontos com o 2º' if folga == 0
             else f'com {folga} {"ponto" if folga == 1 else "pontos"} de folga')
verbo = f'foi campeão de {temporada}' if rodada == ultima else f'liderava a rodada {rodada}'
st.html(ui.titulo(f'{sujeito} {verbo} {distancia}'))

jogados = len(rodadas.ate_a_rodada(partidas, partidas, temporada, rodada))
st.html(ui.paragrafo(
    f'Situação em {cortes[rodada]:%d/%m/%Y}, com {jogados} partidas disputadas. Jogos adiados só '
    'entram na data em que aconteceram, por isso os times podem ter números de jogos diferentes.'))
st.html(ui.tabela_classificacao(tabela, temporada, time))
st.caption(f'Faixas: quatro primeiros e {analise.rebaixados(temporada)} últimos naquele momento. '
           'Calculada pelos placares (pontos, vitórias, saldo, gols pró), sem punições do STJD.')

destaque = [time] if time else [lider['time'], vice['time']]
st.html(ui.titulo('Como as posições mudaram', 'capitulo'))
st.html(ui.paragrafo('Passe o cursor sobre uma linha para identificar o clube. '
                     'Escolha um time na barra lateral para destacá-lo.'))
tela.grafico(graficos.posicoes_por_rodada(evolucao(temporada), rodada, destaque))

st.html(ui.titulo('A corrida de pontos', 'capitulo'))
final = analise.classificacao(times, temporada)
pontos = analise.corrida(rodadas.ate_a_rodada(times, partidas, temporada, rodada), temporada)
if len(pontos) > 1:
    campeao = final.loc[1, 'time'] if rodada == ultima else lider['time']
    segundo = final.loc[2, 'time'] if rodada == ultima else vice['time']
    if {campeao, segundo} <= set(pontos.columns):
        tela.grafico(graficos.corrida_do_titulo(pontos, campeao, segundo))
else:
    st.info('A corrida de pontos aparece a partir da 2ª rodada.')
