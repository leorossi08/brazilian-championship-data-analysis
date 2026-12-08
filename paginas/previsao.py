"""Previsão de campeão: o que um modelo simples diria em cada rodada."""
import pandas as pd
import streamlit as st

from brasileirao import caminhos, previsao, rodadas, tela
from brasileirao import componentes as ui

partidas, times = tela.carregar()
temporada, time = tela.filtros()
if not temporada:
    temporada = int(partidas['temporada'].max())
    st.caption(f'Sem temporada escolhida na barra lateral: mostrando {temporada}.')


@st.cache_data(max_entries=200)
def chances(ano: int, rodada: int) -> pd.Series:
    return previsao.probabilidades(tela.carregar()[0], ano, rodada)


st.html(ui.titulo(f'Quem o modelo apontava como campeão de {temporada}'))
cortes = rodadas.datas_de_corte(partidas, temporada)
if temporada <= partidas['temporada'].min() or cortes.empty:
    st.info(f'Não há previsão para {temporada}: o modelo precisa de uma temporada anterior para '
            'saber a força de cada time antes da estreia.')
    st.stop()

ultima = int(cortes.index[-1])
rodada = st.slider('Rodada', 1, ultima, min(19, ultima), key=f'rodada_previsao_{temporada}')
st.html(ui.paragrafo(
    f'Isto é uma previsão, não a tabela. Usa só o que se sabia em {cortes[rodada]:%d/%m/%Y}: '
    'gols da temporada até ali, o desempenho do ano anterior e os jogos que faltavam, '
    f'simulados {ui.milhar(previsao.SIMULACOES)} vezes.'))
if rodada == ultima:
    st.info('Temporada encerrada: não resta jogo a prever.')

tabela = rodadas.classificacao_na_rodada(partidas, times, temporada, rodada)
st.html(ui.chances(chances(temporada, rodada), tabela, time))
st.caption('Clubes abaixo de 0,5% ficam ocultos, salvo o escolhido na barra lateral.')

st.html(ui.titulo('Quanto confiar', 'capitulo'))
arquivo = caminhos.PARTIDAS.with_name('avaliacao_modelo.csv')
if arquivo.exists():
    notas = pd.read_csv(arquivo)
    perto = min(notas['rodada'].unique(), key=lambda r: abs(r - rodada))
    notas = notas[notas['rodada'] == perto]
    medias = notas.groupby('metodo')[['p_campeao', 'log_loss']].mean()
    st.html(ui.paragrafo(
        f'Testado em {notas["temporada"].nunique()} temporadas ({notas["temporada"].min()} a '
        f'{notas["temporada"].max()}) não usadas no ajuste: na rodada {perto}, o modelo dava em média '
        f'{medias.loc["modelo", "p_campeao"]:.0%} a quem de fato foi campeão, contra '
        f'{medias.loc["posição", "p_campeao"]:.0%} de uma regra que olha só a posição na tabela.'))
st.html(ui.paragrafo(
    'Limites: poucas temporadas de teste; ignora elenco, lesões, técnico e outras competições; o '
    'histórico do clube pesa bastante; a incerteza real é maior que a mostrada. Não use para apostas.'))
if temporada < 2019:
    st.caption('Anos até 2018 ajudaram a ajustar o modelo: aqui o desempenho tende a parecer melhor.')
