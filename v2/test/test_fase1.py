"""Test della Fase 1 (nucleo). Uso: python3 v2/test/test_fase1.py [cartella_screenshot]
1) regola delle fusioni: il gioco confrontato con un'implementazione indipendente in Python (casi a caso, con tessere);
2) trascinamenti veri (mouse e dito) a caso: l'esito sul tabellone deve essere quello previsto dall'anteprima;
3) scenari: partita nuova, cesta, spostamento, scambio, presa su tutto il quadrato, fusione solo lasciando SOPRA un uguale
   (accanto si sposta e basta), 3/4/5 uguali, combo, 12º pezzo, tessere, ricarica più corta, cariche ad app chiusa,
   compostiera (niente zaino), livelli, salvataggio, Collezione, tocco, telefono, gioco di oggi installato.
4) Fase 2: giardino con la stradina, stelle a mosse con la barra inversa, livelli da rigiocare, salvataggio della Fase 1.
5) Fase 3: mosse dei livelli calcolate, consegne, poteri (Rastrello, Calamita, Trasfigurazione), shop gratis per le prove,
   punteggio, monete e cariche che volano ai contatori, giardino a pagina intera."""
import sys, os, json, random, threading, tempfile, functools, http.server, socketserver, subprocess
from playwright.sync_api import sync_playwright

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
N, SIZE, EMPTY = 8, 64, -1
fails = []
def check(ok, msg):
    print(('OK   ' if ok else 'FAIL ') + msg)
    if not ok: fails.append(msg)

root = tempfile.mkdtemp(); os.symlink(REPO, os.path.join(root, 'mergetest'))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=root))
port = httpd.server_address[1]; threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{port}/mergetest/v2/?debug=1'

# ---------- regola di riferimento, scritta a parte ----------
def nbs(i):
    r, c = divmod(i, N); out = []
    if r > 0: out.append(i - N)
    if r < N - 1: out.append(i + N)
    if c > 0: out.append(i - 1)
    if c < N - 1: out.append(i + 1)
    return out
