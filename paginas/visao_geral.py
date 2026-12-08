"""Visão geral: o que acompanha a vitória, no campeonato ou num clube."""
import pandas as pd
import streamlit as st

from brasileirao import analise, graficos, tela
from brasileirao import componentes as ui
from brasileirao.times import com_artigo, nome_exibicao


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


def clube(recorte: analise.Recorte, times: pd.DataFrame) -> None:
    time, ano, linhas = recorte.time, recorte.temporada, recorte.linhas
    historico = analise.trajetoria(times, time)
    st.html(ui.identidade(time, manchete_do_clube(time, ano, historico)))
    r = analise.resumo_do_time(linhas)
    st.html(ui.paragrafo(
        f'{r["Jogos"]} jogos: {r["Vitórias"]} vitórias, {r["Empates"]} empates e '
        f'{r["Derrotas"]} derrotas, com {r["Gols pró"]} gols marcados e {r["Gols contra"]} sofridos.'))
    if not ano:
        st.html(ui.titulo('Onde terminou cada temporada', 'capitulo'))
        st.html(ui.paragrafo('Quanto mais alto, melhor. O amarelo marca os títulos; '
                             'os vazios são anos fora da Série A.'))
        tela.grafico(graficos.posicoes(historico))
    st.html(ui.titulo('Em casa e fora', 'capitulo'))
    tela.placares({'Em casa': linhas[linhas['mando'] == 'Casa'], 'Fora': linhas[linhas['mando'] == 'Fora']})
    st.html(ui.titulo(f'Quando {com_artigo(time)} supera o adversário', 'capitulo'))
    st.html(ui.paragrafo('Resultado nos jogos em que teve mais de cada critério. Associação, não causa.'))
    tela.placares(analise.criterios(linhas))
    st.caption(tela.nota_de_cobertura(recorte.partidas))
    with st.expander('Ver as partidas'):
        st.dataframe(recorte.partidas, width='stretch', hide_index=True)


def campeonato(recorte: analise.Recorte) -> None:
    ano, linhas, partidas = recorte.temporada, recorte.linhas, recorte.partidas
    onde = f'em {ano}' if ano else 'no Brasileirão'
    criterios = analise.criterios(linhas)
    com_posse = criterios['Mais posse']

    if len(com_posse):
        v, _, d = analise.resumo_resultados(com_posse)['percentual']
        verbo = 'perde mais do que vence' if d > v else 'vence mais do que perde'
        st.html(ui.titulo(f'Quem fica mais com a bola {verbo} {onde}'))
        frase = (f'Em {ui.milhar(len(com_posse))} partidas com posse registrada, o time que ficou '
                 f'mais com a bola venceu {v:.0f}% e perdeu {d:.0f}%.')
        anos = analise.por_temporada(com_posse)
        if len(anos) > 1:
            frase += (f' Houve mais derrotas que vitórias em {int((anos["derrotas"] > anos["vitorias"]).sum())} '
                      f'das {len(anos)} temporadas com dados suficientes.')
        st.html(ui.paragrafo(frase))
        st.html(ui.campo(v, 'venceram com mais posse', d, 'perderam com mais posse'))

        st.html(ui.titulo('Acertar o alvo é o que mais acompanha a vitória'
                          if len(criterios['Mais chutes no alvo']) else 'O que acompanha a vitória', 'capitulo'))
        st.html(ui.paragrafo(
            'Quatro formas de superar o adversário. São associações, não causas: quem sai na frente '
            'costuma recuar e ceder a bola, e todo gol que não é contra já conta como chute no alvo.'))
        st.html(ui.placares(criterios))
        st.caption(tela.nota_de_cobertura(partidas) +
                   ' Cada linha usa um conjunto de jogos diferente; a comparação na mesma amostra está em Análises.')
    else:
        st.html(ui.titulo(f'Só há placares {onde}'))
        st.html(ui.paragrafo('Não há posse nem chutes registrados para este período.'))

    evolucao = analise.mando_por_temporada(linhas)
    casa = linhas[linhas['mando'] == 'Casa']
    if ano:
        st.html(ui.titulo(f'O mandante em {ano}', 'capitulo'))
    else:
        a_favor = int((evolucao['Vitória'] > evolucao['Derrota']).sum())
        st.html(ui.titulo(f'Em {a_favor} de {int(evolucao["Vitória"].notna().sum())} temporadas, '
                          'o mandante venceu mais que o visitante', 'capitulo'))
    st.html(ui.placares({'Mandante': casa}))
    if not ano:
        tela.grafico(graficos.mando_casa_fora(evolucao))

    gols = analise.total_de_gols(partidas)
    media = f'{gols / len(partidas):.2f}'.replace('.', ',')
    st.html(ui.titulo('Quem mais venceu', 'capitulo'))
    st.html(ui.paragrafo(f'{ui.milhar(len(partidas))} partidas e {ui.milhar(gols)} gols '
                         f'({media} por jogo) {onde}.'))
    st.html(ui.ranking(analise.mais_vitorias(linhas)))
    with st.expander('Ver as partidas'):
        st.dataframe(partidas, width='stretch', hide_index=True)


partidas, times = tela.carregar()
recorte = analise.Recorte.criar(partidas, times, *tela.filtros())
if recorte.time:
    clube(recorte, times)
else:
    campeonato(recorte)
