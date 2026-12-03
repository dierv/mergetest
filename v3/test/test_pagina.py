"""Prove della pagina V3 (Playwright): mappa, livelli, vite, poteri, Serra, missioni e sezioni.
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


GREEDY = """() => {
  const s = __v3.state(), V = window.V3; let best = -1, bv = -1e9;
  for (let c = 0; c < s.C; c++) { if (!V.canDrop(s, c)) continue; const t = V.clone(s); const r = V.place(t, c, s.cur);
    let v = r.steps.filter(x => x.t === 'merge').length * 10 + t.goals.reduce((a, g) => a + g.got, 0) * 100 - (s.R - V.landRow(t, c)) + Math.random();
    if (v > bv) { bv = v; best = c; } }
  return best; }"""
SOLVE_SERRA = """() => {
  const g = __v3.serra.get(), S = window.SERRA;
  for (let i = 0; i < 30; i++) for (let j = 0; j < 30; j++) if (S.plan(g, i, j) === 'free') { __v3.serra.move(i, j); return 'free'; }
  let best = null;
  for (let i = 0; i < 30; i++) { const x = g.grid[i]; if (!x || !x.g) continue; for (let j = i + 1; j < 30; j++) { const y = g.grid[j]; if (y && y.g === x.g && (!best || x.g > best[2])) best = [i, j, x.g]; } }
  if (best) { __v3.serra.move(best[0], best[1]); return 'merge'; }
  for (let i = 0; i < 30; i++) { const x = g.grid[i]; if (x && x.rw) { __v3.serra.cash(i); return 'cash'; } }
  __v3.serra.tap(); return 'tap'; }"""


def idle(pg):
    pg.wait_for_function('() => !__v3.busy()', timeout=20000)


def close_ov(pg, btn='#okBtn'):
    if pg.locator('#ov.on ' + btn).count():
        pg.locator('#ov.on ' + btn).click()


def P(pg, expr):
    return pg.evaluate('(() => { const P = __v3.P(); return ' + expr + '; })()')


def map_pixels(pg, box, keep=None):
    """luminosità media della mappa nel riquadro; con keep salva i pixel e, alla volta dopo, dà la differenza media"""
    return pg.evaluate("""([b, keep]) => { const cv = document.getElementById('mapCv'), k = cv.width / 1024, ctx = cv.getContext('2d');
      const d = ctx.getImageData(Math.round(b[0] * k), Math.round(b[1] * k), Math.max(1, Math.round((b[2] - b[0]) * k)), Math.max(1, Math.round((b[3] - b[1]) * k))).data;
      if (keep === 'save') { window.__snap = Array.from(d); return 0; }
      if (keep === 'diff') { let s = 0; for (let i = 0; i < d.length; i++) s += Math.abs(d[i] - window.__snap[i]); return s / d.length; }
      let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s / (d.length / 4); }""", [box, keep])


def play_level(pg, name, tries=10):
    """gioca il livello aperto col giocatore semplice; se perde rinuncia e riprova"""
    for t in range(tries):
        k = 0
        while not pg.evaluate('!!__v3.state().done') and k < 60:
            pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
            idle(pg)
            bad = pg.evaluate('__v3.check()')
            ok(bad == [], f'{name}: disegno = stato: {bad}')
            k += 1
        pg.wait_for_selector('#ov.on')
        if pg.evaluate('__v3.state().done') == 'win':
            return True
        pg.locator('#giveBtn').click()
        pg.wait_for_selector('#ov.on #homeBtn')
        if pg.locator('#againBtn').count():
            pg.locator('#againBtn').click()
            close_ov(pg)
        else:
            return False
    return False


with sync_playwright() as pw:
    br = pw.chromium.launch()
    # ---------- percorso intero su un telefono ----------
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?fast=1&seed=7')
    pg.wait_for_selector('#home.on')
    pg.wait_for_timeout(600)
    txt = lambda i: pg.locator('#' + i).inner_text()
    ok(txt('livesN') == '5' and txt('coinsN') == '100' and txt('starsN') == '0' and pg.locator('#carN').count() == 0, 'barra: 5 vite, 100 monete, 0 stelle, niente cariche')
    ok(pg.evaluate('__v3.playBtn()').startswith('Livello 1'), 'pulsante «Livello 1»')
    ok(pg.locator('.mc').count() == 3, '3 missioni della sezione')
    ok(map_pixels(pg, [0, 1100, 1024, 1536]) > 30, 'la mappa è disegnata')
    ok(pg.locator('#mapBox .need').count() == 1, 'un fumetto sulla mappa')
    pg.screenshot(path=f'{SHOTS}/a1_mappa.png')

    # livello 1 dal pulsante
    pg.locator('#playBtn').click()
    pg.wait_for_selector('#game.on')
    pg.wait_for_selector('#ov.on')
    ok('Tocca una colonna' in pg.evaluate('__v3.ov()'), 'spiegazione del livello 1')
    close_ov(pg)
    pg.screenshot(path=f'{SHOTS}/a2_livello.png')
    ok(pg.locator('.pw.lock').count() == 3, 'poteri ancora chiusi al livello 1')
    won = play_level(pg, 'livello 1')
    ok(won, 'livello 1 vinto (anche riprovando)')
    pg.wait_for_timeout(300)
    pg.screenshot(path=f'{SHOTS}/a3_vinto.png')
    ok('Livello superato' in pg.evaluate('__v3.ov()'), 'finestra della vittoria')
    pg.locator('#okBtn').click()
    pg.wait_for_selector('#home.on')
    ok(P(pg, 'P.stars') == 1 and P(pg, 'P.lvl') == 1 and P(pg, 'P.coins') > 100, 'stella e monete dopo la vittoria')
    ok(pg.evaluate('__v3.playBtn()').startswith('Livello 2'), 'pulsante «Livello 2»')

    # missioni 1 e 2 con le stelle (livelli 2-12 saltati a mano)
    pg.evaluate('(() => { const P = __v3.P(); P.lvl = 12; P.stars = 12; __v3.save(); __v3.home(); })()')
    pg.wait_for_timeout(400)
    ok(pg.locator('.mc.ready').count() == 1, 'missione 1 pronta con 12 stelle')
    ok('prima finisci' in pg.evaluate('__v3.playBtn()'), 'livello 13 chiuso finché la sezione non è finita')
    map_pixels(pg, [445, 1106, 839, 1212], 'save')
    pg.locator('.mc.ready').click(force=True)
    pg.wait_for_timeout(200)
    idle(pg)
    pg.wait_for_timeout(300)
    ok(P(pg, 'P.mis[0]') and P(pg, 'P.stars') == 7, 'missione 1 fatta, 5 stelle spese')
    diff = map_pixels(pg, [445, 1106, 839, 1212], 'diff')
    ok(diff > 3, f'la mappa cambia dove c\'è la missione (differenza media {diff:.1f})')
    pg.locator('.mc.ready').click(force=True)
    pg.wait_for_timeout(200)
    idle(pg)
    pg.wait_for_timeout(300)
    ok(P(pg, 'P.mis[1]') and P(pg, 'P.stars') == 0, 'missione 2 fatta, 7 stelle spese')
    pg.locator('.mc[data-k="2"]').click()
    ok('Serra' in pg.locator('#toast').inner_text(), 'missione 3: dice di andare nella Serra')
    pg.screenshot(path=f'{SHOTS}/a4_missioni.png')

    # la Serra
    pg.locator('#serraBtn').click()
    pg.wait_for_selector('#serraScr.on')
    pg.wait_for_timeout(300)
    pg.screenshot(path=f'{SHOTS}/a5_serra.png')
    ok(pg.locator('#sboard .scl').count() == 30, 'Serra: 30 caselle')
    ok(pg.locator('#sboard .scl.fitto').count() + pg.locator('#sboard .scl.rado').count() > 4, 'Serra: c\'è il cespuglio')
    n0 = pg.evaluate('__v3.serra.get().grid.filter(x => x && x.g === 1).length')
    pg.locator('#genBtn').click()
    ok(pg.evaluate('__v3.serra.get().grid.filter(x => x && x.g === 1).length') == n0 + 1, 'il pulsante (gratis) mette un Seme')
    for _ in range(40):
        pg.evaluate('window.SERRA.tap(__v3.serra.get())')
    ok(pg.evaluate('__v3.serra.get().grid.filter(x => x && x.rw && x.id > 900).length') == 0, 'dal pulsante non escono premi')
    pg.evaluate("(() => { const g = __v3.serra.get(); g.grid.forEach((x, i) => { if (x && x.g === 1 && i > 14) g.grid[i] = null; }); })()")
    # un premio da incassare (messo a mano): 2 cuori
    lives0 = P(pg, 'P.lives')
    pg.evaluate("(() => { const g = __v3.serra.get(); const i = g.grid.findIndex(x => !x); g.grid[i] = { id: 999, rw: 'C', t: 2 }; __v3.serra.cash(i); })()")
    ok(P(pg, 'P.lives') == lives0 + 2, 'cuori da 2 incassati: +2 vite')
    steps = 0
    while not pg.locator('#ov.on').count() and steps < 300:
        pg.evaluate(SOLVE_SERRA)
        steps += 1
    pg.wait_for_selector('#ov.on')
    pg.wait_for_timeout(300)
    ok('Hai scoperto la Pianta fiorita' in pg.evaluate('__v3.ov()'), 'Serra: obiettivo fatto: ' + pg.evaluate('__v3.ov()'))
    pg.screenshot(path=f'{SHOTS}/a6_serra_fatta.png')
    pg.locator('#okBtn').click()
    pg.wait_for_selector('#home.on')
    pg.wait_for_timeout(300)
    ok(pg.locator('.mc.ready').count() == 1, 'missione 3 pronta dopo la Serra')
    pg.locator('.mc.ready').click(force=True)
    pg.wait_for_selector('#ov.on #okBtn', timeout=20000)
    ok('sezione completata' in pg.evaluate('__v3.ov()'), 'sezione completata: ' + pg.evaluate('__v3.ov()'))
    pg.screenshot(path=f'{SHOTS}/a7_sezione.png')
    pg.locator('#okBtn').click()
    pg.wait_for_timeout(400)
    ok('Il vialetto' in txt('secName') and pg.evaluate('__v3.playBtn()').startswith('Livello 13'), 'sezione 2 aperta, livello 13')
    ok(txt('livesN') == '∞', 'vite infinite dopo la sezione')
    pg.screenshot(path=f'{SHOTS}/a8_sezione2.png')

    # poteri
    pg.evaluate('__v3.start(3)')
    pg.wait_for_selector('#ov.on')
    ok('Martello' in pg.evaluate('__v3.ov()'), 'nuovo potere al livello 4: Martello')
    pg.screenshot(path=f'{SHOTS}/a9_potere.png')
    close_ov(pg)
    ok(P(pg, 'P.pw.hammer') == 2, '2 Martelli in regalo')
    cell = pg.evaluate("(() => { const s = __v3.state(); const i = s.grid.findIndex(x => x && x.bush); return [Math.floor(i / s.C), i % s.C]; })()")
    pg.evaluate("__v3.power.pick('hammer')")
    ok(pg.locator('.pw.on').count() == 1 and pg.locator('#pwHint').is_visible(), 'Martello pronto, con la scritta')
    pg.screenshot(path=f'{SHOTS}/a10_martello.png')
    pg.evaluate(f'__v3.power.at({cell[0]}, {cell[1]})')
    idle(pg)
    ok(pg.evaluate(f'(() => {{ const s = __v3.state(); const x = s.grid[{cell[0]} * s.C + {cell[1]}]; return !x || !x.bush; }})()'), 'il Martello toglie il cespuglio')
    ok(P(pg, 'P.pw.hammer') == 1 and pg.evaluate('__v3.check()') == [], 'Martello usato, disegno a posto')
    # comprare un potere
    pg.evaluate('__v3.P().pw.hammer = 0')
    pg.evaluate("__v3.power.pick('hammer')")
    pg.wait_for_selector('#ov.on #buyBtn')
    c0 = P(pg, 'P.coins')
    pg.locator('#buyBtn').click()
    ok(P(pg, 'P.coins') == c0 - 50 and P(pg, 'P.pw.hammer') == 1, 'Martello comprato per 50 monete')
    pg.evaluate('__v3.start(7)')
    pg.wait_for_selector('#ov.on')
    ok('Scopa' in pg.evaluate('__v3.ov()'), 'nuovo potere al livello 8: Scopa')
    close_ov(pg)
    close_ov(pg)
    pg.evaluate("__v3.power.pick('broom')")
    pg.evaluate('__v3.power.at(6, 0)')
    idle(pg)
    ok(P(pg, 'P.pw.broom') == 1 and pg.evaluate('__v3.check()') == [], 'Scopa usata sulla riga in basso')
    pg.evaluate('__v3.start(13)')
    pg.wait_for_selector('#ov.on')
    ok('Jolly' in pg.evaluate('__v3.ov()'), 'nuovo potere al livello 14: Jolly')
    close_ov(pg)
    close_ov(pg)
    pg.evaluate("__v3.power.pick('jolly')")
    ok(pg.evaluate('__v3.state().jolly') and 'jolly' in pg.evaluate("document.querySelector('.piece.aim img').src"), 'Jolly in mano')
    pg.screenshot(path=f'{SHOTS}/a11_jolly.png')
    pg.evaluate('__v3.drop(0)')
    idle(pg)
    ok(not pg.evaluate('__v3.state().jolly') and pg.evaluate('__v3.check()') == [], 'Jolly lasciato')

    # +5 mosse a monete, poi si perde una vita (finite le vite infinite)
    pg.evaluate('__v3.time(31 * 60e3)')
    pg.evaluate('__v3.start(12)')
    close_ov(pg)
    pg.evaluate('__v3.state().moves = 1')
    pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
    idle(pg)
    pg.wait_for_selector('#ov.on')
    if pg.evaluate('__v3.state().done') == 'moves':
        c0 = P(pg, 'P.coins')
        ok('+5 mosse' in pg.evaluate('__v3.ov()'), '+5 mosse a monete')
        pg.screenshot(path=f'{SHOTS}/a12_perso.png')
        pg.locator('#moreBtn').click()
        ok(P(pg, 'P.coins') == c0 - 40 and pg.evaluate('__v3.state().moves') == 5, '+5 mosse per 40 monete')
        pg.evaluate('__v3.state().moves = 1')
        pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
        idle(pg)
        pg.wait_for_selector('#ov.on')
    if pg.evaluate('__v3.state().done') == 'moves':
        l0 = P(pg, 'P.lives')
        pg.locator('#giveBtn').click()
        ok(P(pg, 'P.lives') == l0 - 1, 'rinunciare costa una vita')
        pg.locator('#homeBtn').click()
        pg.evaluate('__v3.time(30 * 60e3 + 2000)')
        ok(P(pg, 'P.lives') == (l0 if l0 <= 5 else l0 - 1), 'la vita torna dopo 30 minuti (fino a 5)')
    # vite finite
    pg.evaluate('(() => { const P = __v3.P(); P.lives = 0; P.livesAt = __v3.now(); __v3.home(); })()')
    pg.evaluate('__v3.time(0)')
    pg.wait_for_timeout(1200)
    ok('Vite finite' in pg.evaluate('__v3.playBtn()'), 'pulsante «Vite finite»: ' + pg.evaluate('__v3.playBtn()'))
    pg.locator('#playBtn').click()
    pg.wait_for_selector('#ov.on #goSerra')
    pg.screenshot(path=f'{SHOTS}/a13_vite_finite.png')
    pg.locator('#goSerra').click()
    ok(pg.evaluate('__v3.scr()') == 'serraScr', 'dalle vite finite si va nella Serra')
    pg.screenshot(path=f'{SHOTS}/a14_serra2.png')
    ok(not errs, f'nessun errore: {errs}')
    ctx.close()

    # ---------- misure di altri schermi ----------
    for (w, h, name) in [(320, 568, 'se1'), (375, 667, 'iphone8'), (430, 932, 'promax'), (768, 1024, 'ipad')]:
        mobile = w < 1000
        ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE + '?fast=1&seed=3')
        pg.wait_for_selector('#home.on')
        pg.wait_for_timeout(500)
        r = pg.evaluate("(() => { const p = document.getElementById('panel').getBoundingClientRect(), m = document.getElementById('mapWrap').getBoundingClientRect(), b = document.getElementById('bar').getBoundingClientRect(); return [p.bottom, m.height, b.bottom, m.top, innerHeight]; })()")
        ok(r[0] <= r[4] + 1 and r[1] > 120 and r[2] <= r[3] + 2, f'{name}: mappa, barra e pannello dentro lo schermo {r}')
        pg.screenshot(path=f'{SHOTS}/{name}_mappa.png')
        pg.locator('#playBtn').click()
        close_ov(pg)
        r = pg.evaluate("(() => { const f = document.getElementById('foot').getBoundingClientRect(), s = document.getElementById('stage').getBoundingClientRect(); return [f.bottom, f.right, s.left, innerHeight, innerWidth]; })()")
        ok(r[0] <= r[3] + 1 and r[1] <= r[4] + 1 and r[2] >= 0, f'{name}: tabellone, prossimo e poteri dentro lo schermo {r}')
        pg.screenshot(path=f'{SHOTS}/{name}_livello.png')
        pg.evaluate('__v3.serra.open()')
        r = pg.evaluate("(() => { const f = document.querySelector('.sfoot').getBoundingClientRect(), s = document.getElementById('sboard').getBoundingClientRect(); return [f.bottom, s.right, innerHeight, innerWidth]; })()")
        ok(r[0] <= r[2] + 1 and r[1] <= r[3] + 1, f'{name}: Serra dentro lo schermo {r}')
        pg.screenshot(path=f'{SHOTS}/{name}_serra.png')
        ok(not errs, f'{name}: nessun errore {errs}')
        ctx.close()
    br.close()
srv.shutdown()
print(f'{BAD} su {N} NON vanno' if BAD else f'tutte {N} le prove vanno')
sys.exit(1 if BAD else 0)
