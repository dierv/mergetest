"""Lingua all'avvio (10/12/2026, l'utente: "se telefono italiano la lingua predefinita è italiano, altrimenti inglese").
Nell'app per iPhone le lingue vere del telefono arrivano in window.__natLangs (SceneDelegate.swift), perché navigator.language
segue le lingue dichiarate dall'app. Uso: python3 v3/test/test_lingua.py"""
import functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/v3/?fast=1'
N = BAD = 0
def ok(c, msg):
    global N, BAD
    N += 1
    if not c: BAD += 1; print('NO  ', msg)
CASES = [  # (lingua del browser, lingue del telefono passate dall'app, scelta salvata, parametro, attesa, cosa)
    ('it-IT', None, None, '', 'it', 'telefono in italiano'),
    ('en-US', None, None, '', 'en', 'telefono in inglese'),
    ('de-DE', None, None, '', 'de', 'telefono in tedesco'),
    ('fr-FR', None, None, '', 'fr', 'telefono in francese'),
    ('es-MX', None, None, '', 'es', 'telefono in spagnolo (Messico)'),
    ('pt-BR', None, None, '', 'pt', 'telefono in portoghese (Brasile)'),
    ('pt-PT', None, None, '', 'pt', 'telefono in portoghese (Portogallo)'),
    ('ja-JP', None, None, '', 'ja', 'telefono in giapponese'),
    ('ko-KR', None, None, '', 'en', 'telefono in coreano: inglese'),
    ('zh-TW', None, None, '', 'en', 'telefono in cinese: inglese'),
    ('it-IT', ['de-AT', 'it-IT'], None, '', 'de', 'app su iPhone in tedesco (Austria)'),
    ('en-US', ['it-IT', 'en-US'], None, '', 'it', 'app su iPhone in italiano (navigator dice inglese)'),
    ('it-IT', ['en-GB'], None, '', 'en', 'app su iPhone in inglese (navigator dice italiano, come fino alla build 31)'),
    ('it-IT', ['sv-SE', 'it-IT'], None, '', 'en', 'app: conta la prima lingua del telefono (svedese: inglese)'),
    ('it-IT', None, 'en', '', 'en', 'scelta salvata nelle Impostazioni'),
    ('en-US', None, None, '&lang=it', 'it', 'parametro ?lang'),
]
with sync_playwright() as p:
    br = p.chromium.launch()
    for loc, nat, saved, q, want, what in CASES:
        c = br.new_context(locale=loc)
        init = ''
        if nat is not None: init += 'window.__natLangs = %s;' % repr(nat).replace("'", '"')
        if saved: init += "localStorage.setItem('semeV3.lingua', '%s');" % saved
        if init: c.add_init_script(init)
        pg = c.new_page(); pg.goto(BASE + q); pg.wait_for_function('window.LANG')
        got = pg.evaluate('window.LANG')
        ok(got == want, f'{what}: {got} (attesa {want})')
        if want not in ('it', 'en'):
            t = pg.evaluate("T('Negozio')")
            ok(t == {'de': 'Shop', 'fr': 'Boutique', 'es': 'Tienda', 'pt': 'Loja', 'ja': 'ショップ'}[want] and pg.evaluate(f"!!window.V3_{want.upper()}_DICT"),
               f'{what}: vocabolario caricato («Negozio» = {t})')
        c.close()
    br.close()
print(f'{N - BAD} su {N} prove vanno' if BAD else f'tutte {N} le prove vanno')
sys.exit(1 if BAD else 0)
