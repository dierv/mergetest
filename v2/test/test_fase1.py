"""Test della Fase 1 (nucleo). Uso: python3 v2/test/test_fase1.py [cartella_screenshot]
1) regola delle fusioni: il gioco confrontato con un'implementazione indipendente in Python (casi a caso, con tessere);
2) trascinamenti veri (mouse e dito) a caso: l'esito sul tabellone deve essere quello previsto dall'anteprima;
3) scenari: partita nuova, cesta, spostamento, scambio, 3/4/5 uguali, combo, 12º pezzo, tessere, ricarica più corta,
   cariche ad app chiusa, zaino, cestino con annulla, salvataggio, Collezione, tocco, telefono, gioco di oggi installato."""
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
def ref_sim(g, t, idx, p):
    g = list(g); t = list(t); g[idx] = p; cur = p; steps = []
    while cur % 12 + 1 < 12:
        order, seen = [idx], {idx}
        k = 0
        while k < len(order):
            for nn in nbs(order[k]):
                if nn not in seen and g[nn] == cur and t[nn] != 2: seen.add(nn); order.append(nn)
            k += 1
        n = len(order)
        if n < 3: break
        make, left = TABLE.get(n, (n * 2 // 5, n - -(-(n * 2 // 5) * 5 // 2)))
        for j in order:
            if t[j] == 1: t[j] = 0
        for j in order[1:]: g[j] = EMPTY
        g[idx] = cur + 1
        for j in order[1:make]: g[j] = cur + 1
        for j in order[make:make + left]: g[j] = cur
        steps.append(n); cur += 1
    return g, t, steps, cur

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
        idx = rng.randrange(SIZE); t[idx] = 0
        nbp = [g[j] for j in nbs(idx) if g[j] != EMPTY]
        p = rng.choice(nbp) if nbp and rng.random() < .8 else rng.randrange(36)
        batch.append((g, t, idx, p))
    out = pg.evaluate("b => b.map(([g, t, i, p]) => { const r = __v2.logic.simulate(g, t, i, p); return [r.g, r.t, r.steps.map(s => s.grp.length), r.final, r.reveal]; })", batch)
    for (g, t, idx, p), (jg, jt, jsteps, jfinal, jrev) in zip(batch, out):
        rg, rt, rsteps, rfinal = ref_sim(g, t, idx, p); cases += 1; merges += bool(rsteps)
        # coperte scoperte: accanto a una qualunque casella dei gruppi fusi
        exp_t = list(rt)
        if rsteps:
            gg = list(g); gg[idx] = p; tt = list(t); cur = p; touched = set()  # touched = trasparenti liberate
            for n in rsteps:
                order, seen, k = [idx], {idx}, 0
                while k < len(order):
                    for nn in nbs(order[k]):
                        if nn not in seen and gg[nn] == cur and tt[nn] != 2: seen.add(nn); order.append(nn)
                    k += 1
                make, left = TABLE[len(order)] if len(order) in TABLE else (len(order) * 2 // 5, 0)
                for j in order:
                    if tt[j] == 1: tt[j] = 0; touched.add(j)
                for j in order[1:]: gg[j] = EMPTY
                gg[idx] = cur + 1
                for j in order[1:make]: gg[j] = cur + 1
                for j in order[make:make + left]: gg[j] = cur
                cur += 1
            for j in touched:
                for nn in nbs(j):
                    if exp_t[nn] == 2: exp_t[nn] = 1
        if jg != rg or jsteps != rsteps or jfinal != rfinal or jt != exp_t: bad += 1
    check(bad == 0, f'regola delle fusioni uguale al riferimento su {cases} casi ({merges} con fusioni)' + (f' — {bad} diversi' if bad else ''))
    check(pg.evaluate("[3,4,5,6,7,8,9,10].map(n => [__v2.logic.makeOf(n), n - __v2.logic.usedOf(__v2.logic.makeOf(n))])") ==
          [[1, 0], [1, 1], [2, 0], [2, 1], [2, 2], [3, 0], [3, 1], [4, 0]], 'tabella 3→1, 4→1+1, 5→2, 6→2+1, 7→2+2, 8→3, 9→3+1, 10→4')

    # ---------- 3a) partita nuova: livello 1 ----------
    s = S(pg); tiled = [i for i in range(SIZE) if s['tile'][i] != 0]
    hid = sorted(['ABC'[s['grid'][i] // 12] + str(s['grid'][i] % 12 + 1) for i in tiled])
    check(s['level'] == 1 and pg.evaluate("__v2.level.goals()") == ['A5', 'B5', 'C5'], 'livello 1: obiettivo oggetto 5 di tutte e tre le catene')
    check(pg.locator('[data-goal]').count() == 3 and 'Livello 1' in pg.locator('#goal').inner_text(), 'striscia dell\'obiettivo con i tre pezzi da creare')
    from collections import Counter as _C
    per = _C(x[0] for x in hid)
    check(len(tiled) == 51 and all(x[1:] == '1' for x in hid), f'tabellone coperto all\'80% ({len(tiled)} su 64) e sotto solo oggetti base (1/3 di 5 → 1)')
    check(set(per) == {'A', 'B', 'C'} and min(per.values()) >= 13, f'pezzi nascosti delle tre catene in parti simili ({dict(per)})')
    alone = [i for i in tiled if not any(j in tiled and s['grid'][j] == s['grid'][i] for j in nbs(i))]
    check(len(alone) <= 8, f'pezzi nascosti quasi tutti a coppie vicine ({len(alone)} da soli)')
    fr = [i for i in tiled if any(s['tile'][k] == 0 for k in nbs(i))]
    check(all(s['tile'][i] == 1 for i in fr) and all(s['tile'][i] == 2 for i in tiled if i not in fr) and s['tile'].count(2) > 0,
          f"tessere accanto all'area libera trasparenti ({s['tile'].count(1)}), le altre coperte ({s['tile'].count(2)})")
    check(all(s['grid'][i] == EMPTY for i in range(SIZE) if s['tile'][i] == 0), 'area libera vuota')
    check(s['energy'] == 100 and pg.evaluate("__v2.time.rate()") == 300, 'si parte con 100 ⚡ e ricarica ogni 5:00')
    check(s['bag'] == [] and pg.locator('[data-slot]').count() == 0 and '100' in pg.locator('[data-buy]').inner_text(), 'zaino tutto bloccato: primo posto a 100 🪙')

    # ---------- 3b) cesta: un pezzo a ogni tocco, subito ----------
    pg.locator('#gen').click(); s = S(pg)
    spawned = [i for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY]
    check(s['energy'] == 99 and len(spawned) == 1 and spawned[0] in (59, 60) and s['grid'][spawned[0]] % 12 == 0, f'la cesta costa 1 ⚡ e mette subito un oggetto base nella casella libera più vicina ({spawned})')
    for _ in range(6): pg.locator('#gen').click(delay=0)
    s = S(pg); n = sum(1 for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY)
    check(n == 7 and s['energy'] == 93 and all(s['grid'][i] % 12 == 0 for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY), '6 tocchi rapidi = 6 pezzi subito, sempre oggetti base')
    txt = pg.locator('#eNext').inner_text()
    check(txt.startswith('+1 tra 4:5') or txt.startswith('+1 tra 5:00'), f'timer della prossima carica ({txt})')
    setup(pg, board(A1=[40, 41, 63]))
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 42)); pg.wait_for_timeout(60)
    for _ in range(3): pg.locator('#gen').click(delay=0)
    mid = pg.evaluate("[__v2.busy(), __v2.S().grid.filter(x => x === 0 || x === 12 || x === 24).length]")
    wait_idle(pg); s = S(pg)
    check(mid[0] and mid[1] >= 3 and s['grid'][42] == code('A2') and sum(1 for x in s['grid'] if x != EMPTY and x % 12 == 0) == 3,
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
    cost = pg.evaluate("""() => { __v2.set(S => { S.grid.fill(-1); S.tile.fill(0); S.energy = 100; });
      const t = performance.now(); for (let k = 0; k < 30; k++) __v2.act.spawn(); return (performance.now() - t) / 30; }""")
    check(cost < 6, f'un tocco sulla cesta costa {cost:.2f} ms (ben sotto i 100 ms tra un tocco e l\'altro)')
    pg.wait_for_timeout(400)

    # ---------- 3c-d) spostamento e scambio (mouse) ----------
    setup(pg, board(A1=[56], B1=[57]))
    mouse_drag(pg, cell_xy(pg, 56), cell_xy(pg, 40)); wait_idle(pg); s = S(pg)
    check(s['grid'][40] == code('A1') and s['grid'][56] == EMPTY, 'spostamento su casella vuota')
    mouse_drag(pg, cell_xy(pg, 40), cell_xy(pg, 57)); wait_idle(pg); s = S(pg)
    check(s['grid'][57] == code('A1') and s['grid'][40] == code('B1'), 'su un pezzo diverso: si scambiano')

    # ---------- 3e) tre uguali (dito) ----------
    cdp = ctx.new_cdp_session(pg)
    setup(pg, board(A1=[48, 49, 63]), extra='S.found = {};')
    touch_drag(cdp, cell_xy(pg, 63), cell_xy(pg, 50))
    try: pg.wait_for_function("__v2.party()", timeout=3000); party = True
    except Exception: party = False
    ptxt = pg.locator('#party').inner_text() if party else ''
    wait_idle(pg); s = S(pg)
    check(s['grid'][50] == code('A2') and s['grid'][48] == EMPTY and s['grid'][49] == EMPTY and s['grid'][63] == EMPTY, 'col dito: 3 Semi → 1 Germoglio nella casella dove l\'hai lasciato')
    check(party and 'Germoglio' in ptxt and '+20' in ptxt, f'festa per il pezzo nuovo con premio ({ptxt.splitlines()[:4]})')
    check(s['found'].get('A2') is not None and s['coins'] >= 20, 'Germoglio scoperto nella Collezione e premio incassato')

    # ---------- 3f-g) 4→1+1 e 5→2 ----------
    setup(pg, board(B1=[40, 41, 42, 63]))
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 43)); wait_idle(pg); s = S(pg)
    check(s['grid'][43] == code('B2') and [s['grid'][j] for j in (40, 41, 42)].count(code('B1')) == 1 and [s['grid'][j] for j in (40, 41, 42)].count(EMPTY) == 2, '4 uguali → 1 nuovo + 1 che resta')
    setup(pg, board(C2=[40, 41, 42, 48, 63]))
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 49)); wait_idle(pg); s = S(pg)
    check(s['grid'][49] == code('C3') and sum(1 for x in s['grid'] if x == code('C3')) == 2 and code('C2') not in s['grid'], '5 uguali → 2 nuovi')

    # ---------- 3h) combo ----------
    setup(pg, board(A1=[40, 41, 63], A2=[34, 26]))
    pg.evaluate("window.__banners = []; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => n.classList && n.classList.contains('banner') && __banners.push(n.textContent)))).observe(document.getElementById('boardWrap'), {childList: true})")
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 42)); pg.wait_for_timeout(1500)
    banners = pg.evaluate("window.__banners"); seen_banner = any('Combo ×2' in x for x in banners)
    wait_idle(pg); s = S(pg)
    check(s['grid'][42] == code('A3') and code('A2') not in s['grid'] and code('A1') not in s['grid'], 'combo: Germoglio nuovo + 2 Germogli → Piantina nella stessa casella')
    check(seen_banner, f'scritta "Combo ×2!" ({banners})')

    # ---------- 3i) il 12º non si fonde ----------
    setup(pg, board(B12=[40, 41, 63]))
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 42)); wait_idle(pg); s = S(pg)
    check(sum(1 for x in s['grid'] if x == code('B12')) == 3, 'tre Cancelli delle stelle non si fondono')

    # ---------- 3j-k) tessere e ricarica più corta ----------
    tile = [0] * SIZE; tile[34] = 2; tile[32] = 1; tile[24] = 2
    g = board(C1=[32, 40, 63]); g[34] = code('A5'); g[24] = code('B4')
    setup(pg, g, tile)
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 34)); wait_idle(pg); s = S(pg)
    check(s['grid'][63] == code('C1') and s['tile'][34] == 2, 'sulle tessere non si appoggia: il pezzo torna al suo posto')
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 33)); fx = 0; fl = []
    for _ in range(60):
        fx = max(fx, pg.locator('.spark[data-fx="ricarica"]').count()); fl = fl or pg.locator('.floaty').all_inner_texts()
        if fl: break
        pg.wait_for_timeout(50)
    wait_idle(pg); s = S(pg)
    check(s['grid'][33] == code('C2') and s['tile'][32] == 0 and s['grid'][32] == EMPTY, 'il pezzo sotto la tessera trasparente entra nella fusione e la tessera sparisce')
    check(s['tile'][24] == 1, 'la coperta accanto alla trasparente liberata diventa trasparente (B4 visibile)')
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
    pg.evaluate("__v2.set(S => { S.energy = 98; S.eAt = Date.now() - 1000 * 60000; })"); pg.reload(); pg.wait_for_load_state('networkidle')
    check(S(pg)['energy'] == 100, 'mai oltre 100 con la ricarica')
    pg.evaluate("__v2.set(S => { S.energy = 0; S.eAt = Date.now(); })")
    before = S(pg)['grid']; pg.locator('#gen').click(); pg.wait_for_timeout(150)
    check(S(pg)['grid'] == before and 'Cariche finite' in pg.locator('#toast').inner_text(), 'senza cariche la cesta non dà pezzi e lo dice')
    pg.evaluate("__v2.set(S => { S.energy = 10; })")
    setup(pg, [0] * SIZE)
    pg.locator('#gen').click(); pg.wait_for_timeout(150)
    check(S(pg)['energy'] == 10 and 'pieno' in pg.locator('#toast').inner_text(), 'tabellone pieno: la cesta trema e avvisa, nessuna carica spesa')

    # ---------- 3o) zaino ----------
    setup(pg, board(A3=[56], B2=[57]), extra='S.coins = 380; S.bag = [];')
    pg.locator('[data-buy]').click(); s = S(pg)
    check(len(s['bag']) == 1 and s['coins'] == 280 and '250' in pg.locator('[data-buy]').inner_text(), 'primo posto dello zaino comprato con 100 🪙 (il prossimo costa 250)')
    mouse_drag(pg, cell_xy(pg, 56), sel_xy(pg, '[data-slot="0"]')); wait_idle(pg); s = S(pg)
    check(s['bag'][0] == code('A3') and s['grid'][56] == EMPTY, 'pezzo trascinato nello zaino')
    mouse_drag(pg, sel_xy(pg, '[data-slot="0"]'), cell_xy(pg, 20)); wait_idle(pg); s = S(pg)
    check(s['bag'][0] == EMPTY and s['grid'][20] == code('A3'), 'ripreso dallo zaino trascinandolo sul tabellone')
    pg.locator('[data-buy]').click(); s = S(pg)
    check(len(s['bag']) == 2 and s['coins'] == 30, 'secondo posto a 250 🪙')
    pg.evaluate("__v2.set(S => { S.coins = 500; })"); pg.locator('[data-buy]').click(); s = S(pg)
    check(len(s['bag']) == 3 and s['coins'] == 0 and pg.locator('[data-buy]').count() == 0, 'terzo e ultimo posto a 500 🪙')

    # ---------- 3p) cestino: un oggetto all'ora, non si recupera ----------
    pg.evaluate("__v2.set(S => { S.trashAt = 0; })"); c0 = S(pg)['coins']
    mouse_drag(pg, cell_xy(pg, 57), sel_xy(pg, '#trash')); wait_idle(pg); s = S(pg)
    check(s['grid'][57] == EMPTY and s['coins'] == c0 + 2, 'oggetto nel cestino: sparisce (e dà 2 🪙 per un 2º gradino)')
    check(pg.locator('#undoTrash').count() == 0 and 'Riprendi' not in pg.content(), 'nessun "Riprendi": l\'oggetto buttato non si recupera')
    badge = pg.locator('#trashWait').inner_text()
    mouse_drag(pg, cell_xy(pg, 20), sel_xy(pg, '#trash')); wait_idle(pg); s = S(pg)
    check(s['grid'][20] == code('A3') and 'si riapre' in pg.locator('#toast').inner_text() and badge in ('60′', '59′'), f'secondo oggetto entro un\'ora: rifiutato, il cestino mostra l\'attesa ({badge})')
    pg.evaluate("__v2.time.shift(60 * 60000 + 1000)"); pg.wait_for_timeout(1100)
    check(pg.locator('#trashWait').inner_text() == '' and pg.evaluate("__v2.act.trashWait()") == 0, 'dopo un\'ora il cestino si riapre')

    # ---------- 3t) obiettivo raggiunto: tabellone nuovo con i 3 oggetti ----------
    g = board(A5=[0], B5=[1], C4=[40, 41, 63]); en = S(pg)['energy']
    setup(pg, g, extra='S.level = 1; S.bag = [-1, 26]; S.found = {A5: 1, B5: 1};')
    mouse_drag(pg, cell_xy(pg, 63), cell_xy(pg, 42))
    texts = []
    for _ in range(80):
        if pg.evaluate("__v2.party()"):
            t_ = pg.locator('#party').inner_text()
            if not texts or texts[-1] != t_: texts.append(t_)
            if 'completato' in t_: break
            pg.locator('#party').click()
        pg.wait_for_timeout(60)
    lvl_party = any('Livello 1 completato' in x for x in texts)
    if pg.evaluate("__v2.party()"): pg.locator('#party').click()
    pg.wait_for_timeout(200); s = S(pg)
    carried = sorted(['ABC'[x // 12] + str(x % 12 + 1) for i, x in enumerate(s['grid']) if x != EMPTY and s['tile'][i] == 0])
    hid = [x for i, x in enumerate(s['grid']) if s['tile'][i] != 0]
    check(lvl_party, f'festa "Livello 1 completato!" ({[x.splitlines()[0] for x in texts]})')
    check(s['level'] == 2 and pg.evaluate("__v2.level.goals()") == ['A6', 'B6', 'C6'], 'livello 2: obiettivo oggetto 6')
    check(carried == ['A5', 'B5', 'C5'], f'tabellone nuovo con i 3 oggetti del livello prima ({carried})')
    check(len(hid) == 51 and max(x % 12 + 1 for x in hid) == 2 and pg.evaluate("[1,2,3,4,5,6,7,8].map(__v2.level.maxHidden)") == [1, 2, 2, 2, 3, 3, 3, 4],
          'livello 2: coperto all\'80%, sotto oggetti fino al 2º (1/3 di 6); poi 2, 2, 3, 3, 3, 4')
    check(s['unlocked'] == 0 and pg.evaluate("__v2.time.rate()") == 300, 'livello nuovo: la ricarica riparte da 5:00')
    check(s['bag'] == [-1, 26] and s['energy'] == en + 5, f"zaino e cariche restano (più i 5 ⚡ del C5 nuovo: {s['energy']} = {en} + 5)")
    pg.evaluate("__v2.set(S => { S.grid[20] = 2; S.tile[20] = 0; })")

    # ---------- 3q) salvataggio ----------
    before = S(pg); pg.reload(); pg.wait_for_load_state('networkidle'); after = S(pg)
    check(all(before[k] == after[k] for k in ('grid', 'tile', 'bag', 'coins', 'unlocked', 'found', 'level', 'trashAt')), 'dopo aver ricaricato la pagina tutto è come prima')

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
        si = rng.choice(srcs); ti = rng.randrange(SIZE)
        exp = pg.evaluate("([si, ti]) => { const p = __v2.logic.plan(__v2.S(), 'board', si, ti); return p ? [p.g, p.t] : null; }", [si, ti])
        if k % 5 == 0: touch_drag(cdp, cell_xy(pg, si), cell_xy(pg, ti))
        else: mouse_drag(pg, cell_xy(pg, si), cell_xy(pg, ti))
        wait_idle(pg); s2 = S(pg)
        got = [s2['grid'], s2['tile']]
        if exp is None: ok = got == [s['grid'], s['tile']]
        else: ok = got == exp; merged += exp[0] != s['grid'] and sum(1 for x in exp[0] if x != EMPTY) < sum(1 for x in s['grid'] if x != EMPTY)
        mism += not ok; done += 1
    check(mism == 0, f'{done} trascinamenti veri a caso (mouse e dito): esito uguale all\'anteprima ({merged} con fusioni)')

    # ---------- telefono ----------
    pg.goto(URL); pg.wait_for_load_state('networkidle')
    check(not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), 'niente scorrimento orizzontale sul telefono')
    check(not pg.locator('#dev').is_visible(), 'barra dev nascosta sul telefono')
    bb = pg.locator('#board').bounding_box(); gb = pg.locator('#gen').bounding_box()
    check(abs(bb['width'] - bb['height']) <= 1 and gb['y'] + gb['height'] <= 844 - 56, f'tabellone quadrato ({bb["width"]:.0f}) e cesta visibile sopra le schede')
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
    ok2 = p2.evaluate("!!navigator.serviceWorker.controller && !!window.__v2 && document.querySelectorAll('#board img.tile').length == 51")
    check(bool(scope) and ok2 and not e2, 'con il service worker del gioco di oggi attivo la v2 si apre e funziona')
    c2.close(); br.close()

st = subprocess.run(['git', '-C', REPO, 'status', '--porcelain'], capture_output=True, text=True).stdout.split('\n')
outside = [l for l in st if l.strip() and not l[3:].startswith('v2/')]
check(not outside, 'il gioco di oggi non è toccato (modifiche solo in v2/) ' + (str(outside) if outside else ''))
httpd.shutdown()
print('\nRISULTATO:', 'TUTTO OK' if not fails else f'{len(fails)} problemi')
sys.exit(1 if fails else 0)
