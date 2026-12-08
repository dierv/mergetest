"""Prove di difficoltà (8/12, l'utente: "generiamo una decina di livelli test con varie caratteristiche, e te li metto in ordine dal più
facile al più difficile"): ?prova apre l'elenco, si gioca una prova senza vite e senza poteri, il risultato resta e si ritrova nell'elenco.
Uso: python3 v3/test/test_prova.py"""
import functools, http.server, json, os, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/v3/'
N = BAD = 0
def ok(c, m):
    global N, BAD; N += 1
    if not c: BAD += 1; print('NO  ', m)
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + 'index.html?fast=1&prova'); pg.wait_for_timeout(2000)
    ok(pg.locator('#ov.on .prB').count() == 10 and 'Prove di difficoltà' in pg.locator('#ov.on').inner_text(), '?prova: elenco delle 10 prove')
    lv0, ch0 = pg.evaluate('__v3.P().lives'), pg.evaluate('__v3.P().lvl')
    pg.locator('#ov.on .prB[data-k="2"]').click(); pg.wait_for_timeout(500)
    ok(pg.evaluate("document.getElementById('game').classList.contains('on')") and pg.locator('#lvName').inner_text() == 'Prova 3' and pg.locator('#pws > *').count() == 0,
       'si gioca la prova 3, senza poteri')
    ok(pg.evaluate('__v3.state().moves') == pg.evaluate('V3_PROVA[2].moves'), 'mosse della prova')
    for i in range(90):
        if pg.evaluate('!!__v3.state().done'): break
        pg.evaluate('(() => { const s = __v3.state(), V = window.V3; for (let c = 0; c < s.C; c++) if (V.canDrop(s, c)) { __v3.drop(c); return; } })()'); pg.wait_for_timeout(100)
        for _ in range(30):
            if not pg.evaluate('__v3.busy()'): break
            pg.wait_for_timeout(50)
    pg.wait_for_timeout(900)
    t = pg.evaluate("document.querySelector('#ov.on') ? document.querySelector('#ov.on').innerText : ''")
    ok('Prova 3' in t and ('vinta' in t or 'persa' in t), 'a fine prova: vinta o persa ' + t.replace('\n', ' | '))
    # 8/12, seconda serie: a fine prova si dice com'era
    ok(pg.locator('#ov.on [data-o="voto"] button').count() == 3, 'a fine prova: facile, giusta, difficile')
    pg.locator('#ov.on [data-o="voto"] button[data-v="difficile"]').click(); pg.wait_for_timeout(200)
    r = pg.evaluate("JSON.parse(localStorage.getItem('semeV3.prova' + (window.V3_PROVA_SET > 1 ? window.V3_PROVA_SET : '')))")
    ok(r and r.get('2', {}).get('n') == 1 and r.get('2', {}).get('voto') == 'difficile', 'risultato e voto salvati ' + json.dumps(r))
    ok(pg.evaluate('__v3.P().lives') == lv0 and pg.evaluate('__v3.P().lvl') == ch0, 'niente vite perse e niente progressi')
    pg.locator('#ov.on #nBtn').click(); pg.wait_for_timeout(600)
    ok(pg.locator('#ov.on .prB').count() == 10 and pg.locator('#ov.on .prB[data-k="2"].w, #ov.on .prB[data-k="2"].l').count() == 1, 'di nuovo l\'elenco, con la prova 3 segnata')
    # lasciata a metà
    pg.locator('#ov.on .prB[data-k="0"]').click(); pg.wait_for_timeout(500)
    pg.locator('#backBtn').click(); pg.wait_for_timeout(300); pg.locator('#ov.on #yBtn').click(); pg.wait_for_timeout(600)
    r = pg.evaluate("JSON.parse(localStorage.getItem('semeV3.prova' + (window.V3_PROVA_SET > 1 ? window.V3_PROVA_SET : '')))")
    ok(pg.locator('#ov.on .prB').count() == 10 and r.get('0', {}).get('last') == 'quit', 'lasciata a metà: torna all\'elenco')
    ok(not errs, f'nessun errore {errs}')
    print(f'tutte {N} le prove vanno' if not BAD else f'{BAD} prove su {N} NON vanno')
    br.close()
