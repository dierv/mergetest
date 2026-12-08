"""Prove, versione 4 (8/12 notte, l'utente: "preparamene 80. riassumendone 10 per ogni 100 livelli, cosi proviamo ogni ostacolo"):
?prova=4 apre 8 elenchi da 10 prove, uno per blocco di 100 livelli; la prima prova di ogni blocco è il livello vero che presenta la
novità, con la sua spiegazione; ogni blocco ha i suoi risultati; le altre serie restano.
Uso: python3 v3/test/test_prova_v4.py"""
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
NOV = ['zm', 'f', 'r', 's', 'x', 'y', 'w', 'l']                      # la novità di ogni blocco: zolle e massi, formiche, rovi, palude, fuoco, farfalle, ragnatele, lanterne
import math
MARG = lambda cl, m: math.ceil(max({'facile': 6, 'normale': 5, 'difficile': 4}[cl], {'facile': 0.40, 'normale': 0.30, 'difficile': 0.22}[cl] * m))
LARGA = {'facile': (0, 0.84), 'normale': (0.8, 1.02), 'difficile': (0.99, 1.16)}
dati = json.load(open(os.path.join(ROOT, 'v3', 'tools', 'prova4_dati.json'), encoding='utf-8'))
ok(len(dati) == 80 and all(sum(1 for d in dati if d['blocco'] == b) == 10 for b in range(1, 9)), f'dati: 80 prove, 10 per blocco ({len(dati)})')
for b in range(1, 9):
    g = [d for d in dati if d['blocco'] == b]; cl = [d['classe'] for d in g]
    ok(cl[:1] == ['novità'] and sorted(cl[1:]) == ['difficile'] * 3 + ['facile'] + ['normale'] * 5, f'blocco {b}: la novità, poi 1 facile, 5 normali e 3 difficili {cl}')
    ok(sum(1 for d in g if any(k in d['ostacoli'] for k in NOV[b - 1])) >= 4, f'blocco {b}: la novità del blocco in almeno 4 prove ' + str([d['ostacoli'] for d in g]))
    ok(cl[1:2] == ['normale'] and all(not (x == y == 'difficile') for x, y in zip(cl, cl[1:])), f'blocco {b}: dopo la novità un normale, mai due difficili di fila')
    fig = [d['ricetta'] for d in g[1:] if d['ricetta'].startswith('figura')]
    ok(len(set(fig)) == len(fig), f'blocco {b}: nessuna figura due volte {fig}')
fatte = [d for d in dati if d['classe'] != 'novità']
ok(all(d['par'] + MARG(d['classe'], d['mosse']) <= d['mosse'] for d in fatte), 'mai mosse esatte: in più del minimo possibile almeno il 22% delle mosse nei difficili, il 30% nei normali, il 40% nei facili')
ass = [d for d in fatte if not d['fasciaRelativa']]             # con formiche, fuoco e lanterne la classe è data in confronto agli altri tabelloni con la stessa novità
ok(all(LARGA[d['classe']][0] <= d['densita'] <= LARGA[d['classe']][1] for d in ass), 'la classe la dà la densità (fasce larghe): ' + str([(d['blocco'], d['prova'], d['classe'], d['densita']) for d in ass if not LARGA[d['classe']][0] <= d['densita'] <= LARGA[d['classe']][1]]))
ok(sum(1 for d in fatte if not d['fasciaLarga'] and not d['fasciaRelativa']) >= 45 and len(fatte) - len(ass) <= 14, 'almeno 45 prove su 72 nelle fasce strette, al massimo 14 con la classe «in confronto»: ' + str((sum(1 for d in fatte if not d['fasciaLarga'] and not d['fasciaRelativa']), len(fatte) - len(ass))))
for b in range(1, 9):
    g = [d for d in fatte if d['blocco'] == b]
    ok(max(d['densita'] for d in g if d['classe'] == 'facile') < min(d['densita'] for d in g if d['classe'] == 'difficile' and not d['fasciaRelativa']), f'blocco {b}: i difficili sono più densi del facile')
for k in 'frsxywl':
    ok(sum(1 for d in dati if k in d['ostacoli']) >= 4, f'ostacolo «{k}» in almeno 4 prove: ' + str(sum(1 for d in dati if k in d['ostacoli'])))