TABLE = {3: (1, 0), 4: (1, 1), 5: (2, 0), 6: (2, 1), 7: (2, 2), 8: (3, 0), 9: (3, 1), 10: (4, 0), 11: (4, 1), 12: (4, 2)}  # tabella dell'utente: n → (nuovi, avanzi)
def ref_merge(g, t, idx, p):
    """p lasciato SOPRA l'uguale in idx (il pezzo trascinato è già tolto da g), poi combo nella stessa casella. None se non si fonde."""
    if g[idx] != p or t[idx] == 2 or p % 12 + 1 >= 12: return None
    g = list(g); t = list(t)
    def group(cur):
        order, seen, k = [idx], {idx}, 0
        while k < len(order):
            for nn in nbs(order[k]):
                if nn not in seen and g[nn] == cur and t[nn] != 2: seen.add(nn); order.append(nn)
            k += 1
        return order
    order = group(p); n = len(order) + 1
    if n < 3: return None
    first, cur, steps, freed = n, p, 0, []
    while True:
        make, left = TABLE[n] if n in TABLE else (n * 2 // 5, n - -(-(n * 2 // 5) * 5 // 2))
        for j in order:
            if t[j] == 1: t[j] = 0; freed.append(j)
        for j in order[1:]: g[j] = EMPTY
        g[idx] = cur + 1
        for j in order[1:make]: g[j] = cur + 1
        for j in order[make:make + left]: g[j] = cur
        cur += 1; steps += 1
        if cur % 12 + 1 >= 12: break
        order = group(cur); n = len(order)
        if n % 5: break                       # combo automatica solo con gruppi da 5, 10, 15 (29/11)
    for j in freed:
        for nn in nbs(j):
            if t[nn] == 2: t[nn] = 1
    return g, t, first, steps
def ref_plan(g, t, si, ti):
    """trascinamento dal tabellone: vuota → sposta; uguale → fonde (o niente); diverso → lo prende il trascinato e quello sotto
    va nella casella libera più vicina; a pari distanza quella nella direzione della spinta, poi la prima (non sotto il vetro)."""
    if t[ti] == 2 or g[si] == EMPTY or si == ti: return None
    p, q = g[si], g[ti]; g2 = list(g); g2[si] = EMPTY
    if q == p:
        m = ref_merge(g2, t, ti, p); return (m[0], m[1]) if m else None
    if t[ti] != 0: return None
    g2[ti] = p
    if q != EMPTY:
        tr, tc = divmod(ti, N); sr, sc = divmod(si, N); vr, vc = tr - sr, tc - sc
        cand = [(((i // N - tr) ** 2 + (i % N - tc) ** 2), -((i // N - tr) * vr + (i % N - tc) * vc), i) for i in range(SIZE) if i != ti and i != si and g2[i] == EMPTY and t[i] == 0]
        g2[min(cand)[2] if cand else si] = q
    return g2, list(t)

def rand_board(rng, fill=0.55, kinds=4):
    g = [EMPTY] * SIZE; t = [0] * SIZE
    for i in range(SIZE):
        if rng.random() < fill:
            ch = rng.randrange(3); gr = rng.randrange(kinds) + 1
            g[i] = ch * 12 + gr - 1
            r = rng.random(); t[i] = 2 if r < .12 else 1 if r < .22 else 0
    return g, t

def wait_idle(pg, ms=6000):
    pg.wait_for_function("!__v2.busy()", timeout=ms)
    if pg.evaluate("__v2.party()"): pg.evaluate("__v2.act.closeParty()")
    pg.wait_for_timeout(30)

def cell_xy(pg, i):
    b = pg.locator(f'[data-cell="{i}"]').bounding_box(); return b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
def sel_xy(pg, sel):
    b = pg.locator(sel).bounding_box(); return b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
def mouse_drag(pg, a, b):
    pg.mouse.move(*a); pg.mouse.down();
    for k in range(1, 7): pg.mouse.move(a[0] + (b[0] - a[0]) * k / 6, a[1] + (b[1] - a[1]) * k / 6)
    pg.mouse.up()
def touch_drag(cdp, a, b):
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': a[0], 'y': a[1]}]})
    for k in range(1, 7): cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': a[0] + (b[0] - a[0]) * k / 6, 'y': a[1] + (b[1] - a[1]) * k / 6}]})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})

def setup(pg, grid=None, tile=None, extra=''):
    pg.evaluate("([g, t, x]) => __v2.set(S => { S.grid = g; S.tile = t; S.trash = null; eval(x); })", [grid or [EMPTY] * SIZE, tile or [0] * SIZE, extra])
def code(k): return 'ABC'.index(k[0]) * 12 + int(k[1:]) - 1
def board(**kw):
    g = [EMPTY] * SIZE
    for k, cells in kw.items():
        for i in cells: g[i] = code(k)
    return g
def S(pg): return pg.evaluate("__v2.S()")

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text))
    pg.goto(URL); pg.wait_for_load_state('networkidle')

    # ---------- 1) regola ----------
    rng = random.Random(7); bad = 0; cases = 0; merges = 0
    batch = []
    for _ in range(3000):
        g, t = rand_board(rng, fill=rng.choice([.4, .6, .8]), kinds=rng.choice([2, 3, 12]))
        full = [i for i in range(SIZE) if g[i] != EMPTY and t[i] != 2]
        idx = rng.choice(full) if full and rng.random() < .9 else rng.randrange(SIZE)
        p = g[idx] if g[idx] != EMPTY and rng.random() < .85 else rng.randrange(36)
        if rng.random() < .3 and g[idx] != EMPTY: g[idx] = g[idx] // 12 * 12 + 11; p = g[idx]   # qualche 12º
        batch.append((g, t, idx, p))
    out = pg.evaluate("b => b.map(([g, t, i, p]) => { const r = __v2.logic.mergeOnto(g, t, i, p); return r ? [r.g, r.t, r.steps[0].n, r.steps.length] : null; })", batch)
    combos = 0
    for (g, t, idx, p), j in zip(batch, out):
        r = ref_merge(g, t, idx, p); cases += 1; merges += bool(r); combos += bool(r and r[3] > 1)
        if (j is None) != (r is None) or (r and list(r) != j): bad += 1
    check(bad == 0, f'fusione lasciando sopra un uguale, con le combo: uguale al riferimento su {cases} casi ({merges} fusioni, {combos} con combo)' + (f' — {bad} diversi' if bad else ''))
    bad = 0; kinds_ = {'null': 0, 'move': 0, 'push': 0, 'merge': 0}; batch = []
    for _ in range(3000):
        g, t = rand_board(rng, fill=rng.choice([.4, .6, .8]), kinds=rng.choice([2, 3]))
        srcs = [i for i in range(SIZE) if g[i] != EMPTY and t[i] == 0]
        if not srcs: continue
        si = rng.choice(srcs); same = [i for i in range(SIZE) if g[i] == g[si] and i != si]
        ti = rng.choice(same) if same and rng.random() < .4 else rng.randrange(SIZE)
        batch.append((g, t, si, ti))
    out = pg.evaluate("b => b.map(([g, t, si, ti]) => { const r = __v2.logic.plan({grid: g, tile: t, bag: []}, 'board', si, ti); return r ? [r.g, r.t, r.kind] : null; })", batch)
    for (g, t, si, ti), j in zip(batch, out):
        r = ref_plan(g, t, si, ti); kinds_[j[2] if j else 'null'] += 1
        if (j is None) != (r is None) or (r and [r[0], r[1]] != j[:2]): bad += 1
    check(bad == 0, f'trascinamento: vuota → sposta, uguale → fonde, diverso → quello sotto va nella libera più vicina, uguale al riferimento su {len(batch)} casi ({kinds_})' + (f' — {bad} diversi' if bad else ''))
    check(pg.evaluate("[3,4,5,6,7,8,9,10].map(n => [__v2.logic.makeOf(n), n - __v2.logic.usedOf(__v2.logic.makeOf(n))])") ==
          [[1, 0], [1, 1], [2, 0], [2, 1], [2, 2], [3, 0], [3, 1], [4, 0]], 'tabella 3→1, 4→1+1, 5→2, 6→2+1, 7→2+2, 8→3, 9→3+1, 10→4')

    # ---------- 3a) partita nuova: livello 1 ----------
    s = S(pg); tiled = [i for i in range(SIZE) if s['tile'][i] in (1, 2)]
    hid = sorted(['ABC'[s['grid'][i] // 12] + str(s['grid'][i] % 12 + 1) for i in tiled])
    check(s['level'] == 1 and pg.evaluate("__v2.level.goals()") == ['A5', 'B5', 'C5'], 'livello 1: obiettivo oggetto 5 di tutte e tre le catene')
    check(pg.locator('[data-goal]').count() == 3 and 'Livello 1' in pg.locator('#goal').inner_text(), 'striscia dell\'obiettivo con i tre pezzi da creare')
    from collections import Counter as _C
    per = _C(x[0] for x in hid)
    check(len(tiled) == 51 and s['tile'][63] == 3 and s['grid'][63] == EMPTY and pg.locator('[data-cell="63"] img.binImg').count() == 1, f'tabellone coperto all\'80% ({len(tiled)} su 64); la casella in basso a destra è la compostiera')
    check(abs(s['tune'] - 60) <= 9 and s['tune'] <= 100 and max(int(x[1:]) for x in hid) <= 4, f"livello 1 tarato su circa 60 mosse ({s['tune']}), bastano le 100 cariche iniziali; sotto oggetti fino al 4º")
    check(s['t3'] >= s['tune'] and s['t2'] == int(s['t3'] * 1.3 + .5), f"stelle più facili: ★★★ entro {s['t3']} mosse (solo merge da 3), ★★ entro {s['t2']} (+30%)")
    check(set(per) == {'A', 'B', 'C'} and min(per.values()) >= 13, f'pezzi nascosti delle tre catene in parti simili ({dict(per)})')
    dg = lambda i: ((i // N - 8.3) ** 2 + (i % N - 3.5) ** 2) ** .5
    hi_ = [dg(i) for i in tiled if s['grid'][i] % 12 > 0]; lo_ = [dg(i) for i in tiled if s['grid'][i] % 12 == 0]
    check(hi_ and sum(hi_) / len(hi_) > sum(lo_) / len(lo_), 'i pezzi più alti stanno più lontano dalla cesta')
    T3 = [60, 375, 900, 1650, 2700, 4050, 5700, 7500]; got = []; mx = []; okc = True
    for lv in range(1, 9):
        b_ = pg.evaluate(f"__v2.level.build({lv})"); got.append(b_['tune']); mx.append(b_['t3max'])
        for c in range(3):
            n_top = sum(1 for i in range(SIZE) if b_['tile'][i] in (1, 2) and b_['grid'][i] == c * 12 + 4 + lv - 2)
            okc &= n_top <= (2 if lv == 1 else 1)
    check(all(abs(g_ - t_) / t_ <= .12 or (t_ > m_ and abs(g_ - m_) / m_ <= .05) for g_, t_, m_ in zip(got, T3, mx)) and okc, f'mosse per ★★★ dei livelli 1–8 calcolate dai pezzi nascosti: {got} (obiettivo {T3}; dove non ci si arriva, il massimo possibile con soli oggetti base: {mx}); mai abbastanza pezzi a un gradino dall\'obiettivo per finire senza mosse')
    fr = [i for i in tiled if any(s['tile'][k] == 0 for k in nbs(i))]
    check(all(s['tile'][i] == 1 for i in fr) and all(s['tile'][i] == 2 for i in tiled if i not in fr) and s['tile'].count(2) > 0,
          f"tessere accanto all'area libera trasparenti ({s['tile'].count(1)}), le altre coperte ({s['tile'].count(2)})")
    check(all(s['grid'][i] == EMPTY for i in range(SIZE) if s['tile'][i] == 0), 'area libera vuota')
    check(s['energy'] == 100 and pg.locator('#eVal').inner_text() == '100' and pg.evaluate("__v2.time.rate()") == 300, 'si parte con 100 ⚡ e ricarica ogni 5:00')
    check(s['bag'] == [] and pg.locator('[data-slot], [data-buy], #bag, #trash').count() == 0, 'niente zaino e niente riga sotto il tabellone (la compostiera è nel tabellone)')

    # ---------- 3b) cesta: un pezzo a ogni tocco, subito ----------
    pg.locator('#gen').click(); s = S(pg)
    spawned = [i for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY]
    check(s['energy'] == 99 and len(spawned) == 1 and spawned[0] in (59, 60) and s['grid'][spawned[0]] % 12 == 0, f'la cesta costa 1 ⚡ e mette subito un oggetto base nella casella libera più vicina ({spawned})')
    gb_ = pg.locator('#gen').bounding_box(); eb_ = pg.locator('#eVal').bounding_box(); tb_ = pg.locator('#energy').bounding_box()
    check(pg.locator('#eVal').inner_text() == '99' and pg.locator('#gen #eVal').count() == 1 and gb_['y'] < eb_['y'] < gb_['y'] + gb_['height'],
          'numerone delle cariche sopra la cesta: 100 → 99 al primo tocco')
    check(tb_['y'] >= gb_['y'] + gb_['height'] - 2 and abs((tb_['x'] + tb_['width'] / 2) - (gb_['x'] + gb_['width'] / 2)) < 4 and '+1 tra' in pg.locator('#energy').inner_text(),
          'timer della ricarica sotto la cesta')
    check(pg.locator('.top #energy').count() == 0, 'niente più carica in alto (è sulla cesta)')
    for _ in range(6): pg.locator('#gen').click(delay=0)
    check(pg.locator('#eVal').inner_text() == '93', 'il numerone scende a ogni tocco (93)')
    s = S(pg); n = sum(1 for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY)
    check(n == 7 and s['energy'] == 93 and all(s['grid'][i] % 12 == 0 for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY), '6 tocchi rapidi = 6 pezzi subito, sempre oggetti base')
    txt = pg.locator('#eNext').inner_text()
    check(txt.startswith('+1 tra 4:5') or txt.startswith('+1 tra 5:00'), f'timer della prossima carica ({txt})')
    setup(pg, board(A1=[40, 41, 63]))
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 41)); pg.wait_for_timeout(60)
    for _ in range(3): pg.locator('#gen').click(delay=0)
    mid = pg.evaluate("[__v2.busy(), __v2.S().grid.filter(x => x === 0 || x === 12 || x === 24).length]")
    wait_idle(pg); s = S(pg)
    check(mid[0] and mid[1] >= 3 and s['grid'][41] == code('A2') and sum(1 for x in s['grid'] if x != EMPTY and x % 12 == 0) == 3,
          f'la cesta funziona anche mentre una fusione si anima: pezzi subito e fusione giusta ({mid})')

    # ---------- 3b2) 10 tocchi al secondo col dito, con il volo dalla cesta ----------
    cdp0 = ctx.new_cdp_session(pg)
    setup(pg, extra='S.energy = 100;')
    gx, gy = sel_xy(pg, '#gen'); seen_fly = 0
    pg.evaluate("window.__flies = 0; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => n.dataset && n.dataset.fx === 'volo' && __flies++))).observe(document.body, {childList: true})")
    import time as _t
    t0 = _t.time()
    for k in range(20):
        cdp0.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': gx + (k % 3) * 6 - 6, 'y': gy}]})
        cdp0.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        if k == 9: mid = pg.evaluate("__v2.S().grid.filter(x => x >= 0).length")
        _t.sleep(max(0, t0 + (k + 1) * 0.1 - _t.time()))
    s = S(pg); n = sum(1 for x in s['grid'] if x != EMPTY)
    flies = pg.evaluate("__flies"); pg.wait_for_timeout(450)
    hidden = pg.evaluate("[...document.querySelectorAll('#board img.pc')].filter(i => i.style.opacity === '0').length")
    check(n == 20 and s['energy'] == 80 and mid == 10, f'10 tocchi al secondo per 2 secondi = 20 pezzi, nessuno perso ({n} pezzi, a metà {mid})')
    check(flies == 20 and hidden == 0, f'ogni pezzo vola dalla cesta alla casella e poi si vede ({flies} voli, {hidden} ancora nascosti)')
    redraw = pg.evaluate("""async () => { __v2.set(S => { S.grid.fill(-1); S.energy = 100; }); await new Promise(r => setTimeout(r, 100));
      const cv = document.getElementById('crust'), d0 = +cv.dataset.draws;
      for (let k = 0; k < 10; k++) { __v2.act.spawn(); await new Promise(r => requestAnimationFrame(r)); }
      await new Promise(r => setTimeout(r, 300)); return +cv.dataset.draws - d0; }""")
    check(redraw == 0, f'toccando la cesta la roccia non si ridisegna (così il volo non scatta sul telefono): {redraw} ridisegni')
    cost = pg.evaluate("""() => { __v2.set(S => { S.grid.fill(-1); S.tile.fill(0); S.energy = 100; });
      const t = performance.now(); for (let k = 0; k < 30; k++) __v2.act.spawn(); return (performance.now() - t) / 30; }""")
    check(cost < 6, f'un tocco sulla cesta costa {cost:.2f} ms (ben sotto i 100 ms tra un tocco e l\'altro)')
    pg.wait_for_timeout(300)
    pg.evaluate("""() => { __v2.set(S => { S.grid.fill(-1); S.tile.fill(0); S.energy = 100; }); window.__tt = []; window.__vis = [];
      document.getElementById('gen').addEventListener('pointerdown', () => __tt.push(performance.now()), true);
      const bd = document.getElementById('board');
      (function poll() { const n = [...bd.querySelectorAll('img.pc')].filter(i => getComputedStyle(i).opacity === '1').length;
        while (__vis.length < n) __vis.push(performance.now()); if (__vis.length < 10) requestAnimationFrame(poll); })(); }""")
    t0 = _t.time()
    for k in range(10):
        cdp0.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': gx, 'y': gy}]})
        cdp0.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        _t.sleep(max(0, t0 + (k + 1) * 0.1 - _t.time()))
    pg.wait_for_timeout(500)
    tt, vis = pg.evaluate("[__tt, __vis]"); lat = [b_ - a_ for a_, b_ in zip(tt, vis)]
    check(len(lat) == 10 and max(lat) < 270, f'dal tocco al pezzo fermo nella casella (volo di 0,2 s): in media {sum(lat) / max(1, len(lat)):.0f} ms, al massimo {max(lat or [0]):.0f} ms (prima ~400)')
    pg.wait_for_timeout(400)

    # ---------- 3c-d) spostamento e scambio (mouse) ----------
    setup(pg, board(A1=[56], B1=[57]))
    mouse_drag(pg, cell_xy(pg, 56), cell_xy(pg, 40)); wait_idle(pg); s = S(pg)
    check(s['grid'][40] == code('A1') and s['grid'][56] == EMPTY, 'spostamento su casella vuota')
    mouse_drag(pg, cell_xy(pg, 40), cell_xy(pg, 57)); hop = pg.locator('[data-fx="salto"]').count(); wait_idle(pg); s = S(pg)
    check(s['grid'][57] == code('A1') and s['grid'][40] == EMPTY and s['grid'][58] == code('B1') and hop == 1,
          f'su un pezzo diverso niente scambio: il trascinato prende il posto e quello sotto salta nella casella libera più vicina, nella direzione della spinta (58) ({hop} salto)')
    setup(pg, board(A1=[27], B1=[28], C1=[29, 20, 36]))
    mouse_drag(pg, cell_xy(pg, 27), cell_xy(pg, 28)); wait_idle(pg); s = S(pg)
    check(s['grid'][28] == code('A1') and s['grid'][27] == EMPTY and s['grid'][21] == code('B1'),
          f'spinto da sinistra con destra, sopra e sotto occupate: non torna indietro, va in diagonale in avanti (21) ({[i for i in range(SIZE) if s["grid"][i] == code("B1")]})')
    g_ = [code('C1')] * SIZE; g_[27] = code('A1'); g_[28] = code('B1'); setup(pg, g_)
    mouse_drag(pg, cell_xy(pg, 27), cell_xy(pg, 28)); wait_idle(pg); s = S(pg)
    check(s['grid'][28] == code('A1') and s['grid'][27] == code('B1'), 'tabellone pieno: l\'unica casella libera è quella da cui arrivi, e va lì')

    # ---------- 3d2) presa su tutto il quadrato, non solo sul disegno ----------
    cdp = ctx.new_cdp_session(pg)
    def cell_box(i): return pg.locator(f'[data-cell="{i}"]').bounding_box()
    setup(pg, board(B1=[56]))
    b0 = cell_box(56); corner = (b0['x'] + 2, b0['y'] + 2)                         # angolo in alto a sinistra: lì il disegno non c'è
    t1 = cell_box(43); tcorner = (t1['x'] + t1['width'] - 2, t1['y'] + t1['height'] - 2)
    touch_drag(cdp, corner, tcorner); wait_idle(pg); s = S(pg)
    ok1 = s['grid'][43] == code('B1') and s['grid'][56] == EMPTY
    b1 = cell_box(43); line = (b1['x'] + b1['width'] + 0.5, b1['y'] + b1['height'] / 2)   # sulla riga tra due caselle
    mouse_drag(pg, (b1['x'] + b1['width'] - 1, b1['y'] + 3), cell_xy(pg, 20)); wait_idle(pg); s = S(pg)
    ok2 = s['grid'][20] == code('B1')
    b2 = cell_box(16); edge = (b2['x'] - 4, b2['y'] + b2['height'] / 2)                     # sul bordo verde del tabellone, accanto alla casella 16
    setup(pg, board(B1=[16]))
    touch_drag(cdp, edge, cell_xy(pg, 21)); wait_idle(pg); s = S(pg)
    ok3 = s['grid'][21] == code('B1')
    check(ok1 and ok2 and ok3, f'il pezzo si prende e si lascia da tutto il quadrato: angoli, righe della griglia, bordo del tabellone ({ok1}, {ok2}, {ok3})')
    check(pg.evaluate("[__v2.cellAt(%f, %f), __v2.cellAt(%f, %f)]" % (line[0], line[1], corner[0], corner[1])) in ([44, 56], [43, 56]), 'sulle righe della griglia la casella è quella più vicina, mai "nessuna"')

    # ---------- 3e) tre uguali (dito): solo lasciandolo SOPRA ----------
    setup(pg, board(A1=[48, 49, 63]), extra='S.found = {};')
    touch_drag(cdp, cell_xy(pg, 63), cell_xy(pg, 50)); wait_idle(pg); s = S(pg)
    check(s['grid'][50] == code('A1') and s['grid'][48] == code('A1') and s['grid'][49] == code('A1') and s['grid'][63] == EMPTY,
          'lasciato ACCANTO a 2 Semi uguali: si sposta e basta, nessuna fusione')
    sc0 = S(pg)['score']
    touch_drag(cdp, cell_xy(pg, 50), cell_xy(pg, 49))
    try: pg.wait_for_function("__v2.party()", timeout=3000); party = True
    except Exception: party = False
    ptxt = pg.locator('#party').inner_text() if party else ''
    wait_idle(pg); s = S(pg)
    check(s['grid'][49] == code('A2') and s['grid'][48] == EMPTY and s['grid'][50] == EMPTY, 'col dito, lasciato SOPRA un Seme che ne tocca un altro: 3 Semi → 1 Germoglio dove l\'hai lasciato')
    check(party and 'Germoglio' in ptxt and '+20' in ptxt, f'festa per il pezzo nuovo con premio ({ptxt.splitlines()[:4]})')
    check(s['found'].get('A2') is not None and s['coins'] >= 20, 'Germoglio scoperto nella Collezione e premio incassato')
    check(s['score'] == sc0 + 20, f"punti: 3 Semi → Germoglio = 10 × 2º gradino = +20 ({s['score'] - sc0})")
    setup(pg, board(A3=[40, 63]))
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 40)); wait_idle(pg); s = S(pg)
    check(s['grid'][40] == code('A3') and s['grid'][63] == code('A3') and 'almeno 3' in pg.locator('#toast').inner_text(),
          'sopra un uguale ma in tutto solo 2: il pezzo torna al suo posto e lo dice')

    # ---------- 3f-g) 4→1+1 e 5→2 ----------
    setup(pg, board(B1=[40, 41, 42, 63]))
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 42)); wait_idle(pg); s = S(pg)
    check(s['grid'][42] == code('B2') and [s['grid'][j] for j in (40, 41)].count(code('B1')) == 1 and [s['grid'][j] for j in (40, 41)].count(EMPTY) == 1 and s['grid'][63] == EMPTY, '4 uguali → 1 nuovo + 1 che resta')
    setup(pg, board(C2=[40, 41, 42, 48, 63])); sc0 = S(pg)['score']
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 41)); wait_idle(pg); s = S(pg)
    check(s['score'] == sc0 + 120, f"punti del merge da 5: 10 × 3º gradino × 2 pezzi × 2 = +120 ({s['score'] - sc0})")
    check(s['grid'][41] == code('C3') and sum(1 for x in s['grid'] if x == code('C3')) == 2 and code('C2') not in s['grid'], '5 uguali → 2 nuovi')

    # ---------- 3h) combo: il pezzo nuovo si fonde ancora da solo solo con gruppi da 5, 10, 15 ----------
    setup(pg, board(A1=[41, 42, 63], A2=[34, 26]))
    pg.evaluate("window.__banners = []; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => n.classList && n.classList.contains('banner') && __banners.push(n.textContent)))).observe(document.getElementById('boardWrap'), {childList: true})")
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 42)); pg.wait_for_timeout(900); wait_idle(pg); s = S(pg); banners = pg.evaluate("window.__banners")
    check(s['grid'][42] == code('A2') and s['grid'][34] == code('A2') and s['grid'][26] == code('A2') and not any('Combo' in x for x in banners),
          f'niente combo con solo 3: il Germoglio nuovo tocca 2 Germogli ma resta lì, così si può aspettare il merge da 5 ({banners})')
    setup(pg, board(A1=[41, 42, 63], A2=[34, 26, 43])); pg.evaluate("window.__banners = []")
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 42)); pg.wait_for_timeout(900); wait_idle(pg); s = S(pg); banners = pg.evaluate("window.__banners")
    check(s['grid'].count(code('A2')) == 4 and code('A3') not in s['grid'] and not any('Combo' in x for x in banners), f'niente combo neanche con 4 ({banners})')
    setup(pg, board(A1=[41, 42, 63], A2=[34, 26, 43, 44])); sc0 = S(pg)['score']
    pg.evaluate("window.__pts = []; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => n.dataset && n.dataset.fx === 'punti' && __pts.push(n.textContent)))).observe(document.body, {childList: true})")
    pg.evaluate("window.__banners = []")
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 42)); pg.wait_for_timeout(1500)
    wait_idle(pg); s = S(pg); banners = pg.evaluate("window.__banners")
    check(s['grid'][42] == code('A3') and s['grid'].count(code('A3')) == 2 and code('A2') not in s['grid'] and code('A1') not in s['grid'], 'combo: 3 Semi → Germoglio, che con 4 Germogli fa un gruppo da 5 → 2 Piantine, una nella stessa casella')
    check(any('Combo ×2' in x for x in banners), f'scritta "Combo ×2!" ({banners})')
    check(s['score'] == sc0 + 260 and pg.evaluate("__pts") == ['+20', '+240'] and pg.locator('#sPts').inner_text() == ('{:,}'.format(s['score']).replace(',', '.') + ' punti'),
          f"punti della combo: +20 poi 2 Piantine × merge da 5 × combo = +240, scritte sul tabellone e totale sopra ({s['score'] - sc0}, {pg.evaluate('__pts')})")

    # ---------- 3i) il 12º non si fonde ----------
    setup(pg, board(B12=[40, 41, 63]))
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 41)); wait_idle(pg); s = S(pg)
    check(all(s['grid'][j] == code('B12') for j in (40, 41, 63)) and 'ultimo gradino' in pg.locator('#toast').inner_text(), 'tre Cancelli delle stelle non si fondono (il pezzo torna e lo dice)')

    # ---------- 3j-k) tessere e ricarica più corta ----------
    tile = [0] * SIZE; tile[34] = 2; tile[32] = 1; tile[24] = 2
    g = board(C1=[32, 40, 63], A1=[56]); g[34] = code('A5'); g[24] = code('B4')
    setup(pg, g, tile)
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 34)); wait_idle(pg); s = S(pg)
    check(s['grid'][63] == code('C1') and s['tile'][34] == 2, 'sulle tessere coperte non si appoggia: il pezzo torna al suo posto')
    mouse_drag(pg, cell_xy(pg, 56), cell_xy(pg, 32)); wait_idle(pg); s = S(pg)
    check(s['grid'][56] == code('A1') and s['grid'][32] == code('C1') and s['tile'][32] == 1 and 'vetro' in pg.locator('#toast').inner_text(), 'pezzo diverso sopra una trasparente: torna al suo posto')
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 33)); wait_idle(pg); s = S(pg)
    check(s['grid'][33] == code('C1') and s['tile'][32] == 1 and s['grid'][32] == code('C1'), 'lasciato accanto alla trasparente uguale: si sposta, la tessera resta')
    crust_js = "(() => { const d = document.getElementById('crust').dataset; const c = d.cracks ? d.cracks.split(',').map(Number) : []; return [+d.rock, c.length, c]; })()"
    crust0 = pg.evaluate(crust_js)[:2]
    mouse_drag(pg, cell_xy(pg, 33), cell_xy(pg, 32)); fx = 0; fl = []; frags = 0; shat = 0; stay = 0
    for _ in range(60):
        frags = max(frags, pg.locator('.frag[data-fx="foglia"]').count()); shat = max(shat, pg.locator('.shatter[data-fx="rottura"]').count())
        stay = max(stay, pg.locator('.frag[data-fx="fogliolina"]').count())
        fx = max(fx, pg.locator('.spark[data-fx="ricarica"]').count()); fl = fl or pg.locator('.floaty[data-fx="ricarica"]').all_inner_texts()
        if fl: break
        pg.wait_for_timeout(50)
    wait_idle(pg); s = S(pg)
    check(s['grid'][32] == code('C2') and s['tile'][32] == 0 and s['grid'][40] == EMPTY and s['grid'][33] == EMPTY, 'lasciato SOPRA il pezzo uguale sotto la trasparente: si fondono e la tessera sparisce')
    check(s['tile'][24] == 1, 'la coperta accanto alla trasparente liberata diventa trasparente (B4 visibile)')
    pg.wait_for_timeout(100)
    crust1 = pg.evaluate(crust_js)
    check(crust0 == [3, 1] and crust1[0] == 2 and crust1[2] == [24] and frags >= 5 and shat == 1 and stay == 3,
          f'cespuglio: fitto sulle coperte, rado con i rametti sulle trasparenti; quando si libera fruscia, le foglie volano e 3 foglioline restano sul pezzo; i rametti passano sulla casella accanto ({crust0} → {crust1[:2]}, {frags} foglie, {stay} foglioline)')
    shards = pg.evaluate("""async () => { const A = window.ART[1], bush = A.crust; A.crust = A.rock;
      __v2.fx.crustBreak(24, 1); await new Promise(r => setTimeout(r, 120));
      const n = [document.querySelectorAll('.shatter[data-fx="rottura"] .shard').length, document.querySelectorAll('.frag[data-fx="frammento"]').length];
      A.crust = bush; return n; }""")
    pg.wait_for_timeout(1700)
    check(shards[0] == 4 and shards[1] >= 3, f'la roccia (pronta per un altro mondo) si rompe ancora in 4 pezzi e frammenti ({shards})')
    check(s['tile'][34] == 2, 'una coperta accanto alla fusione ma non a una trasparente liberata resta coperta')
    r1 = pg.evaluate("__v2.time.rate()")
    check(s['unlocked'] == 1 and abs(r1 - (300 - 180 / 51)) < 1e-6 and 'ricarica ogni 4:56' in pg.locator('#eRate').inner_text(), f'casella liberata: ricarica da 5:00 a 4:56 (−180 s / 51 tessere = {300 - r1:.2f} s)')
    check(fx > 0 and any('3,5 s' in x for x in fl), f'effetto: scintille verso la carica e "−3,5 s" ({fx} scintille, {fl})')
    pg.evaluate("__v2.set(S => { S.unlocked = 51; })")
    check(pg.evaluate("__v2.time.rate()") == 120 and 'ricarica ogni 2:00' in pg.locator('#eRate').inner_text(), 'tabellone tutto scoperto: ricarica ogni 2:00')
    pg.screenshot(path=os.path.join(SHOTS, 'fase1_tessere.png'))

    # ---------- 3l-m) cariche ad app chiusa, cariche finite ----------
    pg.evaluate("__v2.set(S => { S.energy = 50; S.unlocked = 0; S.eAt = Date.now() - 25 * 60000 - 1000; })"); pg.reload(); pg.wait_for_load_state('networkidle')
    check(S(pg)['energy'] == 55, 'app chiusa per 25 minuti: +5 ⚡')
    pg.evaluate("__v2.set(S => { S.energy = 50; S.unlocked = 17; S.eAt = Date.now() - 20 * 60000 - 1000; })"); pg.reload(); pg.wait_for_load_state('networkidle')
    check(S(pg)['energy'] == 55 and pg.evaluate("__v2.time.rate()") == 240, 'con un terzo del tabellone scoperto (ricarica 4:00): 20 minuti = +5 ⚡')
    pg.evaluate("__v2.set(S => { S.energy = 198; S.eAt = Date.now() - 1000 * 60000; })"); pg.reload(); pg.wait_for_load_state('networkidle')
    check(S(pg)['energy'] == 200, 'mai oltre 200 con la ricarica')
    pg.evaluate("__v2.set(S => { S.energy = 0; S.eAt = Date.now(); })")
    before = S(pg)['grid']; pg.locator('#gen').click(); pg.wait_for_timeout(150)
    check(S(pg)['grid'] == before and 'Cariche finite' in pg.locator('#toast').inner_text(), 'senza cariche la cesta non dà pezzi e lo dice')
    pg.evaluate("__v2.set(S => { S.energy = 10; })")
    setup(pg, [0] * SIZE)
    pg.locator('#gen').click(); pg.wait_for_timeout(150)
    check(S(pg)['energy'] == 10 and 'pieno' in pg.locator('#toast').inner_text(), 'tabellone pieno: la cesta trema e avvisa, nessuna carica spesa')

    # ---------- 3o) compostiera: sempre aperta, rende metà delle cariche (massimo 20, gli oggetti base niente) ----------
    tb = [0] * SIZE; tb[63] = 3
    setup(pg, board(A3=[56], A1=[58], A9=[57]), tb, extra='S.energy = 50;')
    a = cell_xy(pg, 56); b = cell_xy(pg, 63)
    pg.mouse.move(*a); pg.mouse.down()
    for k in range(1, 9): pg.mouse.move(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8)
    badge = pg.locator('[data-cell="63"] .binN').inner_text(); aim = pg.evaluate("document.querySelector('[data-cell=\"63\"]').classList.contains('aim')")
    pg.mouse.up(); wait_idle(pg); t_ = pg.locator('#toast').inner_text(); pg.wait_for_timeout(1500); s = S(pg)
    check(badge == '+3 ⚡' and aim and s['grid'][56] == EMPTY and s['energy'] == 53 and pg.locator('#eVal').inner_text() == '53' and '+3' in t_ and pg.locator('.binN').count() == 0,
          f'Piantina (3º) nella compostiera: mentre la porti segna "+3 ⚡", poi sparisce e le 3 cariche volano alla cesta ({badge}, {s["energy"]}, {t_})')
    mouse_drag(pg, cell_xy(pg, 58), cell_xy(pg, 63)); wait_idle(pg); s = S(pg)
    check(s['grid'][58] == EMPTY and s['energy'] == 53 and 'non rendono' in pg.locator('#toast').inner_text(), 'un oggetto base si butta subito (niente attesa) ma non rende cariche')
    mouse_drag(pg, cell_xy(pg, 57), cell_xy(pg, 63)); wait_idle(pg); pg.wait_for_timeout(1500); s = S(pg)
    check(s['grid'][57] == EMPTY and s['energy'] == 73, f'un pezzo grande rende al massimo 20 cariche ({s["energy"]} = 53 + 20)')
    check(pg.evaluate("[1, 2, 3, 4, 5, 6, 12].map(g => __v2.act.compostOf(g - 1))") == [0, 1, 3, 7, 19, 20, 20] and 'Riprendi' not in pg.content(), 'resa per gradino: 0, 1, 3, 7, 19, poi 20; niente "Riprendi"')
    s = S(pg); s['grid'] = [code('B1')] * SIZE; s['grid'][63] = EMPTY; s['grid'][62] = EMPTY
    setup(pg, s['grid'], tb, extra='S.energy = 50;'); pg.locator('#gen').click(); pg.wait_for_timeout(300); s = S(pg)
    pg.locator('#gen').click(); pg.wait_for_timeout(200); s2 = S(pg)
    check(s['grid'][62] != EMPTY and s['grid'][63] == EMPTY and s2['energy'] == 49 and 'pieno' in pg.locator('#toast').inner_text(), 'la cesta non mette mai un pezzo nella compostiera (con l\'ultima casella libera presa, il tabellone è pieno)')
    setup(pg, board(A1=[54], B1=[55], C1=[47]), tb)
    mouse_drag(pg, cell_xy(pg, 54), cell_xy(pg, 55)); wait_idle(pg); s = S(pg)
    check(s['grid'][55] == code('A1') and s['grid'][63] == EMPTY and s['grid'][46] == code('B1'), f'spingendo un pezzo verso la compostiera, quello sotto va in un\'altra casella libera ({[i for i in range(SIZE) if s["grid"][i] == code("B1")]})')
    pg.evaluate("__v2.act.tap(63)"); tt_ = pg.locator('#toast').inner_text()
    check('Compostiera' in tt_, 'tocco sulla compostiera: spiega a cosa serve')

    # ---------- 3t) obiettivo raggiunto: stelle, giardino, tabellone nuovo con i 3 oggetti ----------
    g = board(A5=[0], B5=[1], C4=[40, 41, 63])
    setup(pg, g, extra='S.level = 1; S.play = 1; S.stars = {}; S.boards = {}; S.scores = {}; S.score = 300; S.taps = 5; S.t3 = 130; S.t2 = 170; S.found = {A5: 1, B5: 1};')
    en = S(pg)['energy']
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 41))
    texts = []; pstars = None
    for _ in range(80):
        if pg.evaluate("__v2.party()"):
            t_ = pg.locator('#party').inner_text()
            if not texts or texts[-1] != t_: texts.append(t_)
            if 'completato' in t_: pstars = pg.evaluate("document.querySelector('#party .big3').dataset.stars"); ppts = pg.evaluate("+document.querySelector('#party [data-points]').dataset.points"); break
            pg.locator('#party').click()
        pg.wait_for_timeout(60)
    lvl_party = any('Livello 1 completato' in x for x in texts)
    check(lvl_party and pstars == '3' and '5 mosse' in texts[-1] and '130' in texts[-1], f'festa "Livello 1 completato!" con 3 stelle (5 mosse, ★★★ entro 130) ({texts[-1].splitlines()[:1] if texts else ""})')
    check(ppts == 300 + 50 + 1650 and 'punti' in texts[-1], f'punti del livello: 300 + 50 della fusione + 10 × (170 − 5) mosse risparmiate = 2.000 ({ppts})')
    if pg.evaluate("__v2.party()"): pg.locator('#party').click()
    pg.wait_for_timeout(300); ptx = pg.locator('#party').inner_text() if pg.evaluate("__v2.party()") else ''
    if pg.evaluate("__v2.party()"): pg.locator('#party').click()
    pg.wait_for_timeout(1400); s = S(pg)
    check('Nuovo potere: Rastrello' in ptx and '+3' in ptx and s['powers'] == {'rake': 3, 'shears': 0, 'transform': 0, 'magnet': 0}, f'al livello 2 si sblocca il Rastrello con 3 usi in regalo ({ptx.splitlines()[:1]}, {s["powers"]})')
    check(s['level'] == 2 and s['play'] == 0 and all(x == EMPTY for x in s['grid']), f"finito il livello si torna alla mappa: nessun livello in corso, il 2 aperto (play {s['play']})")
    gon = pg.evaluate("document.getElementById('garden').classList.contains('on')")
    objs = pg.locator('[data-obj^="1-"]').count(); newleft = pg.locator('.gbox .obj.new').count()
    n1 = pg.locator('[data-node="1"] .st3 img.on').count()
    cls = pg.evaluate("[2, 3].map(k => document.querySelector(`[data-node='${k}']`).className)")
    gfit = pg.evaluate("""(() => { const g = document.getElementById('garden').getBoundingClientRect(), b = document.getElementById('gbox').getBoundingClientRect(), t = document.querySelector('.tabs').getBoundingClientRect();
      const inside = [...document.querySelectorAll('#gbox [data-node], #gbox [data-gate], #gbox .obj')].every(e => { const r = e.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2; return x > g.left && x < g.right && y > g.top && y < g.bottom; });
      return [b.width >= g.width - 1 || b.height >= g.height - 1, inside, Math.round(g.bottom - t.top), g.top, Math.round(g.width - innerWidth)]; })()""")
    check(gfit[0] and gfit[1] and gfit[2] == 0 and gfit[3] == 0 and gfit[4] == 0 and s['scores'] == {'1': 2000} and '2.000 punti' in pg.locator('#gPts').inner_text(),
          f'giardino a pagina intera (tutto lo schermo sopra le schede, piazzole e oggetti sempre visibili); in alto stelle e punti per la classifica ({gfit})')
    check(gon and objs == 3 and newleft == 0 and s['stars'] == {'1': 3}, f'dopo la festa si apre il Giardino: i 3 oggetti del livello 1 al loro posto ({objs}), 3 stelle salvate')
    check(n1 == 3 and 'cur' in cls[0] and 'lock' in cls[1], f'stradina: tappa 1 con ★★★, tappa 2 aperta, tappa 3 bloccata ({cls})')
    pg.screenshot(path=os.path.join(SHOTS, 'fase2_giardino.png'), full_page=True)
    imgs = pg.evaluate("[...document.querySelectorAll('img[data-ui], #garden img, #tabGen')].map(i => [i.getAttribute('src'), i.complete && i.naturalWidth > 0])")
    check(imgs and all(ok for _, ok in imgs) and any('giardino.webp' in u for u, _ in imgs) and pg.locator('[data-gate]').count() == 1,
          f'icone dell\'interfaccia e disegno del giardino caricati ({len(imgs)} immagini), piazzola del mondo 2 in cima')
    pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(80)
    idle_ = pg.evaluate("document.getElementById('boardWrap').classList.contains('idle')") and 'Vai alla mappa' in pg.locator('#idleBox').inner_text()
    g0 = S(pg)['grid']; pg.locator('#gen').click(); pg.wait_for_timeout(80)
    check(idle_ and S(pg)['grid'] == g0 and 'Nessun livello' in pg.locator('#toast').inner_text() and pg.locator('.ord').count() == 0,
          'senza un livello in corso il tabellone dice "Scegli un livello / Vai alla mappa", la cesta non dà pezzi, niente bigliettini')
    pg.locator('[data-go-map]').click(); pg.wait_for_timeout(100)
    pg.locator('[data-node="2"]').click(force=True); pg.wait_for_timeout(200); s = S(pg)
    carried = sorted(['ABC'[x // 12] + str(x % 12 + 1) for i, x in enumerate(s['grid']) if x != EMPTY and s['tile'][i] == 0])
    hid = [x for i, x in enumerate(s['grid']) if s['tile'][i] in (1, 2)]
    check(s['level'] == 2 and s['play'] == 2 and pg.evaluate("__v2.level.goals()") == ['A6', 'B6', 'C6'] and pg.evaluate("document.getElementById('game').classList.contains('on')"),
          'dalla mappa entri nel livello 2: obiettivo oggetto 6')
    check(carried == ['A5', 'B5', 'C5'], f'tabellone nuovo con i 3 oggetti del livello prima ({carried})')
    check(len(hid) == 51 and max(x % 12 + 1 for x in hid) <= 5 and 230 <= s['tune'] <= 420, f"livello 2: coperto all'80%, sotto oggetti fino al 5º, tarato su {s['tune']} mosse (obiettivo 375, al massimo ~270 coi 3 oggetti portati)")
    check(s['unlocked'] == 0 and pg.evaluate("__v2.time.rate()") == 300, 'livello nuovo: la ricarica riparte da 5:00')
    check(s['energy'] == en + 5, f"le cariche restano quelle che hai (più i 5 ⚡ del C5 nuovo: {s['energy']} = {en} + 5)")
    check(s['taps'] == 0 and 0 < s['t3'] < s['t2'], f"livello nuovo: barra delle stelle di nuovo piena (★★★ entro {s['t3']}, ★★ entro {s['t2']})")

    # ---------- barra delle stelle (inversa) ----------
    pg.evaluate("__v2.tab('game')")
    t3, t2 = s['t3'], s['t2']
    def bar(): return pg.evaluate("[parseFloat(document.getElementById('sFill').style.width), document.querySelectorAll('#sStars img.on').length, document.getElementById('sTxt').textContent]")
    b0 = bar()
    check(abs(b0[0] - 100) < .01 and b0[1] == 3 and f'ancora {t3} per ★★★' in b0[2], f'a inizio livello la barra è piena con 3 stelle ({b0})')
    pg.locator('#gen').click(); b1 = bar()
    check(b1[0] < 100 and '1 mosse' in b1[2] and f'ancora {t3 - 1} per' in b1[2], f'ogni tocco sulla cesta la svuota un po\' ({b1})')
    pg.evaluate(f"__v2.set(S => {{ S.taps = {(t3 + 1) // 2}; }})"); bh = bar()
    check(abs(bh[0] - (t3 - (t3 + 1) // 2) / t3 * 100) < .6, f'la barra è proporzionale alle mosse che mancano per ★★★ (a metà: {bh[0]:.0f}%)')
    pg.evaluate(f"__v2.set(S => {{ S.taps = {t3 + 1}; }})"); b2 = bar()
    silver = pg.evaluate("document.getElementById('sbar').classList.contains('silver')")
    check(b2[1] == 2 and f'ancora {t2 - t3 - 1} per ★★' in b2[2] and silver and b2[0] > 90, f'finite le mosse per ★★★ si perde la terza stella e la barra (argento) riparte piena per ★★ ({b2})')
    pg.evaluate(f"__v2.set(S => {{ S.taps = {t2 + 1}; }})"); b3 = bar()
    check(b3[1] == 1 and b3[0] == 0 and '★ assicurata' in b3[2], f'barra vuota: resta 1 stella ({b3})')
    check(pg.evaluate(f"[[{t3}, {t3}, {t2}], [{t3 + 1}, {t3}, {t2}], [{t2}, {t3}, {t2}], [{t2 + 1}, {t3}, {t2}]].map(a => __v2.level.stars(...a))") == [3, 2, 2, 1], 'stelle: fino a ★★★ entro, poi ★★, poi ★')
    def need_py(cnt, G, rule):
        def ok(x):
            carry = 0
            for k in range(1, G): carry = rule(cnt.get(k, 0) + (x if k == 1 else 0) + carry)
            return carry + cnt.get(G, 0) >= 1
        lo, hi = 0, 1
        while not ok(hi): hi *= 2
        while lo < hi:
            m = (lo + hi) // 2
            if ok(m): hi = m
            else: lo = m + 1
        return lo
    rng2 = random.Random(5); cases2 = []
    for _ in range(300):
        G = rng2.randrange(3, 13); cnt = {k: rng2.randrange(0, 20) for k in range(1, G) if rng2.random() < .5}
        cases2.append((cnt, G))
    js = pg.evaluate("cs => cs.map(([c, G]) => [__v2.level.baseNeed(c, G, n => n >= 3 ? Math.floor(n * 2 / 5) : 0), __v2.level.baseNeed(c, G, n => Math.floor(n / 3))])", [[{str(k): v for k, v in c.items()}, G] for c, G in cases2])
    py = [[need_py(c, G, lambda n: (2 * n) // 5 if n >= 3 else 0), need_py(c, G, lambda n: n // 3)] for c, G in cases2]
    check(js == py, 'oggetti base che servono per arrivare all\'obiettivo (solo merge da 5 e solo da 3): uguali al riferimento su 300 casi')
    lv1 = pg.evaluate("(() => { const b = __v2.S(); const keep = JSON.stringify(b); __v2.set(S => { S.play = 1; S.grid = Array(64).fill(-1); }); const r = []; for (let k = 0; k < 3; k++) for (let j = 0; j < 17; j++) __v2.S().grid[k * 17 + j] = k * 12; r.push(__v2.level.targets()); __v2.set(S => Object.assign(S, JSON.parse(keep))); return r[0]; })()")
    check(185 <= lv1['t3'] <= 240 and lv1['t2'] == int(lv1['t3'] * 1.3 + .5) and 110 <= lv1['tune'] <= 150, f"livello 1 con 17 oggetti base per catena: ★★★ entro {lv1['t3']} mosse (solo merge da 3), ★★ entro {lv1['t2']}")
    pg.evaluate("__v2.set(S => { S.taps = 0; })")
    pg.screenshot(path=os.path.join(SHOTS, 'fase2_barra.png'))

    # ---------- un livello alla volta: rigiocare, terminare con doppia conferma ----------
    pg.evaluate("__v2.set(S => { S.stars = {1: 1}; })")
    before = S(pg); pg.evaluate("__v2.tab('garden')")
    pg.locator('[data-node="3"]').click(force=True); pg.wait_for_timeout(100)
    check(S(pg)['play'] == 2 and 'bloccato' in pg.locator('#toast').inner_text(), 'tappa bloccata: non si apre e lo dice')
    pg.locator('[data-node="1"]').click(force=True); pg.wait_for_timeout(100)
    check(S(pg)['play'] == 2 and S(pg)['grid'] == before['grid'] and 'Prima finisci il livello 2' in pg.locator('#toast').inner_text(),
          'con il livello 2 in corso il livello 1 non si apre: prima lo finisci o lo termini')
    pg.locator('[data-node="2"]').click(force=True); pg.wait_for_timeout(100)
    check(pg.evaluate("document.getElementById('game').classList.contains('on')") and S(pg)['grid'] == before['grid'], 'tocco sulla tappa in corso: torni al tuo tabellone')
    pg.locator('[data-quit]').click(); pg.wait_for_timeout(80); t1_ = pg.locator('#confirm h3').inner_text()
    pg.locator('#confirm [data-c="no"]').click(); pg.wait_for_timeout(80)
    ok_cancel = S(pg)['play'] == 2 and not pg.locator('#confirm').is_visible()
    pg.locator('[data-quit]').click(); pg.wait_for_timeout(80); pg.locator('#confirm [data-c="yes"]').click(); pg.wait_for_timeout(150)
    t2_ = pg.locator('#confirm h3').inner_text(); mid_ = S(pg)['play']
    pg.locator('#confirm [data-c="yes"]').click(); pg.wait_for_timeout(250); s = S(pg)
    check('Terminare il livello 2' in t1_ and ok_cancel and t2_ == 'Sei sicuro?' and mid_ == 2 and s['play'] == 0 and s['stars'] == {'1': 1} and s['level'] == 2
          and pg.evaluate("document.getElementById('garden').classList.contains('on')"), f'Termina: con "Annulla" non succede niente; servono due conferme, poi si torna alla mappa (stelle restano)')
    pg.locator('[data-node="1"]').click(force=True); pg.wait_for_timeout(150); s = S(pg)
    re_ok = s['play'] == 1 and s['level'] == 2 and sum(1 for x in s['tile'] if x in (1, 2)) == 51 and abs(s['tune'] - 60) <= 10 and s['taps'] == 0
    check(re_ok and pg.evaluate("document.getElementById('game').classList.contains('on')") and 'Rigiochi' in pg.locator('#toast').inner_text() and 're' in pg.locator('#goal .lv').get_attribute('class'),
          'senza un livello in corso, tocco sulla tappa 1: la rigiochi su un tabellone nuovo')
    setup(pg, board(A5=[0], B5=[1], C4=[40, 41, 63]), extra='S.taps = 150; S.t3 = 130; S.t2 = 170;')
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 41)); ptxt = ''
    for _ in range(80):
        if pg.evaluate("__v2.party()"):
            t_ = pg.locator('#party').inner_text()
            if 'completato' in t_: ptxt = t_; pstars = pg.evaluate("document.querySelector('#party .big3').dataset.stars"); break
            pg.locator('#party').click()
        pg.wait_for_timeout(60)
    check('Livello 1 completato' in ptxt and pstars == '2' and 'Nuovo record' in ptxt, f'livello rigiocato con 150 mosse: 2 stelle, nuovo record ({ptxt.splitlines()[:2]})')
    if pg.evaluate("__v2.party()"): pg.locator('#party').click()
    pg.wait_for_timeout(300); s = S(pg)
    check(s['play'] == 0 and s['stars'] == {'1': 2} and pg.evaluate("document.getElementById('garden').classList.contains('on')"),
          'finito il livello rigiocato si torna alla mappa; record della tappa 1 = 2 stelle')
    check(pg.locator('[data-node="1"] .st3 img.on').count() == 2, 'la stradina mostra le stelle nuove')
    pg.locator('[data-node="2"]').click(force=True); pg.wait_for_timeout(200); s = S(pg)
    check(s['play'] == 2 and sum(1 for x in s['tile'] if x in (1, 2)) == 51, 'poi scegli di nuovo il livello 2 (tabellone nuovo)')
    pg.evaluate("__v2.tab('game')")
    pg.evaluate("__v2.set(S => { S.grid[20] = 2; S.tile[20] = 0; })")

    # ---------- consegne ----------
    pg.evaluate("__v2.tab('game')")
    setup(pg, board(A2=[40], B2=[41], C2=[42]), extra="S.taps = 100; S.hintOrder = 0; S.orders = [{items: [1], r: {c: 10}}, {items: [13, 25], r: {e: 3}}];")
    c0, e0 = S(pg)['coins'], S(pg)['energy']
    ready = pg.locator('.ord.ready').count(); go_ = pg.locator('.ord.ready .go').count(); hint_ = pg.locator('#toast').inner_text()
    pg.locator('[data-ord="0"]').click(force=True); pg.wait_for_timeout(100); s = S(pg)
    flying = pg.locator('[data-fx="guadagno-coins"]').count(); lag = pg.locator('#cNum').inner_text()
    ok1 = s['coins'] == c0 + 10 and s['grid'][40] == EMPTY and s['orders'][0].get('wait')
    pg.wait_for_timeout(1500)
    check(flying >= 3 and lag == str(c0) and pg.locator('#cNum').inner_text() == str(c0 + 10), f'le monete volano dal bigliettino al contatore, che sale quando arrivano ({flying} monete, {lag} → {pg.locator("#cNum").inner_text()})')
    pg.locator('[data-ord="1"]').click(force=True); pg.wait_for_timeout(100); s = S(pg)
    ok2 = s['energy'] == e0 + 3 and s['grid'][41] == EMPTY and s['grid'][42] == EMPTY
    check(ready == 2 and go_ == 2 and 'Consegna pronta' in hint_ and ok1 and ok2, f'consegne: quando hai gli oggetti sul tabellone il bigliettino salta con "Consegna!" (la prima volta un messaggio lo spiega); toccandolo li consegni e ricevi il premio ({ready}, {ok1}, {ok2})')
    check(s['taps'] == 100 - 3 - 5, f"le mosse spese per le consegne si tolgono dal contatore delle stelle (100 − 3 − 5 = {s['taps']})")
    cd_ = pg.locator('[data-ord="0"] .cd').inner_text()
    pg.locator('[data-ord="0"]').click(force=True); pg.wait_for_timeout(100)
    check(cd_ in ('20:00', '19:59', '19:58') and 'tra' in pg.locator('#toast').inner_text() and S(pg)['coins'] == c0 + 10, f'dopo la consegna il bigliettino è vuoto con il conto alla rovescia di 20 minuti ({cd_})')
    pg.evaluate("__v2.time.shift(20 * 60000 + 1000)"); pg.wait_for_timeout(1300); s = S(pg)
    check(all(o.get('items') and all(3 <= x % 12 + 1 <= 5 for x in o['items']) for o in s['orders']), f"dopo 20 minuti arrivano consegne nuove, al livello 2 con oggetti dal 3º al 5º ({s['orders']})")
    pg.evaluate(f"__v2.set(S => {{ S.orders[0] = {{items: [{code('A4')}], r: {{c: 20}}}}; }})"); c1 = S(pg)['coins']
    pg.locator('[data-ord="0"]').click(force=True); pg.wait_for_timeout(100)
    check(S(pg)['coins'] == c1 and 'Ti manca: Fiore' in pg.locator('#toast').inner_text(), 'consegna senza gli oggetti: non parte e dice cosa manca')
    mk = pg.evaluate("[1,2,3,4,5,6,7,8].map(lv => Array.from({length: 150}, () => __v2.orders.make(lv)))")
    bad_o = 0
    for lv, lst in enumerate(mk, 1):
        G = 4 + lv; hi = min(5, G - 1); lo = 3
        for o in lst:
            v = int(sum(2.5 ** (x % 12) for x in o['items']) + .5)
            r = o['r']
            ok = 1 <= len(o['items']) <= 2 and all(lo <= x % 12 + 1 <= hi for x in o['items']) and r.get('e') == 2 * v and r.get('c') == v
            bad_o += not ok
    check(bad_o == 0, f'consegne dei livelli 1–8: 1 o 2 oggetti dal 3º al 5º (mai l\'obiettivo); premio = il doppio delle mosse in cariche più le monete ({bad_o} sbagliate su 1200)')

    # ---------- poteri ----------
    cls = pg.evaluate("[...document.querySelectorAll('[data-pw]')].map(b => b.className)")
    pg.locator('[data-pw="magnet"]').click(); pg.wait_for_timeout(80)
    check(len(cls) == 4 and pg.evaluate("[...document.querySelectorAll('[data-pw]')].map(b => b.dataset.pw)") == ['rake', 'shears', 'transform', 'magnet'] and 'lock' not in cls[0] and all('lock' in c for c in cls[1:]) and 'livello 7' in pg.locator('#toast').inner_text(),
          f'poteri in alto in ordine di sblocco: Rastrello aperto, Cesoia, Trasfigurazione e Calamita col lucchetto (livelli 3, 5, 7)')
    setup(pg, board(A1=[9, 40]), [2] * 24 + [1] * 8 + [0] * 32); cov = 9; s = S(pg)
    u0 = s['unlocked']
    pg.locator('[data-pw="rake"]').click(); pg.wait_for_timeout(50)
    aim = pg.evaluate("document.getElementById('boardWrap').classList.contains('aiming')")
    pg.mouse.click(*cell_xy(pg, cov)); pg.wait_for_timeout(200); s = S(pg)
    check(aim and s['tile'][cov] == 0 and s['powers']['rake'] == 2 and s['unlocked'] == u0 + 1 and all(s['tile'][k] != 2 for k in nbs(cov)),
          'Rastrello: tocchi una tessera coperta e sparisce, le coperte accanto diventano trasparenti, la ricarica si accorcia')
    setup(pg, board(A4=[12], A2=[11]), [2] * 24 + [1] * 8 + [0] * 32)
    pg.locator('[data-pw="rake"]').click(); pg.mouse.click(*cell_xy(pg, 12)); pg.wait_for_timeout(150)
    tbig = pg.locator('#toast').inner_text(); s = S(pg)
    check(s['tile'][12] == 2 and s['powers']['rake'] == 2 and 'troppo grande' in tbig, f'Rastrello: non libera le tessere sopra i pezzi a 1 o 2 gradini dall\'obiettivo (al livello 2: dal 4º in su) ({tbig})')
    pg.mouse.click(*cell_xy(pg, 11)); pg.wait_for_timeout(150); s = S(pg)
    check(s['tile'][11] == 0 and s['powers']['rake'] == 1, 'sopra un pezzo piccolo invece sì')
    pg.evaluate("__v2.set(S => { S.level = 7; S.powers = {rake: 2, shears: 1, transform: 2, magnet: 1}; })")
    setup(pg, board(A1=[30], A3=[20]))
    pg.locator('[data-pw="shears"]').click(); pg.mouse.click(*cell_xy(pg, 30)); pg.wait_for_timeout(100)
    tb_ = pg.locator('#toast').inner_text()
    pg.mouse.click(*cell_xy(pg, 20)); pg.wait_for_timeout(350); s = S(pg)
    a2 = [i for i in range(SIZE) if s['grid'][i] == code('A2')]
    check('base' in tb_ and len(a2) == 2 and 20 in a2 and any(i in nbs(20) for i in a2 if i != 20) and code('A3') not in s['grid'] and s['powers']['shears'] == 0,
          f'Cesoia: un oggetto base non si divide; la Piantina diventa 2 Germogli, il secondo accanto ({a2})')
    setup(pg, board(A3=[0, 7, 56, 63]))
    pg.locator('[data-pw="magnet"]').click(); pg.mouse.click(*cell_xy(pg, 0)); pg.wait_for_timeout(300); s = S(pg)
    pos = [i for i in range(SIZE) if s['grid'][i] == code('A3')]
    grp_, seen_ = [0], {0}
    for q in grp_:
        for nn in nbs(q):
            if nn not in seen_ and s['grid'][nn] == code('A3'): seen_.add(nn); grp_.append(nn)
    check(len(pos) == 4 and len(grp_) == 4 and s['powers']['magnet'] == 0, f'Calamita: i 4 pezzi uguali sparsi agli angoli si mettono vicino a quello toccato ({pos})')
    setup(pg, board(A5=[20]), extra="S.found = Object.assign(S.found, {A5: 1, B5: 1, C5: 1});")
    pg.locator('[data-pw="transform"]').click(); pg.mouse.click(*cell_xy(pg, 20)); pg.wait_for_timeout(100)
    t0_ = pg.locator('#toast').inner_text(); n0 = S(pg)['powers']['transform']
    check('stesso gradino' in t0_ and n0 == 2 and S(pg)['grid'][20] == code('A5'), f'Trasfigurazione senza un 5º di un\'altra catena sul tabellone: non va e lo dice ({t0_})')
    setup(pg, board(A5=[20], B5=[45], C5=[47]))
    pg.mouse.click(*cell_xy(pg, 20)); pg.wait_for_timeout(150)
    opts = pg.evaluate("[...document.querySelectorAll('.tfChoose [data-tf]')].map(b => +b.dataset.tf)")
    pg.locator(f'.tfChoose [data-tf="{code("C5")}"]').click(); pg.wait_for_timeout(200); s = S(pg)
    check(sorted(opts) == [code('B5'), code('C5')] and s['grid'][20] == code('C5') and s['powers']['transform'] == 1,
          f'Trasfigurazione: con Muretto e Secchio sul tabellone si sceglie; la Pianta fiorita diventa un Secchio ({opts})')
    setup(pg, board(A3=[20], B3=[44]), extra="S.found = Object.assign(S.found, {B3: 1});")
    pg.locator('[data-pw="transform"]').click(); pg.mouse.click(*cell_xy(pg, 20)); pg.wait_for_timeout(200); s = S(pg)
    check(s['grid'][20] == code('B3') and s['powers']['transform'] == 0 and pg.locator('.tfChoose').count() == 0, 'con una sola scelta si trasforma subito (Piantina → Due mattoni)')
    pg.evaluate("__v2.set(S => { S.level = 2; })")

    # ---------- shop (gratis per le prove) ----------
    pg.evaluate("__v2.tab('shop')"); pg.wait_for_timeout(100)
    s = S(pg); e0, c0, r0, tp0 = s['energy'], s['coins'], s['powers']['rake'], s['taps']
    setup(pg, extra='S.energy = 150;')
    pg.evaluate("__v2.tab('shop')"); e0 = 150
    free_txt = pg.locator('#shop .free').inner_text()
    pg.locator('[data-buy-item="e20"]').click(); pg.locator('[data-buy-power="rake"]').click(); pg.locator('[data-buy-item="baseB"]').click()
    pg.wait_for_timeout(200); s = S(pg)
    b1 = sum(1 for x in s['grid'] if x == code('B1'))
    check('gratis' in free_txt and s['energy'] == 170 and s['coins'] == c0 and s['powers']['rake'] == r0 + 1 and b1 == 5 and s['taps'] == tp0 + 5 and pg.locator('[data-buy-item="trash"]').count() == 0,
          f'shop gratis: +20 cariche, +1 Rastrello, 5 argille (contano 5 mosse), monete non toccate; niente più "riapri il bidone"')
    check(pg.locator('#shop .btn[disabled]').count() == 3 and '0,99' in pg.locator('#shop').inner_text(), 'gemme con soldi veri: si vedono ma arrivano con gli store')
    pg.wait_for_timeout(1600); e1 = S(pg)['energy']; pg.locator('[data-buy-item="e100"]').click(); pg.wait_for_timeout(120)
    fl = pg.locator('[data-fx="guadagno-energy"]').count(); shown_ = pg.locator('#shop [data-cnt="energy"] b').inner_text(); pg.wait_for_timeout(1600)
    check(pg.locator('#shop [data-cnt]').count() == 3 and fl >= 3 and shown_ == str(e1) and pg.locator('#shop [data-cnt="energy"] b').inner_text() == '270' and pg.locator('#toast').is_visible(),
          f'nello shop si vedono monete, cariche e gemme; comprando, le cariche volano al contatore e il messaggio si vede ({fl}, {shown_})')
    dis = pg.evaluate("[...document.querySelectorAll('[data-buy-item=\"e20\"], [data-buy-item=\"e100\"]')].map(b => [b.disabled, b.textContent])")
    check(S(pg)['energy'] == 270 and e1 == 170 and all(d and 'piene' in t for d, t in dis), f'acquisti interi: 150 + 20 = 170, + 100 = 270; da 200 in su non si compra più ("Cariche piene") ({dis})')
    pg.evaluate("__v2.time.shift(30 * 60000)"); pg.wait_for_timeout(1100)
    check(S(pg)['energy'] == 270, 'sopra 200 la ricarica si ferma (dopo 30 minuti sempre 270)')
    pg.evaluate("__v2.set(S => { S.energy = 199; })"); pg.evaluate("__v2.tab('shop')"); pg.wait_for_timeout(80)
    pg.locator('[data-buy-item="e100"]').click(); pg.wait_for_timeout(100)
    check(S(pg)['energy'] == 299, 'con 199 cariche compri +100 e arrivi a 299')
    pg.evaluate("__v2.tab('game')"); pg.locator('[data-ord]').first.count()
    pg.evaluate("__v2.set(S => { S.orders = [{items: [1], r: {e: 50, c: 5}}, {items: [13], r: {e: 50, c: 5}}]; S.grid[40] = 1; S.tile[40] = 0; })")
    pg.locator('[data-ord="0"]').click(force=True); pg.wait_for_timeout(1500)
    pg.wait_for_timeout(1000)
    check(S(pg)['energy'] == 349 and pg.locator('#eVal').inner_text() == '349', f'anche i premi delle consegne arrivano interi (299 + 50) ({S(pg)["energy"]}, {pg.locator("#eVal").inner_text()})')
    pg.evaluate("__v2.tab('shop')")
    pg.screenshot(path=os.path.join(SHOTS, 'fase3_shop.png'), full_page=True)
    pg.evaluate("__v2.tab('game')")
    pg.evaluate("__v2.set(S => { S.grid[20] = 2; S.tile[20] = 0; })")

    # ---------- 3q) salvataggio ----------
    pg.evaluate("__v2.set(S => { S.tile[63] = 3; S.grid[63] = -1; })")     # tabellone con la compostiera, come nel gioco
    before = S(pg); pg.reload(); pg.wait_for_load_state('networkidle'); after = S(pg)
    check(all(before[k] == after[k] for k in ('grid', 'tile', 'bag', 'coins', 'unlocked', 'found', 'level', 'play', 'stars', 'taps', 't3', 't2', 'orders', 'powers', 'score', 'scores', 'trashAt')), 'dopo aver ricaricato la pagina tutto è come prima')

    pg.evaluate("__v2.set(S => { S.bag = [25, -1, 26]; S.grid.fill(-1); S.tile.fill(0); })")
    pg.evaluate("localStorage.setItem(__v2.K.KEY, JSON.stringify(__v2.S()))"); pg.reload(); pg.wait_for_load_state('networkidle'); s = S(pg)
    check(s['bag'] == [] and s['grid'].count(25) == 1 and s['grid'].count(26) == 1, 'salvataggio con lo zaino pieno: lo zaino sparisce e i suoi pezzi vanno sul tabellone')
    pg.evaluate("__v2.set(S => { S.tile[63] = 1; S.grid[63] = 27; S.tiles0 = 51; S.tile[62] = 0; S.grid[62] = -1; })")
    pg.evaluate("localStorage.setItem(__v2.K.KEY, JSON.stringify(__v2.S()))"); pg.reload(); pg.wait_for_load_state('networkidle'); s = S(pg)
    check(s['tile'][63] == 3 and s['grid'][63] == EMPTY and s['grid'].count(27) == 1 and s['tiles0'] == 50, 'salvataggio di prima: la casella in basso a destra diventa la compostiera e il suo pezzo va in una casella libera')
    pg.evaluate("__v2.set(S => { S.grid[20] = 2; S.tile[20] = 0; })")

    # ---------- 3r-s) tocco e Collezione ----------
    pg.locator('[data-cell="20"]').click(); pg.wait_for_timeout(100)
    check('Piantina' in pg.locator('#toast').inner_text(), 'tocco su un pezzo: nome, catena e gradino')
    pg.locator('.tabs [data-tab="coll"]').click(); pg.wait_for_timeout(150)
    nf = pg.locator('[data-found]').count(); nh = pg.locator('[data-hidden]').count()
    check(nf + nh == 36 and nf == len(S(pg)['found']) and pg.locator('[data-hidden] .q').first.inner_text() == '?', f'Collezione: {nf} scoperti, {nh} nascosti con "?"')
    pg.screenshot(path=os.path.join(SHOTS, 'fase1_collezione.png'), full_page=True)
    pg.locator('.tabs [data-tab="game"]').click()

    # ---------- 2) trascinamenti a caso: esito = anteprima ----------
    rng = random.Random(11); mism = 0; done = 0; merged = 0
    g, t = rand_board(rng, fill=.6, kinds=2); setup(pg, g, t)
    for k in range(70):
        s = S(pg)
        srcs = [i for i in range(SIZE) if s['grid'][i] != EMPTY and s['tile'][i] == 0]
        if not srcs: break
        si = rng.choice(srcs); same = [i for i in range(SIZE) if s['grid'][i] == s['grid'][si] and i != si]
        ti = rng.choice(same) if same and rng.random() < .5 else rng.randrange(SIZE)
        exp = pg.evaluate("([si, ti]) => { const p = __v2.logic.plan(__v2.S(), 'board', si, ti); return p ? [p.g, p.t] : null; }", [si, ti])
        if k % 5 == 0: touch_drag(cdp, cell_xy(pg, si), cell_xy(pg, ti))
        else: mouse_drag(pg, cell_xy(pg, si), cell_xy(pg, ti))
        wait_idle(pg); s2 = S(pg)
        got = [s2['grid'], s2['tile']]
        if exp is None: ok = got == [s['grid'], s['tile']]
        else: ok = got == exp; merged += exp[0] != s['grid'] and sum(1 for x in exp[0] if x != EMPTY) < sum(1 for x in s['grid'] if x != EMPTY)
        mism += not ok; done += 1
    check(mism == 0, f'{done} trascinamenti veri a caso (mouse e dito): esito uguale all\'anteprima ({merged} con fusioni)')

    # ---------- dopo il livello 8: si sblocca il mondo 2 ----------
    setup(pg, board(A12=[0], B12=[1], C12=[2]), extra='S.level = 8; S.play = 8; S.done = false; S.taps = 0;')
    pg.evaluate("__v2.level.check()")
    try: pg.wait_for_function("__v2.party()", timeout=3000); t8 = pg.locator('#party').inner_text()
    except Exception: t8 = ''
    if pg.evaluate("__v2.party()"): pg.locator('#party').click()
    pg.wait_for_timeout(1200); s = S(pg)
    pg.evaluate("__v2.tab('game')")
    check('Mondo 1 completato' in t8 and 'mondo 2' in t8 and s['done'] and s['stars'].get('8') == 3 and 'Mondo 2 in arrivo' in pg.locator('#goal').inner_text(),
          f'dopo il livello 8: "Mondo 1 completato!", si sblocca il mondo 2 ({t8.splitlines()[:2]})')

    # ---------- salvataggio della Fase 1: si continua da dove eri ----------
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('semeV2.save')); s.v = 3; s.level = 3; s.done = false;
      ['play', 'boards', 'stars', 'taps', 't3', 't2'].forEach(k => delete s[k]); localStorage.setItem('semeV2.save', JSON.stringify(s));
      Storage.prototype.setItem = () => {}; }""")   # niente salvataggio all'uscita: deve restare quello della Fase 1
    pg.reload(); pg.wait_for_load_state('networkidle'); s = S(pg)
    check(s['v'] == 4 and s['play'] == 3 and s['level'] == 3 and s['stars'] == {'1': 1, '2': 1} and s['t3'] > 0, 'il salvataggio della Fase 1 si apre: stesso livello, quelli passati con 1 stella')
    pg.evaluate("__v2.set(S => { S.done = false; S.level = 2; S.play = 2; S.stars = {1: 2}; })")

    # ---------- telefono ----------
    pg.goto(URL); pg.wait_for_load_state('networkidle')
    check(not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), 'niente scorrimento orizzontale sul telefono')
    check(not pg.locator('#dev').is_visible(), 'barra dev nascosta sul telefono')
    bb = pg.locator('#board').bounding_box(); gb = pg.locator('#gen').bounding_box()
    eb = pg.locator('#energy').bounding_box()
    check(abs(bb['width'] - bb['height']) <= 1 and eb['y'] + eb['height'] <= 844 - 56, f'tabellone quadrato ({bb["width"]:.0f}), cesta e timer visibili sopra le schede')
    pg.locator('.tabs [data-tab="info"]').click()
    import re as _re
    check(bool(_re.match(r'Versione del \d\d/\d\d/\d{4}, \d\d:\d\d UTC', pg.locator('#ver').inner_text())), 'versione in Info: ' + pg.locator('#ver').inner_text())
    pg.locator('.tabs [data-tab="game"]').click()
    pg.screenshot(path=os.path.join(SHOTS, 'fase1_telefono.png'))
    check(not errs, 'nessun errore nella pagina ' + (str(errs[:3]) if errs else ''))

    # ---------- dev ----------
    pd = br.new_page(viewport={'width': 1280, 'height': 900}); pd.goto(URL.replace('?debug=1', '?dev=1')); pd.wait_for_load_state('networkidle')
    check(pd.locator('#dev').is_visible() and pd.locator('#pal img').count() == 36, 'barra dev con ?dev=1 (36 pezzi per il pennello)')
    pd.close()

    # ---------- telefono con il gioco di oggi già installato ----------
    c2 = br.new_context(viewport={'width': 390, 'height': 844}); p2 = c2.new_page(); e2 = []
    p2.on('pageerror', lambda e: e2.append(str(e)))
    p2.goto(f'http://127.0.0.1:{port}/mergetest/')
    scope = p2.evaluate("() => Promise.race([navigator.serviceWorker.register('sw.js', {updateViaCache: 'none'}).then(() => navigator.serviceWorker.ready).then(r => r.scope), new Promise(r => setTimeout(() => r(null), 20000))])")
    p2.goto(URL); p2.wait_for_load_state('networkidle'); p2.reload(); p2.wait_for_load_state('networkidle')
    ok2 = p2.evaluate("!!navigator.serviceWorker.controller && !!window.__v2 && +document.getElementById('crust').dataset.rock == 51")
    check(bool(scope) and ok2 and not e2, 'con il service worker del gioco di oggi attivo la v2 si apre e funziona')
    c2.close(); br.close()

st = subprocess.run(['git', '-C', REPO, 'status', '--porcelain'], capture_output=True, text=True).stdout.split('\n')
outside = [l for l in st if l.strip() and not l[3:].startswith('v2/')]
check(not outside, 'il gioco di oggi non è toccato (modifiche solo in v2/) ' + (str(outside) if outside else ''))
httpd.shutdown()
print('\nRISULTATO:', 'TUTTO OK' if not fails else f'{len(fails)} problemi')
sys.exit(1 if fails else 0)
