"""Roda a tela inteira sem navegador."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from brasileirao.componentes import intervalo_anos

APP = str(Path(__file__).resolve().parents[1] / 'dashboard.py')


def abrir():
    return AppTest.from_file(APP, default_timeout=60).run()


def test_intervalo_de_anos():
    assert intervalo_anos([2025, 2017, 2018, 2019]) == '2017–2019 e 2025'


def test_abre_sem_erros_e_sem_emoji():
    app = abrir()
    assert not app.exception
    html = ' '.join(h.proto.body for h in app.get('html'))
    assert not [c for c in html if ord(c) >= 0x1F000]


def test_clube_que_nao_jogou_no_ano_sai_da_lista():
    app = abrir()
    app.selectbox(key='clube').set_value('Mirassol').run()
    assert 'Mirassol' in app.session_state['clube']

    app.selectbox(key='ano_clube').set_value(2019).run()
    clube = app.selectbox(key='clube')
    assert 'Mirassol' not in clube.options
    assert len(clube.options) == 20
    assert clube.value == 'Flamengo'  # campeão de 2019


def test_clube_que_jogou_no_ano_continua_escolhido():
    app = abrir()
    app.selectbox(key='clube').set_value('Santos').run()
    app.selectbox(key='ano_clube').set_value(2019).run()
    assert app.selectbox(key='clube').value == 'Santos'


@pytest.mark.parametrize('ano, clube', [(2003, 'Cruzeiro'), (2016, 'Chapecoense'), (2026, 'Remo'),
                                        (None, 'Barueri')])
def test_recortes_de_borda(ano, clube):
    app = abrir()
    if ano:
        app.selectbox(key='ano_titulo').set_value(ano).run()
        app.selectbox(key='ano_clube').set_value(ano).run()
    app.selectbox(key='clube').set_value(clube).run()
    assert not app.exception