ok(all(9 <= d['mosse'] <= 36 for d in dati), 'mosse fra 9 e 36')
js = """
global.window = {}; require('./v3/prova_v4.js');
const P4 = require('./v3/tools/prova4.js'), G = require('./v3/tools/genera.js'), LV = require('./v3/livelli.js');
console.log(JSON.stringify(window.V3_PROVA_V4.map((Lb, b) => Lb.map((L, k) => ({ no: k ? P4.controlli4(L, b).no : [], coppie: k ? G.hasPairs(L) : false, solido: k ? G.solidStart(L) : true, mosse: L.moves, hint: !!L.hint, dark: !!L.dark,
  vero: k ? null : JSON.stringify(L.map) === JSON.stringify(LV[(b ? b * 100 + 1 : 50) - 1].map) && L.moves === LV[(b ? b * 100 + 1 : 50) - 1].moves && L.hint === LV[(b ? b * 100 + 1 : 50) - 1].hint })))));
"""
chk = json.loads(subprocess.run(['node', '-e', js], cwd=ROOT, capture_output=True, text=True).stdout)
ok(len(chk) == 8 and all(len(x) == 10 for x in chk), 'prova_v4.js: 8 blocchi da 10')
ok(all(not c['no'] and not c['coppie'] and c['solido'] for x in chk for c in x), 'ogni prova fatta passa i controlli ' + json.dumps([c['no'] for x in chk for c in x if c['no']], ensure_ascii=False))
ok(all(x[0]['vero'] and x[0]['hint'] for x in chk), 'la prima prova di ogni blocco è il livello vero della novità, con la spiegazione')
ok([c['mosse'] for x in chk for c in x] == [d['mosse'] for d in dati], 'le mosse pubblicate sono quelle dei dati')
ok(chk[7][0]['dark'] and any(c['dark'] for c in chk[7][1:]), 'blocco 8: il buio c\'è, anche fuori dalla prima prova')
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + 'index.html?fast=1&prova=4'); pg.wait_for_timeout(2000)
    ok(pg.locator('#ov.on .prB').count() == 10 and pg.locator('#ov.on h2').inner_text() == 'Prove 4 · 1–100', '?prova=4: le 10 prove del blocco 1 ' + pg.locator('#ov.on h2').inner_text())
    ok(pg.locator('#ov.on .prSw[data-s^="4."]').count() == 8 and pg.locator('#ov.on .prSw[data-s="4.1"].on').count() == 1, 'in cima gli 8 blocchi, il primo acceso')
    ok(all(pg.locator(f'#ov.on .prSw[data-s="{s}"]').count() == 1 for s in ('n', 'r', '3')), 'in fondo le altre tre serie')
    pg.locator('#ov.on .prSw[data-s="4.3"]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove 4 · 201–300' and pg.locator('#ov.on .prSw[data-s="4.3"].on').count() == 1, 'blocco 3: titolo e pulsantino')
    def gioca(k, da_destra=False):
        pg.locator(f'#ov.on .prB[data-k="{k}"]').click(); pg.wait_for_timeout(700)
        h = pg.evaluate("document.querySelector('#ov.on') ? document.querySelector('#ov.on').innerText : ''")
        if pg.locator('#ov.on #okBtn').count(): pg.locator('#ov.on #okBtn').click(); pg.wait_for_timeout(300)
        for i in range(140):
            if pg.evaluate('!!__v3.state().done'): break
            pg.evaluate('(d => { const s = __v3.state(), V = window.V3; for (let i = 0; i < s.C; i++) { const c = d ? s.C - 1 - i : i; if (V.canDrop(s, c)) { __v3.drop(c); return; } } })(%s)' % ('true' if da_destra else 'false')); pg.wait_for_timeout(90)
            for _ in range(40):
                if not pg.evaluate('__v3.busy()'): break
                pg.wait_for_timeout(50)
        pg.wait_for_timeout(900); return h
    lv0, ch0 = pg.evaluate('__v3.P().lives'), pg.evaluate('__v3.P().lvl')
    h = gioca(0)
    ok('Prova 1' in h and 'rovi' in h and 'Ho capito' in h, 'la prima prova del blocco 3 spiega i rovi: ' + h.replace('\n', ' | ')[:90])
    t = pg.evaluate("document.querySelector('#ov.on') ? document.querySelector('#ov.on').innerText : ''")
    ok('Prova 1' in t and ('vinta' in t or 'persa' in t) and 'Com\'era?' in t, 'a fine prova: esito e voto ' + t.replace('\n', ' | ')[:80])
    pg.locator('#ov.on [data-o="voto"] button[data-v="facile"]').click(); pg.wait_for_timeout(150)
    r = pg.evaluate("JSON.parse(localStorage.getItem('semeV3.provaV4.3'))")
    ok(r and r['0']['n'] == 1 and r['0']['voto'] == 'facile' and len(r['0']['h']) == 1, 'risultato del blocco 3 salvato a parte ' + json.dumps(r))
    ok(pg.evaluate("localStorage.getItem('semeV3.provaV4.1')") is None and pg.evaluate("localStorage.getItem('semeV3.provaV3')") is None, 'gli altri blocchi e le altre serie non sono toccati')
    ok(pg.evaluate('__v3.P().lives') == lv0 and pg.evaluate('__v3.P().lvl') == ch0, 'niente vite perse e niente progressi')
    pg.locator('#ov.on #againBtn').click(); pg.wait_for_timeout(700)
    ok(pg.locator('#ov.on').count() == 0, 'riprovando, la spiegazione non torna')
    pg.evaluate('__v3.state().moves = 0; __v3.state().done = "lose"')   # non serve finirla: si torna all'elenco dalla pagina
    pg.goto(BASE + 'index.html?fast=1&prova=4'); pg.wait_for_timeout(2000)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove 4 · 201–300' and pg.locator('#ov.on .prB[data-k="0"].w, #ov.on .prB[data-k="0"].l').count() == 1, '?prova=4 riapre il blocco dove eri rimasto, con la prova 1 segnata')
    pg.evaluate("navigator.clipboard.writeText = t => { window.__copiato = t; return Promise.resolve(); }")
    pg.locator('#ov.on #prCopy').click(); pg.wait_for_timeout(300)
    cp = pg.evaluate('window.__copiato || ""')
    ok(cp.startswith('Prove 4 · 201–300') and '1: ' in cp and 'facile' in cp.split('\n')[1] and '10: da giocare' in cp, 'risultati copiati col titolo del blocco: ' + ' / '.join(cp.split('\n')[:2]))
    pg.locator('#ov.on .prSw[data-s="4.1"]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove 4 · 1–100' and pg.locator('#ov.on .prSw[data-s="4.3"].p').count() == 1 and pg.locator('#ov.on .prB.w, #ov.on .prB.l').count() == 0, 'blocco 1: niente giocato; il pulsantino del blocco 3 è segnato come cominciato')
    # le altre serie, e ritorno
    pg.locator('#ov.on .prSw[data-s="3"]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove: versione 3' and pg.locator('#ov.on .prSw[data-s^="4."]').count() == 1 and pg.locator('#ov.on .prSw').count() == 4, 'versione 3: in fondo le altre due serie, la versione 4 e la 5')
    pg.locator('#ov.on .prSw[data-s^="4."]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove 4 · 1–100', 'dalla versione 3 si torna alla versione 4, al blocco di prima')
    # blocco 8: il buio si vede
    pg2 = ctx.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
    pg2.goto(BASE + 'index.html?fast=1&prova=4.8'); pg2.wait_for_timeout(2000)
    ok(pg2.locator('#ov.on h2').inner_text() == 'Prove 4 · 701–800', '?prova=4.8 apre il blocco 8')
    pg2.locator('#ov.on .prB[data-k="0"]').click(); pg2.wait_for_timeout(800)
    ok('buio' in pg2.evaluate("document.querySelector('#ov.on').innerText") and pg2.locator('#darkLay .dkc').count() > 0, 'blocco 8, prova 1: spiega il buio e le caselle al buio ci sono')
    pg2.close()
    # ogni blocco si apre e la sua prima prova parte senza errori
    pg4 = ctx.new_page(); pg4.on('pageerror', lambda e: errs.append(str(e)))
    for b in range(1, 9):
        pg4.goto(BASE + f'index.html?fast=1&prova=4.{b}'); pg4.wait_for_timeout(1500)
        pg4.locator('#ov.on .prB[data-k="9"]').click(); pg4.wait_for_timeout(600)
        ok(pg4.evaluate('__v3.state().goals.length') >= 1 and pg4.evaluate('__v3.check()') == [], f'blocco {b}, prova 10: parte e il disegno è a posto ' + str(pg4.evaluate('__v3.check()')))
    pg4.close()
    # in inglese
    pe = br.new_context(locale='en-US', viewport={'width': 390, 'height': 844}).new_page(); pe.on('pageerror', lambda e: errs.append(str(e)))
    pe.goto(BASE + 'index.html?fast=1&prova=4.3'); pe.wait_for_timeout(2000)
    ok(pe.locator('#ov.on h2').inner_text() == 'Tests 4 · 201–300', 'in inglese: titolo ' + pe.locator('#ov.on h2').inner_text())
    pe.locator('#ov.on .prB[data-k="0"]').click(); pe.wait_for_timeout(800)
    te = pe.evaluate("document.querySelector('#ov.on').innerText")
    ok('Test 1' in te and 'Novità' not in te and 'Got it' in te, 'in inglese: la spiegazione è tradotta ' + te.replace('\n', ' | ')[:80])
    # iPhone piccolo
    pg3 = br.new_context(locale='it-IT', viewport={'width': 320, 'height': 568}).new_page(); pg3.on('pageerror', lambda e: errs.append(str(e)))
    pg3.goto(BASE + 'index.html?fast=1&prova=4'); pg3.wait_for_timeout(1800)
    pg3.locator('#ov.on #nBtn').scroll_into_view_if_needed(); bb = pg3.locator('#ov.on #nBtn').bounding_box()
    ok(bb and bb['y'] + bb['height'] <= 568 + 1 and bb['y'] >= 0, 'iPhone SE: il pulsante Chiudi si raggiunge ' + json.dumps(bb))
    b8 = pg3.locator('#ov.on .prSw[data-s="4.8"]').bounding_box()
    ok(b8 and b8['x'] + b8['width'] <= 320 and b8['width'] >= 24, 'iPhone SE: gli 8 pulsantini dei blocchi stanno in una riga ' + json.dumps(b8))
    ok(not errs, f'nessun errore {errs}')
    print(f'tutte {N} le prove vanno' if not BAD else f'{BAD} prove su {N} NON vanno')
    br.close()
