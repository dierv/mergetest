"""Prove della pagina della prova V3 (Playwright, misure di telefoni e iPad).
Uso: python3 v3/test/test_pagina.py [cartella_foto]
Serve la cartella principale del repo (la pagina usa ../v2/ per disegni e suoni)."""
import functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else '/tmp/v3shots'
os.makedirs(SHOTS, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/v3/'

N = BAD = 0


def ok(c, msg):
    global N, BAD
    N += 1
    if not c:
        BAD += 1
        print('NO  ', msg)


SIZES = [(320, 568, 'se1'), (375, 667, 'iphone8'), (390, 844, 'iphone14'), (430, 932, 'promax'), (768, 1024, 'ipad'), (1280, 800, 'pc')]

GREEDY = """() => {
  const s = __v3.state(), V = window.V3; let best = -1, bv = -1e9;
  for (let c = 0; c < s.C; c++) { if (!V.canDrop(s, c)) continue; const t = V.clone(s); const r = V.place(t, c, s.cur);
    let v = r.steps.filter(x => x.t === 'merge').length * 10 + t.goals.reduce((a, g) => a + g.got, 0) * 100 - (s.R - V.landRow(t, c)) + Math.random();
    if (v > bv) { bv = v; best = c; } }
  return best; }"""


def idle(pg):
    pg.wait_for_function('() => !__v3.busy()', timeout=20000)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for (w, h, name) in SIZES:
        mobile = w < 1000
        ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE + '?fast=1&seed=7')
        pg.wait_for_selector('.lv')
        ok(pg.locator('.lv').count() == 12, f'{name}: 12 livelli')
        pg.wait_for_timeout(300)
        pg.screenshot(path=f'{SHOTS}/{name}_1_livelli.png')

        # livello 1 dal suo bottone, con la scritta della prima volta
        pg.locator('.lv[data-i="0"]').click(force=True)
        pg.wait_for_selector('#ov.on')
        ok('Tocca una colonna' in pg.evaluate('__v3.ov()'), f'{name}: spiegazione del livello 1')
        pg.wait_for_timeout(250)
        pg.screenshot(path=f'{SHOTS}/{name}_2_spiegazione.png')
        pg.locator('#okBtn').click()

        # tutto dentro lo schermo
        box = pg.evaluate("""() => { const r = e => document.getElementById(e).getBoundingClientRect();
          const st = r('stage'), f = r('foot'), hud = r('hud'), fr = r('frame');
          return { st: [st.left, st.top, st.right, st.bottom], f: [f.left, f.top, f.right, f.bottom], hud: [hud.left, hud.top, hud.right, hud.bottom], fr: [fr.left, fr.top, fr.right, fr.bottom],
                   cs: parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--cs')), W: innerWidth, H: innerHeight }; }""")
        ok(box['fr'][0] >= 0 and box['fr'][2] <= box['W'] and box['f'][3] <= box['H'] and box['hud'][1] >= 0, f'{name}: tabellone, obiettivi e prossimo dentro lo schermo {box}')
        ok(box['hud'][3] <= box['st'][1] + 1 and box['st'][3] <= box['f'][1] + 1, f'{name}: niente si sovrappone {box}')
        ok(box['cs'] >= 44 or w < 360, f'{name}: caselle abbastanza grandi ({box["cs"]})')
        # le caselle disegnate combaciano con i pezzi
        cell = pg.evaluate("() => { const d = document.querySelectorAll('#cells div'); const a = d[34].getBoundingClientRect(), st = document.getElementById('stage').getBoundingClientRect(); return [a.left - st.left, a.top - st.top, a.width]; }")
        cs = box['cs']
        ok(abs(cell[0] - (4 * cs + 1)) < 1.5 and abs(cell[1] - (7 * cs + 1)) < 1.5, f'{name}: ultima casella al posto giusto {cell} cs={cs}')
        pg.screenshot(path=f'{SHOTS}/{name}_3_inizio.png')

        # tocco vero sulla colonna 3
        x = box['st'][0] + 3.5 * cs
        y = box['st'][1] + 4 * cs
        before = pg.evaluate('__v3.state().used')
        if mobile:
            pg.touchscreen.tap(x, y)
        else:
            pg.mouse.click(x, y)
        idle(pg)
        ok(pg.evaluate('__v3.state().used') == before + 1, f'{name}: un tocco = una mossa')
        col3 = pg.evaluate('(() => { const s = __v3.state(); for (let r = 0; r < s.R; r++) if (s.grid[r * s.C + 3]) return true; return false; })()')
        ok(col3, f'{name}: il pezzo è caduto nella colonna toccata')
        ok(pg.evaluate('__v3.check()') == [], f'{name}: disegno = stato dopo il tocco {pg.evaluate("__v3.check()")}')

        # trascinare: premo sulla colonna 0 e lascio sulla colonna 4
        if not mobile:
            used = pg.evaluate('__v3.state().used')
            pg.mouse.move(box['st'][0] + .5 * cs, y)
            pg.mouse.down()
            pg.mouse.move(box['st'][0] + 2.5 * cs, y, steps=4)
            ghost = pg.evaluate("getComputedStyle(document.querySelector('.piece.ghost')).display")
            ok(ghost == 'block', f'{name}: mentre si mira si vede dove cadrà')
            pg.mouse.move(box['st'][0] + 4.5 * cs, y, steps=4)
            pg.mouse.up()
            idle(pg)
            ok(pg.evaluate('__v3.state().used') == used + 1, f'{name}: trascinando si lascia dove si vuole')
            ok(pg.evaluate('(() => { const s = __v3.state(); for (let r = 0; r < s.R; r++) if (s.grid[r * s.C + 4]) return true; return false; })()'), f'{name}: lasciato nella colonna 4')

        # si gioca fino alla fine, controllando il disegno a ogni mossa; se si perde, «Riprova»
        for tentativo in range(8):
            k = 0
            while not pg.evaluate('!!__v3.state().done') and k < 40:
                c = pg.evaluate(GREEDY)
                pg.evaluate(f'__v3.drop({c})')
                idle(pg)
                bad = pg.evaluate('__v3.check()')
                ok(bad == [], f'{name}: disegno = stato alla mossa {k}: {bad}')
                if k == 2 and tentativo == 0:
                    pg.screenshot(path=f'{SHOTS}/{name}_4_partita.png')
                k += 1
            done = pg.evaluate('__v3.state().done')
            pg.wait_for_selector('#ov.on')
            if done == 'win':
                break
            ok('Riprova' in pg.evaluate('__v3.ov()'), f'{name}: si può riprovare')
            pg.locator('#againBtn').click()
            ok(pg.evaluate('__v3.ov()') == '' and pg.evaluate('__v3.state().used') == 0, f'{name}: «Riprova» riparte senza spiegazione')
        pg.wait_for_timeout(400)
        pg.screenshot(path=f'{SHOTS}/{name}_5_fine.png')
        if done == 'win':
            ok('Livello superato' in pg.evaluate('__v3.ov()'), f'{name}: finestra della vittoria')
            ok(pg.evaluate('__v3.P().won[0]') == 1, f'{name}: livello 1 salvato')
            pg.locator('#nxBtn').click()
            pg.wait_for_selector('#ov.on')
            ok('due' in pg.evaluate('__v3.ov()'), f'{name}: «Avanti» apre il livello 2 con la sua spiegazione')
            pg.locator('#okBtn').click()
        else:
            ok(False, f'{name}: il giocatore semplice non ha vinto il livello 1 ({done})')

        # sconfitta per le mosse e +5 mosse (livello 6, mosse tolte a mano)
        pg.evaluate('__v3.start(5)')
        if pg.locator('#okBtn').count():
            pg.locator('#okBtn').click()
        pg.evaluate('__v3.state().moves = 2')
        for _ in range(2):
            pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
            idle(pg)
        pg.wait_for_selector('#ov.on')
        pg.wait_for_timeout(400)
        t = pg.evaluate('__v3.ov()')
        ok('Mosse finite' in t and '+5 mosse' in t and 'Ti mancava' in t, f'{name}: finestra della sconfitta: {t}')
        pg.screenshot(path=f'{SHOTS}/{name}_6_perso.png')
        pg.locator('#moreBtn').click()
        ok(pg.evaluate('__v3.state().moves') == 5 and not pg.evaluate('__v3.state().done') and pg.evaluate('__v3.ov()') == '', f'{name}: +5 mosse e si continua')
        ok(pg.evaluate("document.getElementById('movesBox').classList.contains('low')"), f'{name}: mosse in rosso sotto le 6')

        # tabellone pieno
        pg.evaluate('__v3.start(8)')
        if pg.locator('#okBtn').count():
            pg.locator('#okBtn').click()
        pg.evaluate('__v3.state().moves = 999')
        k = 0
        while not pg.evaluate('!!__v3.state().done') and k < 200:
            pg.evaluate('(() => { const s = __v3.state(); for (let c = 0; c < s.C; c++) if (window.V3.canDrop(s, c)) { __v3.drop(c); return; } })()')
            idle(pg)
            k += 1
        done = pg.evaluate('__v3.state().done')
        ok(pg.evaluate('__v3.check()') == [], f'{name}: disegno = stato a tabellone pieno')
        if done == 'full':
            pg.wait_for_selector('#ov.on')
            ok('più posto' in pg.evaluate('__v3.ov()'), f'{name}: finestra del tabellone pieno')
            pg.wait_for_timeout(300)
            pg.screenshot(path=f'{SHOTS}/{name}_7_pieno.png')
        # torna ai livelli
        pg.evaluate('__v3.map()')
        ok(pg.locator('#map.on').count() == 1, f'{name}: si torna ai livelli')
        ok(not errs, f'{name}: nessun errore in console: {errs}')
        ctx.close()

    # una partita a velocità vera (animazioni intere) per vedere che non si incastra
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?seed=11')
    pg.wait_for_selector('.lv')
    pg.evaluate('__v3.start(4)')
    if pg.locator('#okBtn').count():
        pg.locator('#okBtn').click()
    shots = 0
    for k in range(10):
        if pg.evaluate('!!__v3.state().done'):
            break
        pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
        if k in (3, 6):
            pg.wait_for_timeout(160)
            pg.screenshot(path=f'{SHOTS}/vera_{k}_durante.png')
        idle(pg)
        ok(pg.evaluate('__v3.check()') == [], f'velocità vera: disegno = stato alla mossa {k}')
    ok(not errs, f'velocità vera: nessun errore {errs}')
    ctx.close()
    br.close()

srv.shutdown()
print(f'{BAD} su {N} NON vanno' if BAD else f'tutte {N} le prove vanno')
sys.exit(1 if BAD else 0)
