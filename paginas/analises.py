"""Análises: os mesmos critérios com denominador, margem de erro e cobertura."""
import streamlit as st

from brasileirao import analise, graficos, qualidade, tela
from brasileirao import componentes as ui

partidas, times = tela.carregar()
recorte = analise.Recorte.criar(partidas, times, *tela.filtros())
linhas = recorte.linhas
quem = ui.nome_exibicao(recorte.time) if recorte.time else 'Campeonato'

st.html(ui.titulo('Os critérios resistem a uma comparação justa?'))
st.html(ui.paragrafo(
    f'{quem}, {recorte.periodo}. Aqui só entram partidas que têm posse, chutes e chutes no alvo, '
    'para que as quatro linhas falem dos mesmos jogos.'))
tela.placares(analise.criterios(analise.amostra_comum(linhas)))
st.caption('A margem é o intervalo de Wilson de 95% das vitórias. Ele supõe jogos independentes; como '
           'há os mesmos times e temporadas, a incerteza real é maior. Empates no critério ficam fora.')

st.html(ui.titulo('Ano a ano', 'capitulo'))
opcoes = ['Mandante', *analise.criterios(linhas)]
escolha = st.selectbox('Critério', opcoes, key='criterio')
base = linhas[linhas['mando'] == 'Casa'] if escolha == 'Mandante' else analise.criterios(linhas)[escolha]
minimo = 15 if recorte.time else analise.MINIMO_POR_TEMPORADA
anos = analise.por_temporada(base, minimo)
if recorte.temporada:
    st.info('Escolha "Todas" em Temporada para comparar os anos.')
elif anos.empty:
    st.info(f'Nenhuma temporada tem ao menos {minimo} jogos com este critério.')
else:
    cobertura = analise.cobertura(partidas)
    parciais = set(cobertura.index[(cobertura['com_dado'] > 0) &
                                   (cobertura['com_dado'] < 0.9 * cobertura['partidas'])])
    if escolha == 'Mandante':
        parciais = set()
    tela.grafico(graficos.resultados_por_temporada(anos, parciais))
    st.caption(f'Barras: intervalo de 95%. Anos com menos de {minimo} jogos ficam fora. '
               'Marcador vazado: cobertura parcial na temporada. ' + tela.nota_de_cobertura(recorte.partidas))
    with st.expander('Ver os números e denominadores'):
        st.dataframe(anos.round(1), width='stretch', hide_index=True)

st.html(ui.titulo('O que há de dados em cada ano', 'capitulo'))
st.html(ui.paragrafo('Partidas com cada informação. Zero aqui significa que não foi coletado.'))
st.dataframe(qualidade.cobertura_por_temporada(partidas), width='stretch')
with st.expander('Avisos de qualidade'):
    for aviso in qualidade.avisos(partidas):
        st.markdown(f'- {aviso}')
