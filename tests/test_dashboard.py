"""Roda a tela inteira sem navegador."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from brasileirao.componentes import intervalo_anos

APP = str(Path(__file__).resolve().parents[1] / 'dashboard.py')
PAGINAS = ['visao_geral', 'classificacao', 'previsao', 'analises']


def abrir(pagina='visao_geral', temporada=None, time=None):
    app = AppTest.from_file(APP, default_timeout=90).run()
    app.switch_page(f'paginas/{pagina}.py').run()
    if temporada:
        app.sidebar.selectbox(key='temporada').set_value(temporada).run()
    if time:
        app.sidebar.selectbox(key='time').set_value(time).run()
    return app


def texto(app):
    return ' '.join(h.proto.body for h in app.get('html'))


def test_intervalo_de_anos():
    assert intervalo_anos([2025, 2017, 2018, 2019]) == '2017–2019 e 2025'


@pytest.mark.parametrize('pagina', PAGINAS)
@pytest.mark.parametrize('temporada, time', [
    (None, None), (2003, None), (2016, 'Chapecoense'), (2026, 'Remo'), (None, 'Barueri'), (2005, 'Santos')])
def test_paginas_abrem_em_recortes_de_borda(pagina, temporada, time):
    app = abrir(pagina, temporada, time)
    assert not app.exception
    assert not [c for c in texto(app) if ord(c) >= 0x1F000]  # sem emoji


def test_time_que_nao_jogou_no_ano_sai_da_lista():
    app = abrir(time='Mirassol')
    app.sidebar.selectbox(key='temporada').set_value(2019).run()
    filtro = app.sidebar.selectbox(key='time')
    assert 'Mirassol' not in filtro.options
    assert len(filtro.options) == 20
    assert filtro.value is None


def test_filtros_continuam_ao_trocar_de_pagina():
    app = abrir(temporada=2019, time='Santos')
    app.switch_page('paginas/classificacao.py').run()
    assert (app.session_state['temporada'], app.session_state['time']) == (2019, 'Santos')


def test_rodada_muda_a_classificacao():
    app = abrir('classificacao', temporada=2026)
    app.slider[0].set_value(5).run()
    assert 'liderava a rodada 5' in texto(app)


def test_previsao_explica_quando_nao_ha_dados():
    app = abrir('previsao', temporada=2003)
    assert 'Não há previsão para 2003' in app.info[0].value
    assert not app.slider
