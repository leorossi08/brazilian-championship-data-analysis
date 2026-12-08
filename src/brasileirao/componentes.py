"""Blocos de HTML da tela. Recebem dados prontos e devolvem texto; não conhecem o Streamlit."""
from html import escape
from pathlib import Path

import pandas as pd

from .analise import rebaixados, resumo_resultados
from .escudos import escudo
from .times import nome_exibicao

CSS = Path(__file__).with_name('estilo.css')
AMOSTRA_PEQUENA = 30


def estilo() -> str:
    return f'<style>{CSS.read_text(encoding="utf-8")}</style>'


def milhar(numero: int) -> str:
    return f'{numero:,}'.replace(',', '.')


def intervalo_anos(anos) -> str:
    """[2017, 2018, 2019, 2025] -> '2017–2019 e 2025'."""
    blocos: list[list[int]] = []
    for ano in sorted(int(a) for a in anos):
        if blocos and ano == blocos[-1][1] + 1:
            blocos[-1][1] = ano
        else:
            blocos.append([ano, ano])
    textos = [str(i) if i == f else f'{i}–{f}' for i, f in blocos]
    return ' e '.join([', '.join(textos[:-1]), textos[-1]]) if len(textos) > 1 else ''.join(textos)


def titulo(texto: str, nivel: str = 'manchete') -> str:
    return f'<h2 class="{nivel}">{escape(texto)}</h2>'


def paragrafo(texto: str) -> str:
    return f'<p class="texto">{escape(texto)}</p>'


def campo(esquerda: float, rotulo_esquerda: str, direita: float, rotulo_direita: str) -> str:
    metades = ''.join(
        f'<div class="metade"><b>{valor:.0f}%</b><span>{escape(rotulo)}</span></div>'
        for valor, rotulo in ((esquerda, rotulo_esquerda), (direita, rotulo_direita)))
    return f'<div class="campo">{metades}</div>'


def placares(grupos: dict[str, pd.DataFrame]) -> str:
    """Uma linha por grupo: % de vitórias, barra dos três resultados e % de derrotas."""
    linhas = ['<div class="placar cabecalho"><span></span><span>venceu</span>'
              '<span>empates no meio</span><span>perdeu</span></div>']
    for nome, jogos in grupos.items():
        if not len(jogos):
            continue
        resumo = resumo_resultados(jogos)
        v, e, d = resumo['percentual']
        margem = (resumo['ic_alto'][0] - resumo['ic_baixo'][0]) / 2
        aviso = ', amostra pequena' if len(jogos) < AMOSTRA_PEQUENA else ''
        barra = ''.join(f'<i style="width:{p:.2f}%"></i>' for p in (v, e, d))
        descricao = f'{v:.0f}% de vitórias, {e:.0f}% de empates, {d:.0f}% de derrotas'
        linhas.append(
            f'<div class="placar"><div class="criterio">{escape(nome)}'
            f'<small>{milhar(len(jogos))} jogos, margem ±{margem:.0f} p.p.{aviso}</small></div>'
            f'<b class="v">{v:.0f}%</b>'
            f'<div class="barra" role="img" aria-label="{descricao}">{barra}</div>'
            f'<b class="d">{d:.0f}%</b></div>')
    return ''.join(linhas) if len(linhas) > 1 else ''


def ranking(vitorias: pd.Series) -> str:
    itens = ''.join(
        f'<div><img src="{escudo(time)}" alt=""><b>{total}</b>{escape(nome_exibicao(time))}</div>'
        for time, total in vitorias.items())
    return f'<div class="ranking">{itens}</div>'


def identidade(time: str, texto: str) -> str:
    return f'<div class="clube"><img src="{escudo(time)}" alt="">{titulo(texto)}</div>'


def tabela_classificacao(tabela: pd.DataFrame, temporada: int, marcado: str | None = None) -> str:
    colunas = ['Pts', 'J', 'V', 'E', 'D', 'GP', 'GC', 'SG']
    extras = {'E', 'D', 'GP', 'GC'}  # somem em telas estreitas
    classe = {c: ' class="extra"' if c in extras else '' for c in colunas}
    cabecalho = ''.join(f'<th{classe[c]}>{c}</th>' for c in colunas)

    linhas = []
    primeiro_rebaixado = len(tabela) - rebaixados(temporada) + 1
    for posicao, linha in tabela.iterrows():
        zona = ('campeao g4' if posicao == 1 else 'g4' if posicao <= 4
                else 'z4' if posicao >= primeiro_rebaixado else '')
        if linha['time'] == marcado:
            zona += ' marcado'
        valores = ''.join(f'<td{classe[c]}>{linha[c]}</td>' for c in colunas)
        linhas.append(
            f'<tr class="{zona}"><td>{posicao}</td><td class="nome">'
            f'<img src="{escudo(linha["time"])}" alt="">{escape(nome_exibicao(linha["time"]))}</td>'
            f'{valores}</tr>')
    return (f'<table class="tabela"><tr><th></th><th class="nome">Clube</th>{cabecalho}</tr>'
            f'{"".join(linhas)}</table>')


def chances(probabilidades: pd.Series, tabela: pd.DataFrame, marcado: str | None = None,
            minimo: float = 0.005) -> str:
    """Probabilidade prevista ao lado da situação real na mesma data."""
    real = {l['time']: (posicao, l['Pts']) for posicao, l in tabela.iterrows()}
    mostrar = [t for t, p in probabilidades.items() if p >= minimo or t == marcado]
    linhas = []
    for time in mostrar:
        p = probabilidades[time]
        posicao, pontos = real[time]
        valor = '<1%' if p < 0.01 else '>99%' if 0.99 < p < 1 else f'{p:.0%}'
        classe = 'chance marcado' if time == marcado else 'chance'
        linhas.append(
            f'<div class="{classe}"><span><img src="{escudo(time)}" alt="">{escape(nome_exibicao(time))}</span>'
            f'<span><i style="width:{p * 100:.1f}%"></i></span><b>{valor}</b>'
            f'<small>na tabela real: {posicao}º, {pontos} pts</small></div>')
    return ''.join(linhas)
