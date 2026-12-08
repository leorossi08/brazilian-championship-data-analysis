"""Interface Streamlit: três abas, cada uma contando uma história. Uso: streamlit run dashboard.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from brasileirao import analise, carga, graficos  # noqa: E402
from brasileirao import componentes as ui  # noqa: E402
from brasileirao.escudos import PADRAO  # noqa: E402
from brasileirao.times import com_artigo, nome_exibicao  # noqa: E402

SEM_ZOOM = {'displayModeBar': False}


# cache_data: o Streamlit reexecuta o script a cada clique; isto evita reler o arquivo.
@st.cache_data
def carregar() -> tuple[pd.DataFrame, pd.DataFrame]:
    partidas = carga.carregar_partidas()
    return partidas, analise.por_time(partidas)


def grafico(figura) -> None:
    st.plotly_chart(figura, width='stretch', config=SEM_ZOOM)


def placares(grupos: dict[str, pd.DataFrame]) -> None:
    html = ui.placares(grupos)
    if html:
        st.html(html)
    else:
        st.info('Não há posse nem chutes registrados neste recorte, só os placares.')


def historia(partidas: pd.DataFrame, times: pd.DataFrame) -> None:
    criterios = analise.criterios(times)
    v, e, d = analise.resumo_resultados(criterios['Mais posse'])['percentual']
    st.html(ui.titulo('Ter mais a bola não ganha jogo no Brasileirão' if d > v
                      else 'Quem tem mais a bola costuma vencer no Brasileirão'))
    st.html(ui.paragrafo(
        f'Em {ui.milhar(len(criterios["Mais posse"]))} partidas com posse registrada, o time '
        f'que ficou mais com a bola perdeu em {d:.0f}% delas e venceu em {v:.0f}%.'))
    st.html(ui.campo(v, 'venceram com mais posse', d, 'perderam com mais posse'))

    st.html(ui.titulo('O que pesa é finalizar, e no gol', 'capitulo'))
    st.html(ui.paragrafo(
        'A mesma pergunta para quatro formas de superar o adversário. Quem acertou mais o alvo '
        'foi quem mais venceu. Quem finalizou mais mesmo com menos posse, o perfil de '
        'contra-ataque, veio logo atrás.'))
    st.html(ui.placares(criterios))
    st.caption(nota_de_cobertura(partidas) + ' São associações, não causas: quem sai na frente '
               'costuma recuar e entregar a bola.')

    evolucao = analise.mando_por_temporada(times)
    a_favor = int((evolucao['Vitória'] > evolucao['Derrota']).sum())
    temporadas = int(evolucao['Vitória'].notna().sum())
    st.html(ui.titulo(
        f'Em {a_favor} de {temporadas} temporadas, o mandante venceu mais que o visitante',
        'capitulo'))
    st.html(ui.paragrafo('Jogar em casa é a vantagem mais constante do campeonato.'))
    st.html(ui.placares({'Mandante': times[times['mando'] == 'Casa']}))
    grafico(graficos.mando_casa_fora(evolucao))

    gols = analise.total_de_gols(partidas)
    st.html(ui.titulo('Quem mais venceu', 'capitulo'))
    media = f'{gols / len(partidas):.2f}'.replace('.', ',')
    st.html(ui.paragrafo(
        f'Vitórias desde {partidas["temporada"].min()}, num universo de '
        f'{ui.milhar(len(partidas))} partidas e {ui.milhar(gols)} gols ({media} por jogo).'))
    st.html(ui.ranking(analise.mais_vitorias(times)))


def nota_de_cobertura(partidas: pd.DataFrame) -> str:
    alvo = analise.cobertura(partidas, 'mandante_chutes_no_alvo')
    nota = f'Chutes no alvo: {ui.intervalo_anos(alvo.index[alvo["com_dado"] > 0])}.'
    ultima = analise.cobertura(partidas).iloc[-1]
    if ultima['com_dado'] < ultima['partidas']:
        nota += (f' De {ultima.name}, há posse e chutes de {ultima["com_dado"]} '
                 f'das {ultima["partidas"]} partidas.')
    return nota


def corrida_do_titulo(partidas: pd.DataFrame, times: pd.DataFrame) -> None:
    anos = sorted(partidas['temporada'].unique().tolist(), reverse=True)
    ano = st.selectbox('Temporada', anos, key='ano_titulo')
    tabela = analise.classificacao(times, ano)
    campeao, vice = tabela.loc[1], tabela.loc[2]
    folga = int(campeao['Pts'] - vice['Pts'])
    pontos = analise.corrida(times, ano)

    sujeito = com_artigo(campeao['time'])
    sujeito = sujeito[0].upper() + sujeito[1:]
    desfecho = ('no desempate' if folga == 0
                else f'com {folga} {"ponto" if folga == 1 else "pontos"} de folga')
    st.html(ui.titulo(f'{sujeito} levou {ano} {desfecho}'))

    desde = analise.lider_desde(pontos, campeao['time'])
    if desde == 1:
        ponta = ' Esteve na ponta em pontos do primeiro ao último jogo.'
    elif desde:
        ponta = f' Do {desde}º jogo em diante, ninguém teve mais pontos com o mesmo número de partidas.'
    else:
        ponta = ''
    st.html(ui.paragrafo(
        f'Foram {campeao["Pts"]} pontos, contra {vice["Pts"]} {com_artigo(vice["time"], "do")}.{ponta}'))
    grafico(graficos.corrida_do_titulo(pontos, campeao['time'], vice['time']))

    st.html(ui.titulo('Classificação final', 'capitulo'))
    st.html(ui.tabela_classificacao(tabela, ano))
    st.caption(f'Faixa verde: quatro primeiros. Faixa vermelha: {analise.rebaixados(ano)} '
               'rebaixados. Calculada pelos placares, sem punições do STJD.')


def seu_clube(partidas: pd.DataFrame, times: pd.DataFrame) -> None:
    anos = sorted(partidas['temporada'].unique().tolist(), reverse=True)
    col_ano, col_clube = st.columns(2)
    ano = col_ano.selectbox('Temporada', anos, index=None, placeholder='Todas', key='ano_clube')

    # Só aparece quem jogou no ano escolhido; a escolha anterior é mantida quando possível.
    opcoes = analise.times_disponiveis(times, ano)
    escolhido = st.session_state.get('clube')
    if escolhido not in opcoes:
        escolhido = analise.classificacao(times, ano or anos[0]).loc[1, 'time']
    st.session_state['clube'] = escolhido
    time = col_clube.selectbox('Clube', opcoes, format_func=nome_exibicao, key='clube')

    recorte = analise.Recorte.criar(partidas, times, ano, time)
    historico = analise.trajetoria(times, time)
    st.html(ui.identidade(time, manchete_do_clube(time, ano, historico)))
    r = analise.resumo_do_time(recorte.linhas)
    st.html(ui.paragrafo(
        f'{r["Jogos"]} jogos: {r["Vitórias"]} vitórias, {r["Empates"]} empates e '
        f'{r["Derrotas"]} derrotas, com {r["Gols pró"]} gols marcados e {r["Gols contra"]} sofridos.'))

    if not ano:
        st.html(ui.titulo('Onde terminou cada temporada', 'capitulo'))
        st.html(ui.paragrafo('Quanto mais alto, melhor. O amarelo marca os títulos; '
                             'os vazios são anos fora da Série A.'))
        grafico(graficos.posicoes(historico))

    linhas = recorte.linhas
    st.html(ui.titulo('Em casa e fora', 'capitulo'))
    placares({'Em casa': linhas[linhas['mando'] == 'Casa'], 'Fora': linhas[linhas['mando'] == 'Fora']})

    st.html(ui.titulo(f'Como {com_artigo(time)} vence', 'capitulo'))
    st.html(ui.paragrafo('Resultado nos jogos em que superou o adversário em cada critério.'))
    placares(analise.criterios(linhas))
    st.caption(nota_de_cobertura(partidas))

    with st.expander('Ver as partidas'):
        st.dataframe(recorte.partidas, width='stretch', hide_index=True)


def manchete_do_clube(time: str, ano: int | None, historico: pd.DataFrame) -> str:
    nome = nome_exibicao(time)
    if ano:
        posicao = int(historico.loc[ano, 'posicao'])
        return f'{nome} foi campeão em {ano}' if posicao == 1 else f'{nome} terminou {ano} em {posicao}º'
    titulos = int((historico['posicao'] == 1).sum())
    if titulos:
        return f'{nome}: {titulos} {"título" if titulos == 1 else "títulos"} desde {historico.index[0]}'
    melhor = historico['posicao'].idxmin()
    return f'{nome}: o mais alto foi o {int(historico.loc[melhor, "posicao"])}º lugar, em {melhor}'


def main() -> None:
    st.set_page_config(page_title='O que ganha jogo no Brasileirão', page_icon=PADRAO)
    st.html(ui.estilo())
    try:
        partidas, times = carregar()
    except (FileNotFoundError, ValueError) as erro:
        st.error(str(erro))
        st.stop()

    abas = st.tabs(['O que ganha jogo', 'A corrida pelo título', 'Seu clube'])
    for aba, secao in zip(abas, (historia, corrida_do_titulo, seu_clube), strict=True):
        with aba:
            secao(partidas, times)


main()
