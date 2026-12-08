"""Prove, versione 3 (8/12 sera, l'utente: "elabora queste risposte/statistiche, poi riproponimi la rielaborata versione 3 dei 10 livelli
di test"): ?prova=3 apre le 10 prove nuove; le altre due serie restano (le prova anche sua moglie) e ognuna ha i suoi risultati; nei
risultati copiati ci sono i tentativi uno per uno e il pollice su/giù. Anche: i 10 livelli rispettano le regole della versione 3.
Uso: python3 v3/test/test_prova_v3.py"""
import functools, http.server, json, os, subprocess, threading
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
dati = json.load(open(os.path.join(ROOT, 'v3', 'tools', 'prova3_dati.json'), encoding='utf-8'))
ok(len(dati) == 10 and sorted(d['classe'] for d in dati) == ['difficile'] * 3 + ['facile'] * 2 + ['normale'] * 5, 'dati: 10 prove, 3 difficili, 5 normali, 2 facili')
MARG = {'difficile': 5, 'normale': 7, 'facile': 9}
ok(all(d['par'] + MARG[d['classe']] <= d['mosse'] for d in dati), 'dati: mai mosse esatte (almeno 5 più del minimo possibile nei difficili, 7 nei normali, 9 nei facili)')
fig = [d['ricetta'] for d in dati if d['ricetta'].startswith('figura')]
ok(len(fig) >= 6 and len(set(fig)) == len(fig), 'dati: almeno 6 figure (le composizioni della serie 2) e nessuna due volte ' + str(fig))
ok(all(0.9 <= d['carico'] <= 1.15 for d in dati if d['classe'] == 'difficile') and all(d['carico'] <= 0.8 for d in dati if d['classe'] == 'facile'), 'dati: lavoro per mossa 0,9–1,15 nei difficili, fino a 0,8 nei facili')
cl = [d['classe'] for d in dati]
ok(cl[0] == 'normale' and all(a != b or a == 'normale' for a, b in zip(cl, cl[1:])), 'dati: si comincia da un normale, mai due facili o due difficili di fila')
ok(all(11 <= d['mosse'] <= 36 for d in dati), 'dati: mosse fra 11 e 36')
# le regole della versione 3, rifatte sui livelli pubblicati: niente scorciatoie, niente coppie pronte, inizio solido
js = """
global.window = {}; require('./v3/prova_v3.js');
const R = require('./v3/tools/regole.js'), G = require('./v3/tools/genera.js');
console.log(JSON.stringify(window.V3_PROVA_V3.map(L => ({ no: R.controlli3(L, 6).no, coppie: G.hasPairs(L), solido: G.solidStart(L), mosse: L.moves }))));
"""
chk = json.loads(subprocess.run(['node', '-e', js], cwd=ROOT, capture_output=True, text=True).stdout)
ok(len(chk) == 10 and all(not c['no'] and not c['coppie'] and c['solido'] for c in chk), 'ogni prova passa i controlli della versione 3 ' + json.dumps([c['no'] for c in chk if c['no']], ensure_ascii=False))
ok([c['mosse'] for c in chk] == [d['mosse'] for d in dati], 'le mosse pubblicate sono quelle dei dati')
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + 'index.html?fast=1&prova=3'); pg.wait_for_timeout(2000)
    ok(pg.locator('#ov.on .prB').count() == 10 and pg.locator('#ov.on h2').inner_text() == 'Prove: versione 3', '?prova=3: elenco delle 10 prove della versione 3')
    ok(pg.locator('#ov.on .prSw').count() == 4 and pg.locator('#ov.on .prSw[data-s="n"]').count() == 1 and pg.locator('#ov.on .prSw[data-s="r"]').count() == 1 and pg.locator('#ov.on .prSw[data-s^="4."]').count() == 1 and pg.locator('#ov.on .prSw[data-s="5"]').count() == 1, 'in fondo i pulsantini per le altre due serie, per la versione 4 e per la 5')
    def gioca(k, vinci):
        pg.locator(f'#ov.on .prB[data-k="{k}"]').click(); pg.wait_for_timeout(500)
        if not vinci:   # finisci le mosse sempre nella stessa colonna possibile: di solito si perde
            pass
        for i in range(120):
            if pg.evaluate('!!__v3.state().done'): break
            pg.evaluate('(() => { const s = __v3.state(), V = window.V3; for (let c = 0; c < s.C; c++) if (V.canDrop(s, c)) { __v3.drop(c); return; } })()'); pg.wait_for_timeout(90)
            for _ in range(30):
                if not pg.evaluate('__v3.busy()'): break
                pg.wait_for_timeout(50)
        pg.wait_for_timeout(900)
    lv0, ch0 = pg.evaluate('__v3.P().lives'), pg.evaluate('__v3.P().lvl')
    gioca(0, False)
    t = pg.evaluate("document.querySelector('#ov.on') ? document.querySelector('#ov.on').innerText : ''")
    ok('Prova 1' in t and ('vinta' in t or 'persa' in t) and 'Ti è piaciuta?' in t, 'a fine prova: esito, voto e «ti è piaciuta?» ' + t.replace('\n', ' | ')[:120])
    pg.locator('#ov.on [data-o="voto"] button[data-v="difficile"]').click(); pg.wait_for_timeout(150)
    pg.locator('#ov.on [data-o="piace"] button[data-v="1"]').click(); pg.wait_for_timeout(150)
    r = pg.evaluate("JSON.parse(localStorage.getItem('semeV3.provaV3'))")
    ok(r and r['0']['n'] == 1 and r['0']['voto'] == 'difficile' and r['0']['piace'] == 1 and len(r['0']['h']) == 1 and r['0']['h'][0][0] in 'vp', 'risultato, voto, pollice e tentativo salvati ' + json.dumps(r))
    ok('👍' in pg.locator('#ov.on .chP').first.inner_text(), 'il pollice si vede nel riepilogo')
    pg.locator('#ov.on #againBtn').click(); pg.wait_for_timeout(500)
    for i in range(120):
        if pg.evaluate('!!__v3.state().done'): break
        pg.evaluate('(() => { const s = __v3.state(), V = window.V3; for (let c = s.C - 1; c >= 0; c--) if (V.canDrop(s, c)) { __v3.drop(c); return; } })()'); pg.wait_for_timeout(90)
        for _ in range(30):
            if not pg.evaluate('__v3.busy()'): break
            pg.wait_for_timeout(50)
    pg.wait_for_timeout(900)
    r = pg.evaluate("JSON.parse(localStorage.getItem('semeV3.provaV3'))")
    ok(r['0']['n'] == 2 and len(r['0']['h']) == 2 and r['0']['voto'] == 'difficile', 'secondo tentativo: due righe nella cronologia, il voto resta ' + json.dumps(r['0']))
    ok(pg.evaluate('__v3.P().lives') == lv0 and pg.evaluate('__v3.P().lvl') == ch0, 'niente vite perse e niente progressi')
    ok(pg.evaluate("localStorage.getItem('semeV3.provaR')") is None and pg.evaluate("localStorage.getItem('semeV3.prova2')") is None, 'le altre serie non sono toccate')
    pg.locator('#ov.on #nBtn').click(); pg.wait_for_timeout(600)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove: versione 3' and pg.locator('#ov.on .prB[data-k="0"].w, #ov.on .prB[data-k="0"].l').count() == 1, 'di nuovo l\'elenco della versione 3, con la prova 1 segnata')
    # risultati copiati: con i tentativi uno per uno
    pg.evaluate("navigator.clipboard.writeText = t => { window.__copiato = t; return Promise.resolve(); }")
    pg.locator('#ov.on #prCopy').click(); pg.wait_for_timeout(300)
    cp = pg.evaluate('window.__copiato || ""')
    ok(cp.startswith('Prove: versione 3') and '1: ' in cp and '[' in cp.split('\n')[1] and '👍' in cp.split('\n')[1] and '10: da giocare' in cp, 'risultati copiati con i tentativi: ' + cp.split('\n')[1])
    # le altre serie
    pg.locator('#ov.on .prSw[data-s="r"]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove: regole nuove' and pg.locator('#ov.on .prB.w, #ov.on .prB.l').count() == 0 and pg.locator('#ov.on .prSw[data-s="3"]').count() == 1, 'pulsante: le regole nuove, coi loro risultati (nessuno)')
    pg.locator('#ov.on .prSw[data-s="n"]').click(); pg.wait_for_timeout(400)
    ok('Prove di difficoltà' in pg.locator('#ov.on h2').inner_text() and pg.locator('#ov.on .prB').count() == pg.evaluate('V3_PROVA.length'), 'pulsante: la serie di prova.js')
    pg.locator('#ov.on .prSw[data-s="3"]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove: versione 3' and pg.locator('#ov.on .prB.w, #ov.on .prB.l').count() == 1, 'pulsante: di nuovo la versione 3')
    # ?prova e ?prova=regole aprono ancora le loro serie
    for q, tit in (('prova', 'Prove di difficoltà'), ('prova=regole', 'Prove: regole nuove')):
        pg2 = ctx.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
        pg2.goto(BASE + 'index.html?fast=1&' + q); pg2.wait_for_timeout(1800)
        ok(tit in pg2.locator('#ov.on h2').inner_text(), '?' + q + ' apre ancora la sua serie'); pg2.close()
    # iPhone piccolo: l'elenco coi tre pulsanti in fondo si vede tutto (si può scorrere)
    pg3 = br.new_context(locale='it-IT', viewport={'width': 320, 'height': 568}).new_page(); pg3.on('pageerror', lambda e: errs.append(str(e)))
    pg3.goto(BASE + 'index.html?fast=1&prova=3'); pg3.wait_for_timeout(1800)
    pg3.locator('#ov.on #nBtn').scroll_into_view_if_needed(); bb = pg3.locator('#ov.on #nBtn').bounding_box()
    ok(bb and bb['y'] + bb['height'] <= 568 + 1 and bb['y'] >= 0, 'iPhone SE: il pulsante Chiudi si raggiunge ' + json.dumps(bb))
    ok(not errs, f'nessun errore {errs}')
    print(f'tutte {N} le prove vanno' if not BAD else f'{BAD} prove su {N} NON vanno')
    br.close()
