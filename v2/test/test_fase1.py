"""Test della Fase 1 (nucleo). Uso: python3 v2/test/test_fase1.py [cartella_screenshot]
1) regola delle fusioni: il gioco confrontato con un'implementazione indipendente in Python (casi a caso, con tessere);
2) trascinamenti veri (mouse e dito) a caso: l'esito sul tabellone deve essere quello previsto dall'anteprima;
3) scenari: partita nuova, cesta, spostamento, scambio, presa su tutto il quadrato, fusione solo lasciando SOPRA un uguale
   (accanto si sposta e basta), 3/4/5 uguali, combo, 12º pezzo, tessere, ricarica più corta, cariche ad app chiusa,
   compostiera (niente zaino), salvataggio, Collezione, tocco, telefono, gioco di oggi installato.
4) Mondo a zone (29/11 sera): tabellone unico con la scala di coppie nascoste, compiti del giardino con le scene prima/dopo delle zone,
   zona completata con il regalo, poteri alle zone 3/5/7 (Cesoia, Trasfigurazione, Calamita), mondo completato,
   salvataggi dei livelli che diventano zone, shop gratis per le prove, punteggio, guadagni che volano ai contatori."""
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
def reload_game(pg):                 # il gioco si apre sul giardino: per le prove sul tabellone si passa alla scheda Gioco
    pg.reload(); pg.wait_for_load_state('networkidle'); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(60)

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text))
    pg.goto(URL); pg.wait_for_load_state('networkidle')
    start_g = pg.evaluate("document.getElementById('garden').classList.contains('on')") and pg.locator('#gpanel [data-play]').count() == 1 and pg.locator('#gpanel [data-task]').count() == 3
    pg.locator('#gpanel [data-play]').click(); pg.wait_for_timeout(150)
    check(start_g and pg.evaluate("document.getElementById('game').classList.contains('on')"), 'si parte dal giardino (i 3 compiti della zona e il tasto Gioca); Gioca porta al tabellone')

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

    # ---------- 3a) partita nuova: zona 1 e tabellone del mondo ----------
    s = S(pg); tiled = [i for i in range(SIZE) if s['tile'][i] in (1, 2)]
    check(s['v'] == 5 and s['zone'] == 1 and s['tasks'] == {} and pg.evaluate("__v2.world.goals()") == ['A5', 'B5', 'C5'], 'zona 1: i compiti chiedono gli oggetti del 5º gradino delle tre catene')
    gt = pg.locator('#goal').inner_text()
    check(pg.locator('#goal [data-task]').count() == 3 and "Zona 1 · L'ingresso" in gt and 'ricostruire il muretto' in gt and pg.locator('#sbar, .ord, [data-quit]').count() == 0,
          'sopra il tabellone "Zona 1 · L\'ingresso" con i 3 compiti; niente barra delle stelle, bigliettini o Termina')
    check(len(tiled) == 51 and s['tile'][63] == 3 and s['grid'][63] == EMPTY and pg.locator('[data-cell="63"] img.binImg').count() == 1, f'tabellone coperto all\'80% ({len(tiled)} su 64); la casella in basso a destra è la compostiera')
    from collections import Counter as _C
    per = _C('ABC'[s['grid'][i] // 12] for i in tiled)
    check(set(per) == {'A', 'B', 'C'} and min(per.values()) >= 13, f'pezzi nascosti delle tre catene in parti simili ({dict(per)})')
    paired = sum(1 for i in tiled if any(k in nbs(i) and k // N == i // N and s['grid'][k] == s['grid'][i] and s['tile'][k] in (1, 2) for k in nbs(i)))
    check(paired >= 44, f'sotto il cespuglio coppie di pezzi uguali in caselle vicine ({paired} su 51 hanno il loro uguale accanto)')
    dg = lambda i: ((i // N - 8.3) ** 2 + (i % N - 3.5) ** 2) ** .5
    srt = sorted(tiled, key=dg); near, far = srt[:17], srt[-17:]
    avg = lambda l: sum(s['grid'][i] % 12 + 1 for i in l) / len(l)
    glass_g = [s['grid'][i] % 12 + 1 for i in tiled if s['tile'][i] == 1]
    check(avg(far) > avg(near) + 4 and max(s['grid'][i] % 12 + 1 for i in tiled) == 11 and max(glass_g) <= 3,
          f'scala: vicino alla cesta gradini bassi, in fondo alti fino all\'11º (medie {avg(near):.1f} → {avg(far):.1f}; trasparenti all\'inizio fino al {max(glass_g)}º)')
    tunes = [s['tune']] + [pg.evaluate("__v2.world.build().tune") for _ in range(4)]
    check(all(10000 <= x <= 40000 for x in tunes), f'mondo tarato sulla somma dei vecchi livelli (22.935 mosse), coi gradini interi: {tunes}')
    def need_pairs_py(P, Q, rule, gift):
        def ok(x):
            carry = 0
            for k in range(1, 13):
                a = (x if k == 1 else 0) + carry; nxt = 0
                if k >= 5:
                    if a < 1: return False
                    a -= 1; a += gift
                u = min(P.get(k, 0), a); a -= u; nxt += u
                v = min(Q.get(k, 0), a // 2); a -= 2 * v; nxt += v
                carry = nxt + rule(a)
            return True
        lo, hi = 0, 1
        while not ok(hi): hi *= 2
        while lo < hi:
            m = (lo + hi) // 2
            if ok(m): hi = m
            else: lo = m + 1
        return lo
    rng2 = random.Random(5); cases2 = []
    for _ in range(200):
        P = {k: rng2.randrange(0, 3) for k in range(1, 12) if rng2.random() < .5}; Q = {k: 1 for k in range(1, 12) if rng2.random() < .15}
        cases2.append((P, Q, rng2.choice([0, 1])))
    js = pg.evaluate("cs => cs.map(([P, Q, g]) => [__v2.world.needPairs(P, Q, n => n >= 3 ? Math.floor(n * 2 / 5) : 0, g), __v2.world.needPairs(P, Q, n => Math.floor(n / 3), g)])",
                     [[{str(k): v for k, v in P.items()}, {str(k): v for k, v in Q.items()}, g] for P, Q, g in cases2])
    py = [[need_pairs_py(P, Q, lambda n: (2 * n) // 5 if n >= 3 else 0, g), need_pairs_py(P, Q, lambda n: n // 3, g)] for P, Q, g in cases2]
    check(js == py, 'oggetti base che servono per tutti i compiti, con le coppie nascoste e il regalo di zona: uguali al riferimento su 200 casi')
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
    pg.evaluate("__v2.set(S => { S.energy = 50; S.unlocked = 0; S.eAt = Date.now() - 25 * 60000 - 1000; })"); reload_game(pg)
    check(S(pg)['energy'] == 55, 'app chiusa per 25 minuti: +5 ⚡')
    pg.evaluate("__v2.set(S => { S.energy = 50; S.unlocked = 17; S.eAt = Date.now() - 20 * 60000 - 1000; })"); reload_game(pg)
    check(S(pg)['energy'] == 55 and pg.evaluate("__v2.time.rate()") == 240, 'con un terzo del tabellone scoperto (ricarica 4:00): 20 minuti = +5 ⚡')
    pg.evaluate("__v2.set(S => { S.energy = 198; S.eAt = Date.now() - 1000 * 60000; })"); reload_game(pg)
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

    # ---------- compiti del giardino ----------
    pg.evaluate("__v2.tab('game')")
    setup(pg, board(B5=[40], A4=[41]), extra="S.zone = 1; S.tasks = {}; S.done = false; S.score = 0; S.gifts = []; S.powers = {shears: 0, transform: 0, magnet: 0}; S.found = Object.assign(S.found, {A5: 1, B5: 1, C5: 1, A6: 1, B6: 1, C6: 1});")
    cards = pg.evaluate("[...document.querySelectorAll('#goal [data-task]')].map(b => b.className)")
    check('ready' in cards[1] and 'ready' not in cards[0] and 'ready' not in cards[2] and 'Fai!' in pg.locator('#goal [data-task="1"]').inner_text(),
          f'con il Muretto sul tabellone il compito "ricostruire il muretto" si illumina con "Fai!" ({cards})')
    pg.locator('#goal [data-task="0"]').click(); pg.wait_for_timeout(100)
    check('serve: Pianta fiorita' in pg.locator('#toast').inner_text() and S(pg)['tasks'] == {}, 'compito senza il suo oggetto: non parte e dice cosa serve')
    c0 = S(pg)['coins']
    pg.locator('#goal [data-task="1"]').click(); pg.wait_for_timeout(120)
    flying = pg.locator('[data-fx="volo"]').count()
    pg.wait_for_timeout(1700); s = S(pg)
    gon = pg.evaluate("document.getElementById('garden').classList.contains('on')")
    pg.wait_for_timeout(300)
    SC1 = "document.querySelector('.scene[data-zone=\"1\"]')"
    lay = pg.evaluate(f"[...{SC1}.querySelectorAll('img.sc')].map(i => [i.getAttribute('src').split('/').pop().split('?')[0], i.style.webkitMaskImage || i.style.maskImage || ''])")
    check(s['tasks'].get('1-1') and s['grid'][40] == EMPTY and flying >= 1 and gon and len(lay) == 2 and lay[0][0] == 'zona1_prima.webp' and lay[1][0] == 'zona1_dopo.webp' and 'zona1_m2.png' in lay[1][1] and 'Muretto ricostruito' in pg.locator('#toast').inner_text(),
          f'tocco sul compito: il Muretto vola via dal tabellone, si apre il giardino e nel disegno si scopre il "dopo" con la maschera del muretto ({[l[0] for l in lay]})')
    check(s['score'] == 500 and s['coins'] == c0 + 50 and '500' in pg.locator('#gPts').inner_text(), f"premio del compito: 100 punti e 10 monete per gradino (5º: +500 punti, +50 monete) ({s['score']}, {s['coins'] - c0})")
    needs = pg.evaluate(f"[...{SC1}.querySelectorAll('.need')].map(b => [b.dataset.task, b.querySelector('img').alt])")
    check(needs == [['0', 'Pianta fiorita'], ['2', 'Secchio']], f'sulle altre due parti della zona il fumetto con l\'oggetto che serve ({needs})')
    pg.evaluate(f"__v2.set(S => {{ S.grid[42] = {code('A5')}; }})"); pg.evaluate("__v2.tab('garden')"); pg.wait_for_timeout(80)
    rdy = pg.locator('.scene[data-zone="1"] .need[data-task="0"]').get_attribute('class')
    pg.locator('.scene[data-zone="1"] .hit[data-task="0"]').click(force=True); pg.wait_for_timeout(700); clouds = pg.locator('[data-fx="nuvola"]').count()
    pg.wait_for_timeout(1300); s = S(pg)
    check('ready' in rdy and s['tasks'].get('1-0') and s['grid'][42] == EMPTY, 'il compito si fa anche toccando la sua parte del disegno, quando l\'oggetto è pronto (il fumetto pulsa)')
    check(clouds >= 4 and pg.locator('[data-fx="nuvola"]').count() == 0, f'mentre l\'oggetto cambia, una nuvoletta lo copre e poi sparisce ({clouds} nuvole)')
    pg.evaluate(f"__v2.set(S => {{ S.grid[43] = {code('C5')}; }})"); pg.evaluate("__v2.tab('garden')"); pg.wait_for_timeout(80)
    pg.locator('#gpanel [data-task="2"]').click(); texts = []
    for _ in range(80):
        if pg.evaluate("__v2.party()"):
            texts.append(pg.locator('#party').inner_text()); break
        pg.wait_for_timeout(60)
    zt = texts[0] if texts else ''
    zpic = pg.locator('#party img.zpic').get_attribute('src') or ''
    check("Zona completata: L'ingresso" in zt and 'Il vialetto' in zt and 'Regalo' in zt and pg.locator('#party .goals.gift img').count() == 3 and 'zona1_dopo' in zpic,
          f'fatti i 3 compiti: la zona diventa tutta "dopo", festa "Zona completata" con il disegno, si apre la zona dopo e arriva il regalo ({zt.splitlines()[:2]})')
    pg.locator('#party').click(); pg.wait_for_timeout(600); s = S(pg)
    gifts = sorted('ABC'[x // 12] + str(x % 12 + 1) for i, x in enumerate(s['grid']) if x != EMPTY and s['tile'][i] == 0)
    check(s['zone'] == 2 and gifts == ['A4', 'A5', 'B5', 'C5'] and s['gifts'] == [], f'regalo del giardiniere sul tabellone: un 5º per catena ({gifts})')
    lay = pg.evaluate(f"[...{SC1}.querySelectorAll('img.sc')].map(i => [i.getAttribute('src').split('/').pop().split('?')[0], i.style.webkitMaskImage || i.style.maskImage || ''])")
    g2 = pg.evaluate("""(() => { const z2 = document.querySelector('.scene[data-zone="2"]'), f = document.querySelector('[data-fog]');
      return [!!z2 && z2.classList.contains('ph'), z2 ? z2.querySelectorAll('.need').length : 0, f ? f.dataset.fog : '', document.querySelectorAll('.scene').length]; })()""")
    check(lay == [['zona1_dopo.webp', '']] and g2 == [True, 3, '3', 2] and 'Zona 2 di 8' in pg.locator('.ghead').inner_text(),
          f'giardino: zona 1 tutta sistemata, sopra la zona 2 in corso (prato con le aiuole finché manca il disegno), più su la nebbia sulla zona 3 ({lay}, {g2})')
    gfit = pg.evaluate("""(() => { const g = document.getElementById('garden').getBoundingClientRect(), t = document.querySelector('.tabs').getBoundingClientRect(), p = document.getElementById('gpanel').getBoundingClientRect(),
      h = document.querySelector('.ghead').getBoundingClientRect(), c = document.getElementById('gcol').getBoundingClientRect();
      const vis = [...document.querySelectorAll('.scene[data-zone="2"] .need')].every(e => { const r = e.getBoundingClientRect(); return r.top >= h.bottom - 4 && r.bottom <= p.top + 4 && r.left >= 0 && r.right <= innerWidth; });
      return [vis, Math.round(g.bottom - t.top), g.top, Math.round(g.width - innerWidth), Math.round(c.width - Math.min(innerWidth, 600)), p.bottom <= g.bottom]; })()""")
    check(gfit[0] and gfit[1] == 0 and gfit[2] == 0 and gfit[3] == 0 and gfit[4] == 0 and gfit[5], f'giardino a pagina intera, si apre sulla zona di adesso con i fumetti visibili sopra il pannello dei compiti ({gfit})')
    pg.screenshot(path=os.path.join(SHOTS, 'fase2_giardino.png'))
    sc_end = pg.evaluate("(() => { const s = document.getElementById('gscroll'); s.scrollTop = 1e6; const r = document.querySelector('.scene[data-zone=\"1\"]').getBoundingClientRect(), p = document.getElementById('gpanel').getBoundingClientRect(); return Math.round(r.bottom - p.top); })()")
    check(sc_end <= 0, f'scorrendo in fondo, la zona 1 si vede tutta sopra il pannello ({sc_end})')
    pg.locator('[data-fog]').click(); ft = pg.locator('#toast').inner_text()
    check('Le aiuole' in ft and 'zona 2' in ft, f'tocco sulla nebbia: dice quando si apre la zona ({ft})')
    imgs = pg.evaluate("[...document.querySelectorAll('img[data-ui], #garden img, #tabGen')].map(i => [i.getAttribute('src'), i.complete && i.naturalWidth > 0])")
    check(imgs and all(ok for _, ok in imgs) and any('zona1_dopo.webp' in u for u, _ in imgs),
          f'icone e disegni del giardino caricati ({len(imgs)} immagini)')
    pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(80)
    check("Zona 2 · Il vialetto" in pg.locator('#goal').inner_text() and pg.evaluate("__v2.world.goals()") == ['A6', 'B6', 'C6'], 'sul tabellone ora i compiti della zona 2 (oggetti del 6º)')
    pg.evaluate("__v2.set(S => { [0, 1, 2].forEach(c => { S.tasks['2-' + c] = Date.now(); }); })"); pg.evaluate("__v2.task.complete(2)")
    ptx = []
    for _ in range(4):
        if not pg.evaluate("__v2.party()"): break
        ptx.append(pg.locator('#party').inner_text()); pg.locator('#party').click(); pg.wait_for_timeout(150)
    s = S(pg)
    check(any('Zona completata: Il vialetto' in x for x in ptx) and any('Nuovo potere: Cesoia' in x for x in ptx) and s['powers'] == {'shears': 3, 'transform': 0, 'magnet': 0} and s['zone'] == 3,
          f'finita la zona 2 si apre la 3 e si sblocca la Cesoia con 3 usi ({[x.splitlines()[0] for x in ptx]})')

    # ---------- poteri ----------    # ---------- poteri ----------
    cls = pg.evaluate("[...document.querySelectorAll('[data-pw]')].map(b => b.className)")
    pg.locator('[data-pw="magnet"]').click(); pg.wait_for_timeout(80)
    check(len(cls) == 3 and pg.evaluate("[...document.querySelectorAll('[data-pw]')].map(b => b.dataset.pw)") == ['shears', 'transform', 'magnet'] and 'lock' not in cls[0] and all('lock' in c for c in cls[1:]) and 'zona 7' in pg.locator('#toast').inner_text(),
          f'poteri in alto in ordine di sblocco (niente più Rastrello): Cesoia aperta alla zona 3, Trasfigurazione e Calamita col lucchetto (zone 5, 7)')
    pg.evaluate("__v2.set(S => { S.zone = 7; S.powers = {shears: 1, transform: 2, magnet: 1}; })")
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
    pg.evaluate("__v2.set(S => { S.zone = 3; })")

    # ---------- shop (gratis per le prove) ----------
    pg.evaluate("__v2.tab('shop')"); pg.wait_for_timeout(100)
    s = S(pg); e0, c0, r0 = s['energy'], s['coins'], s['powers']['shears']
    setup(pg, extra='S.energy = 150;')
    pg.evaluate("__v2.tab('shop')"); e0 = 150
    free_txt = pg.locator('#shop .free').inner_text()
    pg.locator('[data-buy-item="e20"]').click(); pg.locator('[data-buy-power="shears"]').click(); pg.locator('[data-buy-item="baseB"]').click()
    pg.wait_for_timeout(200); s = S(pg)
    b1 = sum(1 for x in s['grid'] if x == code('B1'))
    check('gratis' in free_txt and s['energy'] == 170 and s['coins'] == c0 and s['powers']['shears'] == r0 + 1 and b1 == 5 and pg.locator('[data-buy-item="trash"], [data-buy-power="rake"]').count() == 0,
          f'shop gratis: +20 cariche, +1 Cesoia, 5 argille, monete non toccate; niente Rastrello né "riapri il bidone"')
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
    pg.evaluate("__v2.tab('game')"); tb2 = [0] * SIZE; tb2[63] = 3
    setup(pg, board(A9=[57]), tb2, extra='S.energy = 299;')
    mouse_drag(pg, cell_xy(pg, 57), cell_xy(pg, 63)); wait_idle(pg); pg.wait_for_timeout(1500)
    check(S(pg)['energy'] == 319 and pg.locator('#eVal').inner_text() == '319', f'anche i premi arrivano interi sopra 200 (compostiera: 299 + 20) ({S(pg)["energy"]}, {pg.locator("#eVal").inner_text()})')
    pg.evaluate("__v2.tab('shop')")
    pg.screenshot(path=os.path.join(SHOTS, 'fase3_shop.png'), full_page=True)
    pg.evaluate("__v2.tab('game')")
    pg.evaluate("__v2.set(S => { S.grid[20] = 2; S.tile[20] = 0; })")

    # ---------- 3q) salvataggio ----------
    pg.evaluate("__v2.set(S => { S.tile[63] = 3; S.grid[63] = -1; })")     # tabellone con la compostiera, come nel gioco
    before = S(pg); reload_game(pg); after = S(pg)
    check(all(before[k] == after[k] for k in ('grid', 'tile', 'bag', 'coins', 'unlocked', 'found', 'zone', 'tasks', 'gifts', 'done', 'powers', 'score')), 'dopo aver ricaricato la pagina tutto è come prima')
    pg.evaluate("__v2.set(S => { S.tile[63] = 1; S.grid[63] = 27; S.tile[62] = 0; S.grid[62] = -1; })")
    pg.evaluate("localStorage.setItem(__v2.K.KEY, JSON.stringify(__v2.S()))"); reload_game(pg); s = S(pg)
    check(s['tile'][63] == 3 and s['grid'][63] == EMPTY and s['grid'].count(27) == 1, 'salvataggio senza compostiera: la casella in basso a destra lo diventa e il suo pezzo va in una casella libera')
    pg.evaluate("__v2.tab('game')")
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

    # ---------- dopo la zona 8: si sblocca il mondo 2 ----------
    pg.evaluate("__v2.tab('game')")
    setup(pg, board(C12=[40]), extra="S.zone = 8; S.done = false; S.tasks = {}; for (let z = 1; z <= 7; z++) [0, 1, 2].forEach(c => { S.tasks[z + '-' + c] = 1; }); S.tasks['8-0'] = 1; S.tasks['8-1'] = 1;")
    pg.locator('#goal [data-task="2"]').click()
    try: pg.wait_for_function("__v2.party()", timeout=4000); t8 = pg.locator('#party').inner_text()
    except Exception: t8 = ''
    while pg.evaluate("__v2.party()"): pg.locator('#party').click(); pg.wait_for_timeout(120)
    pg.wait_for_timeout(300); s = S(pg); gate = pg.locator('[data-fog="9"]').inner_text(); n8 = pg.locator('.scene[data-zone="8"] .need').count()
    pg.evaluate("__v2.tab('game')")
    check('Mondo 1 completato' in t8 and 'mondo 2' in t8.lower() and s['done'] and 'Mondo 1 completato' in pg.locator('#goal').inner_text() and 'Mondo 2' in gate and 'in arrivo' in gate and n8 == 0,
          f'finita la zona 8: "Mondo 1 completato!", in cima al giardino il mondo 2 "in arrivo" ({t8.splitlines()[:2]}, {gate.split(chr(10))})')
    g0 = S(pg)['grid']; pg.locator('#gen').click(); pg.wait_for_timeout(100)
    check(S(pg)['grid'] != g0, 'a mondo finito si può continuare a giocare sul tabellone')

    # ---------- salvataggio dei livelli: diventa zone ----------
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('semeV2.save'));
      const old = { v: 4, level: 3, play: 3, done: false, stars: {1: 3, 2: 2}, scores: {1: 100, 2: 250}, taps: 40, t3: 99, t2: 130, orders: [], bag: [],
        powers: {rake: 2, shears: 1, joker: 1, transform: 0, magnet: 0}, gems: 3, coins: 77, energy: 150, eAt: Date.now(), found: s.found, grid: Array(64).fill(-1), tile: Array(64).fill(0), unlocked: 5, tiles0: 51 };
      localStorage.setItem('semeV2.save', JSON.stringify(old)); Storage.prototype.setItem = () => {}; }""")   # niente salvataggio all'uscita: deve restare quello dei livelli
    reload_game(pg); s = S(pg)
    check(s['v'] == 5 and s['zone'] == 1 and s['tasks'] == {} and not s['done'] and s['powers'] == {'shears': 1, 'transform': 1, 'magnet': 0}
          and s['coins'] == 77 and s['energy'] == 150 and s['score'] == 350 and sum(1 for x in s['tile'] if x in (1, 2)) == 51,
          f"salvataggio dei livelli (livello 3): si riparte dall'ingresso (zona 1), con monete, cariche e poteri (Rastrello tolto, Jolly → Trasfigurazione) e il tabellone del mondo ({s['zone']}, {s['powers']})")
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('semeV2.save')), t = Date.now() - 60000;
      delete s.zfix; Object.assign(s, { zone: 2, done: false, tasks: {'1-0': t, '1-1': t, '1-2': t}, gifts: [] });
      localStorage.setItem('semeV2.save', JSON.stringify(s)); Storage.prototype.setItem = () => {}; }""")
    reload_game(pg); s = S(pg)
    check(s['zone'] == 1 and s['tasks'] == {} and not s['done'] and s['zfix'] == 1 and s['coins'] == 77,
          f"salvataggio delle prime versioni a zone (ingresso dato per fatto): si riparte dall'ingresso, una volta sola ({s['zone']}, {sorted(s['tasks'])})")
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('semeV2.save')); s.tasks = {'1-0': Date.now()}; localStorage.setItem('semeV2.save', JSON.stringify(s)); Storage.prototype.setItem = () => {}; }""")
    reload_game(pg); s = S(pg)
    check(sorted(s['tasks']) == ['1-0'], 'dopo, i compiti fatti restano')
    # cespuglio sparito (29/11 sera, "hai piallato anche il tabellone"): si rimette sulle caselle vuote più lontane, una volta sola
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('semeV2.save')); delete s.wfix;
      s.tile = s.tile.map((t, i) => i === 63 ? 3 : 0); s.grid = s.grid.map((g, i) => i < 24 || i === 63 ? -1 : (i % 3 ? 0 : 13)); s.unlocked = 27; s.tiles0 = 51; s.done = false;
      localStorage.setItem('semeV2.save', JSON.stringify(s)); Storage.prototype.setItem = () => {}; }""")
    reload_game(pg); s = S(pg)
    top = [s['tile'][i] for i in range(24)]; pairs = all(s['grid'][2 * k] == s['grid'][2 * k + 1] and 0 <= s['grid'][2 * k] < 36 for k in range(12))
    rest = all(s['tile'][i] == 0 and s['grid'][i] == (0 if i % 3 else 13) for i in range(24, 63))
    grades = sorted({s['grid'][i] % 12 + 1 for i in range(24)})
    check(top[:16] == [2] * 16 and top[16:] == [1] * 8 and pairs and rest and s['unlocked'] == 27 and s['wfix'] == 1 and min(grades) >= 4,
          f"cespuglio sparito: torna sulle 24 caselle vuote più lontane (prime 2 righe fitte, la terza rada), a coppie con pezzi alti {grades}; i pezzi del giocatore restano")
    pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300)
    rk = pg.evaluate("+document.getElementById('crust').dataset.rock")
    check(rk == 24, f'e si vede sul tabellone ({rk} caselle di cespuglio disegnate)')
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('semeV2.save')); s.tile[0] = 0; s.grid[0] = -1; localStorage.setItem('semeV2.save', JSON.stringify(s)); Storage.prototype.setItem = () => {}; }""")
    reload_game(pg); s = S(pg)
    check(s['tile'][0] == 0 and s['grid'][0] == -1, 'il cespuglio si rimette una volta sola (dopo, le caselle restano come sono)')
    d0 = pg.evaluate("+document.getElementById('crust').dataset.draws"); pg.evaluate("__v2.tab('garden')"); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(200)
    d1 = pg.evaluate("+document.getElementById('crust').dataset.draws")
    check(d1 > d0, f'il cespuglio si ridisegna ogni volta che si apre il tabellone ({d0} → {d1})')
    # due schede aperte: quella rimasta indietro non sovrascrive e si ricarica
    p2 = ctx.new_page(); p2.goto(URL); p2.wait_for_timeout(1200)
    pg.evaluate("window.__vecchia = 1")
    p2.bring_to_front(); p2.evaluate("__v2.set(S => { S.coins = 4321; })"); p2.wait_for_timeout(500)
    pg.evaluate("window.dispatchEvent(new Event('pagehide'))"); old_ok = json.loads(pg.evaluate("localStorage.getItem('semeV2.save')"))['coins'] == 4321
    pg.bring_to_front()
    try: pg.wait_for_function("window.__vecchia === undefined && !!window.__v2", timeout=5000); rl = True
    except Exception: rl = False
    pg.wait_for_timeout(500)
    check(old_ok and rl and S(pg)['coins'] == 4321, f"due schede del gioco: quella rimasta indietro non sovrascrive e, tornando davanti, si ricarica con i dati nuovi ({S(pg)['coins']})")
    p2.close(); pg.wait_for_timeout(300)
    pg.evaluate("__v2.tab('info')"); pg.wait_for_timeout(100)
    pg.locator('#reset').click(); pg.locator('#reset').click(); pg.wait_for_load_state('load'); pg.wait_for_timeout(600); s = S(pg)
    check(s['zone'] == 1 and s['tasks'] == {} and s['coins'] == 0 and s['energy'] == 100, f"\"Ricomincia da capo\": partita nuova davvero (il salvataggio all'uscita non la riscrive) ({s['coins']}, {s['energy']})")

    # ---------- telefono ----------
    pg.goto(URL); pg.wait_for_load_state('networkidle'); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(100)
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
    ok2 = p2.evaluate("!!navigator.serviceWorker.controller && !!window.__v2 && __v2.S().tile.filter(x => x === 1 || x === 2).length == 51")
    check(bool(scope) and ok2 and not e2, 'con il service worker del gioco di oggi attivo la v2 si apre e funziona')
    c2.close(); br.close()

st = subprocess.run(['git', '-C', REPO, 'status', '--porcelain'], capture_output=True, text=True).stdout.split('\n')
outside = [l for l in st if l.strip() and not l[3:].startswith('v2/')]
check(not outside, 'il gioco di oggi non è toccato (modifiche solo in v2/) ' + (str(outside) if outside else ''))
httpd.shutdown()
print('\nRISULTATO:', 'TUTTO OK' if not fails else f'{len(fails)} problemi')
sys.exit(1 if fails else 0)
