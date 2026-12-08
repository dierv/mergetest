"""Prove, versione 5 (8/12 notte, l'utente dopo le 80 prove della versione 4: "mischia di piu gli ostacoli! non solo uno a livello, sarebbe
forte anche avere 3 4 5 ostacoli diversi per livello", "proponimene solo altri 10 misti di test, indicami quali sarebbero facili, normali
e difficili"): ?prova=5 apre le 10 prove miste; ogni tabellone ha da 3 a 5 ostacoli diversi; la classe la danno le mosse rispetto alla
stima (facile × 1,50, normale × 1,08, difficile × 0,85), mai mosse esatte. Le altre serie restano, ognuna coi suoi risultati.
Uso: python3 v3/test/test_prova_v5.py"""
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
dati = json.load(open(os.path.join(ROOT, 'v3', 'tools', 'prova5_dati.json'), encoding='utf-8'))
cl = [d['classe'] for d in dati]
ok(len(dati) == 10 and sorted(cl) == ['difficile'] * 3 + ['facile'] * 3 + ['normale'] * 4, 'dati: 10 prove, 3 facili, 4 normali, 3 difficili ' + str(cl))
ok(cl[0] != 'difficile' and all(a != b for a, b in zip(cl, cl[1:])), 'dati: non si comincia da un difficile, mai due della stessa classe di fila')
ok(all(3 <= d['tipi'] <= 5 for d in dati), 'dati: da 3 a 5 ostacoli diversi in ogni prova ' + str([d['tipi'] for d in dati]))
ok(sum(d['tipi'] >= 4 for d in dati) >= 4 and sum(d['tipi'] == 5 for d in dati) >= 1, 'dati: almeno 4 prove con 4 o 5 ostacoli, almeno una con 5')
ok(all(1.42 <= d['rapporto'] <= 1.58 for d in dati if d['classe'] == 'facile') and all(1.02 <= d['rapporto'] <= 1.14 for d in dati if d['classe'] == 'normale') and all(0.8 <= d['rapporto'] <= 0.9 for d in dati if d['classe'] == 'difficile'),
   'dati: mosse = stima × 1,50 (facile), × 1,08 (normale), × 0,85 (difficile) ' + str([(d['classe'][0], d['rapporto']) for d in dati]))
MARG = {'difficile': (4, 0.22), 'normale': (5, 0.30), 'facile': (6, 0.40)}
ok(all(d['par'] + max(MARG[d['classe']][0], MARG[d['classe']][1] * d['mosse']) <= d['mosse'] + 0.999 for d in dati), 'dati: mai mosse esatte (sopra il minimo possibile resta il 22%, 30%, 40% delle mosse)')
ok(all(d['vinceUtente'] >= 88 for d in dati if d['classe'] == 'facile') and all(50 <= d['vinceUtente'] <= 75 for d in dati if d['classe'] == 'normale') and all(15 <= d['vinceUtente'] <= 35 for d in dati if d['classe'] == 'difficile'),
   'dati: al primo colpo vince quasi sempre i facili, 5–7 volte su 10 i normali, 1–3 su 10 i difficili ' + str([d['vinceUtente'] for d in dati]))
