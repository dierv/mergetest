"""Prove «regole nuove» (8/12, l'utente, sulle regole proposte per generare i livelli: "no, dammene 10 di prova"): ?prova=regole apre le 10
prove fatte con tools/regole.js, accanto alla serie in corso (?prova); risultati a parte (semeV3.provaR); il pulsante in fondo all'elenco
passa da una serie all'altra. Anche: ogni prova rispetta i controlli di regole.js (lo dice tools/prova_regole_dati.json).
Uso: python3 v3/test/test_prova_regole.py"""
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
dati = json.load(open(os.path.join(ROOT, 'v3', 'tools', 'prova_regole_dati.json'), encoding='utf-8'))
ok(len(dati) == 10 and sorted(d['classe'] for d in dati) == ['difficile'] * 4 + ['facile'] * 2 + ['normale'] * 4, 'dati: 10 prove, 4 difficili, 4 normali, 2 facili')
ok(all(10 <= d['mosse'] <= 36 for d in dati), 'dati: mosse fra 10 e 36')
ok(all(d['par'] + 2 <= d['mosse'] for d in dati), 'dati: mai mosse esatte (almeno 2 più del minimo possibile)')
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + 'index.html?fast=1&prova=regole'); pg.wait_for_timeout(2000)
    t = pg.locator('#ov.on').inner_text()
    ok(pg.locator('#ov.on .prB').count() == 10 and 'Prove: regole nuove' in pg.locator('#ov.on h2').inner_text(), '?prova=regole: elenco delle 10 prove con le regole nuove')
    ok(pg.evaluate('V3_PROVA_R.length') == 10 and pg.evaluate('V3_PROVA_R.every((L, k) => L.moves === %s[k])' % json.dumps([d['mosse'] for d in dati])), 'le prove della pagina sono quelle dei dati')
    lv0, ch0 = pg.evaluate('__v3.P().lives'), pg.evaluate('__v3.P().lvl')
    pg.locator('#ov.on .prB[data-k="1"]').click(); pg.wait_for_timeout(500)
    ok(pg.evaluate("document.getElementById('game').classList.contains('on')") and pg.locator('#lvName').inner_text() == 'Prova 2' and pg.locator('#pws > *').count() == 0, 'si gioca la prova 2, senza poteri')
    ok(pg.evaluate('__v3.state().moves') == pg.evaluate('V3_PROVA_R[1].moves'), 'mosse della prova')
    for i in range(90):
        if pg.evaluate('!!__v3.state().done'): break
        pg.evaluate('(() => { const s = __v3.state(), V = window.V3; for (let c = 0; c < s.C; c++) if (V.canDrop(s, c)) { __v3.drop(c); return; } })()'); pg.wait_for_timeout(100)
        for _ in range(30):
            if not pg.evaluate('__v3.busy()'): break
            pg.wait_for_timeout(50)
    pg.wait_for_timeout(900)
    t = pg.evaluate("document.querySelector('#ov.on') ? document.querySelector('#ov.on').innerText : ''")
    ok('Prova 2' in t and ('vinta' in t or 'persa' in t), 'a fine prova: vinta o persa ' + t.replace('\n', ' | '))
    pg.locator('#ov.on [data-o="voto"] button[data-v="giusta"]').click(); pg.wait_for_timeout(200)
    r = pg.evaluate("JSON.parse(localStorage.getItem('semeV3.provaR'))")
    ok(r and r.get('1', {}).get('n') == 1 and r.get('1', {}).get('voto') == 'giusta', 'risultato e voto salvati a parte ' + json.dumps(r))
    ok(pg.evaluate("localStorage.getItem('semeV3.prova' + (window.V3_PROVA_SET > 1 ? window.V3_PROVA_SET : ''))") is None, 'la serie in corso non è toccata')
    ok(pg.evaluate('__v3.P().lives') == lv0 and pg.evaluate('__v3.P().lvl') == ch0, 'niente vite perse e niente progressi')
    pg.locator('#ov.on #nBtn').click(); pg.wait_for_timeout(600)
    ok(pg.locator('#ov.on .prB').count() == 10 and 'Prove: regole nuove' in pg.locator('#ov.on h2').inner_text() and pg.locator('#ov.on .prB[data-k="1"].w, #ov.on .prB[data-k="1"].l').count() == 1, 'di nuovo l\'elenco delle regole nuove, con la prova 2 segnata')
    # il pulsante passa alla serie in corso e torna indietro
    pg.locator('#ov.on .prSw[data-s="n"]').click(); pg.wait_for_timeout(400)
    t = pg.locator('#ov.on').inner_text()
    ok('Prove di difficoltà' in pg.locator('#ov.on h2').inner_text() and pg.locator('#ov.on .prB.w, #ov.on .prB.l').count() == 0 and pg.locator('#ov.on .prB').count() == pg.evaluate('V3_PROVA.length'), 'pulsante: la serie in corso, coi suoi risultati (nessuno)')
    pg.locator('#ov.on .prSw[data-s="r"]').click(); pg.wait_for_timeout(400)
    ok('Prove: regole nuove' in pg.locator('#ov.on h2').inner_text() and pg.locator('#ov.on .prB.w, #ov.on .prB.l').count() == 1, 'pulsante: di nuovo le regole nuove')
    # ?prova (senza «regole») apre ancora la serie in corso
    pg2 = ctx.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
    pg2.goto(BASE + 'index.html?fast=1&prova'); pg2.wait_for_timeout(2000)
    ok('Prove di difficoltà' in pg2.locator('#ov.on h2').inner_text(), '?prova apre ancora la serie in corso')
    ok(not errs, f'nessun errore {errs}')
    print(f'tutte {N} le prove vanno' if not BAD else f'{BAD} prove su {N} NON vanno')
    br.close()