ok(sorted(set(d['blocco'] for d in dati)) == [4, 5, 6, 7, 8] and all(sum(d['blocco'] == b for d in dati) == 2 for b in (4, 5, 6, 7, 8)), 'dati: due prove per ognuno dei blocchi 4–8')
tutti = ''.join(d['ostacoli'] for d in dati)
ok(all(k in tutti for k in 'bvzmfrsxywl'), 'dati: nelle 10 prove ci sono tutti gli ostacoli ' + ''.join(sorted(set(tutti))))
ok(sum('l' in d['ostacoli'] for d in dati) <= 2, 'dati: le lanterne (stima meno sicura) al massimo in 2 prove')
# i livelli pubblicati: ostacoli, controlli, niente coppie pronte, inizio solido
js = """
global.window = {}; require('./v3/prova_v5.js');
const P4 = require('./v3/tools/prova4.js'), G = require('./v3/tools/genera.js');
console.log(JSON.stringify(window.V3_PROVA_V5.map(L => ({ fam: P4.famiglie(L), no: P4.controlli4(L, L.sec - 2).no, coppie: G.hasPairs(L), solido: G.solidStart(L), mosse: L.moves, sec: L.sec, buio: !!L.dark, ob: L.goals.length }))));
"""
chk = json.loads(subprocess.run(['node', '-e', js], cwd=ROOT, capture_output=True, text=True).stdout)
ok(len(chk) == 10 and all(not c['no'] and not c['coppie'] and c['solido'] for c in chk), 'ogni prova passa i controlli ' + json.dumps([c['no'] for c in chk if c['no']], ensure_ascii=False))
ok([c['mosse'] for c in chk] == [d['mosse'] for d in dati] and [c['fam'] for c in chk] == [d['ostacoli'] for d in dati] and [c['sec'] - 1 for c in chk] == [d['blocco'] for d in dati], 'mosse, ostacoli e blocco pubblicati sono quelli dei dati')
ok(all(len(c['fam'].replace('D', '')) >= 3 for c in chk), 'almeno 3 ostacoli diversi su ogni tabellone pubblicato ' + str([c['fam'] for c in chk]))
ok(all(c['buio'] == ('l' in c['fam']) for c in chk) and all(1 <= c['ob'] <= 3 for c in chk), 'il buio solo con le lanterne; da 1 a 3 obiettivi')
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + 'index.html?fast=1&prova=5'); pg.wait_for_timeout(2000)
    ok(pg.locator('#ov.on .prB').count() == 10 and pg.locator('#ov.on h2').inner_text() == 'Prove 5 · miste', '?prova=5: elenco delle 10 prove miste')
    ok(pg.locator('#ov.on p.chP').first.is_hidden(), 'niente spiegazione lunga in cima')
    ok(pg.locator('#ov.on .prSw').count() == 4 and all(pg.locator(f'#ov.on .prSw[data-s="{s}"]').count() == 1 for s in ('n', 'r', '3')) and pg.locator('#ov.on .prSw[data-s^="4."]').count() == 1 and pg.locator('#ov.on .prSw[data-s="5"]').count() == 0,
       'in fondo i pulsantini delle altre serie (Serie, Regole, V3, V4), non il suo')
    def gioca(k, da_destra=False):
        pg.locator(f'#ov.on .prB[data-k="{k}"]').click(); pg.wait_for_timeout(500)
        for i in range(140):
            if pg.evaluate('!!__v3.state().done'): break
            pg.evaluate('(d => { const s = __v3.state(), V = window.V3; const cs = [...Array(s.C).keys()]; if (d) cs.reverse(); for (const c of cs) if (V.canDrop(s, c)) { __v3.drop(c); return; } })(%s)' % ('true' if da_destra else 'false')); pg.wait_for_timeout(90)
            for _ in range(30):
                if not pg.evaluate('__v3.busy()'): break
                pg.wait_for_timeout(50)
        pg.wait_for_timeout(900)
    lv0, ch0 = pg.evaluate('__v3.P().lives'), pg.evaluate('__v3.P().lvl')
    pg.locator('#ov.on .prB[data-k="0"]').click(); pg.wait_for_timeout(600)
    ok(pg.evaluate('__v3.state().moves') == dati[0]['mosse'] and pg.locator('#lvName').inner_text() == 'Prova 1' and pg.locator('#ov.on').count() == 0, 'la prova 1 parte con le sue mosse, senza spiegazioni')
    pg.goto(BASE + 'index.html?fast=1&prova=5'); pg.wait_for_timeout(1800)   # lasciata a metà: non conta
    gioca(0)
    t = pg.evaluate("document.querySelector('#ov.on') ? document.querySelector('#ov.on').innerText : ''")
    ok('Prova 1' in t and ('vinta' in t or 'persa' in t) and 'Ti è piaciuta?' in t, 'a fine prova: esito, voto e «ti è piaciuta?» ' + t.replace('\n', ' | ')[:120])
    pg.locator('#ov.on [data-o="voto"] button[data-v="giusta"]').click(); pg.wait_for_timeout(150)
    pg.locator('#ov.on [data-o="piace"] button[data-v="1"]').click(); pg.wait_for_timeout(150)
    r = pg.evaluate("JSON.parse(localStorage.getItem('semeV3.provaV5'))")
    ok(r and r['0']['n'] == 1 and r['0']['voto'] == 'giusta' and r['0']['piace'] == 1 and len(r['0']['h']) == 1, 'risultato, voto, pollice e tentativo salvati ' + json.dumps(r))
    ok(pg.evaluate('__v3.P().lives') == lv0 and pg.evaluate('__v3.P().lvl') == ch0, 'niente vite perse e niente progressi')
    ok(all(pg.evaluate(f"localStorage.getItem('{k}')") is None for k in ('semeV3.provaR', 'semeV3.provaV3', 'semeV3.provaV4.1')), 'le altre serie non sono toccate')
    pg.locator('#ov.on #nBtn').click(); pg.wait_for_timeout(600)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove 5 · miste' and pg.locator('#ov.on .prB[data-k="0"].w, #ov.on .prB[data-k="0"].l').count() == 1, 'di nuovo l\'elenco, con la prova 1 segnata')
    pg.evaluate("navigator.clipboard.writeText = t => { window.__copiato = t; return Promise.resolve(); }")
    pg.locator('#ov.on #prCopy').click(); pg.wait_for_timeout(300)
    cp = pg.evaluate('window.__copiato || ""')
    ok(cp.startswith('Prove 5 · miste\n1: ') and 'giusta' in cp.split('\n')[1] and '👍' in cp.split('\n')[1] and '[' in cp.split('\n')[1] and '10: da giocare' in cp, 'risultati copiati: ' + cp.split('\n')[1])
    # una prova col buio e le lanterne parte e si gioca
    kb = next((i for i, c in enumerate(chk) if c['buio']), None)
    if kb is not None:
        gioca(kb, True)
        r = pg.evaluate("JSON.parse(localStorage.getItem('semeV3.provaV5'))")
        ok(str(kb) in r and r[str(kb)]['n'] == 1, f'la prova {kb + 1} (lanterne e buio) si gioca fino in fondo')
        pg.locator('#ov.on #nBtn').click(); pg.wait_for_timeout(600)
    # dalle altre serie si arriva qui, e si torna
    pg.locator('#ov.on .prSw[data-s="3"]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove: versione 3' and pg.locator('#ov.on .prSw[data-s="5"]').count() == 1 and pg.locator('#ov.on .prSw[data-s="5"]').inner_text() == 'V5', 'versione 3: in fondo c\'è il pulsantino V5')
    pg.locator('#ov.on .prSw[data-s^="4."]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text().startswith('Prove 4 · ') and pg.locator('#ov.on .prSw[data-s="5"]').count() == 1, 'versione 4: in fondo c\'è il pulsantino V5')
    pg.locator('#ov.on .prSw[data-s="5"]').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#ov.on h2').inner_text() == 'Prove 5 · miste' and pg.locator('#ov.on .prB.w, #ov.on .prB.l').count() >= 1, 'pulsantino V5: di nuovo le miste, coi loro risultati')
    # le altre serie si aprono ancora dai loro indirizzi
    for q, tit in (('prova', 'Prove di difficoltà'), ('prova=regole', 'Prove: regole nuove'), ('prova=3', 'Prove: versione 3'), ('prova=4.2', 'Prove 4 · 101–200')):
        pg2 = ctx.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
        pg2.goto(BASE + 'index.html?fast=1&' + q); pg2.wait_for_timeout(1800)
        ok(tit in pg2.locator('#ov.on h2').inner_text(), '?' + q + ' apre ancora la sua serie'); pg2.close()
    # inglese
    pge = br.new_context(locale='en-US', viewport={'width': 390, 'height': 844}).new_page(); pge.on('pageerror', lambda e: errs.append(str(e)))
    pge.goto(BASE + 'index.html?fast=1&prova=5'); pge.wait_for_timeout(1800)
    ok(pge.locator('#ov.on h2').inner_text() == 'Tests 5 · mixed', 'in inglese: «Tests 5 · mixed» ' + pge.locator('#ov.on h2').inner_text())
    # iPhone piccolo: l'elenco si vede tutto
    pg3 = br.new_context(locale='it-IT', viewport={'width': 320, 'height': 568}).new_page(); pg3.on('pageerror', lambda e: errs.append(str(e)))
    pg3.goto(BASE + 'index.html?fast=1&prova=5'); pg3.wait_for_timeout(1800)
    pg3.locator('#ov.on #nBtn').scroll_into_view_if_needed(); bb = pg3.locator('#ov.on #nBtn').bounding_box()
    ok(bb and bb['y'] + bb['height'] <= 568 + 1 and bb['y'] >= 0, 'iPhone SE: il pulsante Chiudi si raggiunge ' + json.dumps(bb))
    sw = pg3.locator('#ov.on .prSw').evaluate_all('els => els.map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right, e.scrollWidth <= e.clientWidth + 1]; })')
    ok(all(a >= 0 and b <= 320 and f for a, b, f in sw), 'iPhone SE: i quattro pulsantini stanno nella riga, col testo intero ' + json.dumps(sw))
    ok(not errs, f'nessun errore {errs}')
    print(f'tutte {N} le prove vanno' if not BAD else f'{BAD} prove su {N} NON vanno')
    br.close()
