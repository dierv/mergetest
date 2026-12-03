"""Test della Fase 1 (nucleo) con il mondo a tabelloni e il giardino a missioni (29/11 sera). Uso: python3 v2/test/test_fase1.py [cartella_screenshot]
1) regola: fusione a 2 come Merge Smith (il pezzo lasciato SOPRA uno uguale fa 1 pezzo del gradino dopo, niente gruppi né combo)
   e trascinamento, confrontati con un'implementazione indipendente in Python (casi a caso, con il cespuglio);
2) trascinamenti veri (mouse e dito) a caso: l'esito sul tabellone deve essere quello previsto dall'anteprima;
3) partita nuova: primo tabellone, cespuglio con la ricetta (semi, germogli e il Fiore in fondo), tabellone uguale al simulatore
   (v2/tools/livelli.py), barra degli oggetti con l'obiettivo, le 3 missioni; cesta, spostamento, presa, cespuglio, ricarica,
   cariche, compostiera (tolta e rimessa il 29/11 tardi, per sicurezza);
4) missioni del giardino con la consegna automatica (1/12 sera): i pezzi che servono alla zona volano nella missione appena creati,
   "Vai!" a missione piena e il disegno si scopre con la maschera della missione; obiettivo creato → vola nella terza missione, zona
   finita, poi i pezzi rimasti volano nella cesta, il tabellone esce a sinistra, il
   nuovo entra da destra e i pezzi escono dalla cesta; primi tabelloni giocati davvero come il simulatore; poteri ai tabelloni 3 e 5;
   shop; salvataggio e vecchi salvataggi; giardino finito = mondo completato; due schede; telefono; dev; service worker."""
import sys, os, json, random, threading, tempfile, functools, http.server, socketserver, subprocess, time
from collections import Counter
from playwright.sync_api import sync_playwright

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'v2', 'tools'))
import livelli as LV
SHOTS = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
N, ROWS = 5, 6                       # tabellone 5 colonne × 6 righe (29/11 sera); casella = riga × N + colonna
SIZE, BIN, EMPTY = N * ROWS, N * ROWS - 1, -1
A = ['Seme', 'Germoglio', 'Piantina', 'Fiore', 'Pianta fiorita', 'Cespuglietto fiorito', 'Cespuglio fiorito', 'Alberello in fiore',
     'Albero in fiore', 'Grande albero in fiore', "Casetta sull'albero", 'Albero delle stelle']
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
    if r < ROWS - 1: out.append(i + N)
    if c > 0: out.append(i - 1)
    if c < N - 1: out.append(i + 1)
    return out
def ref_merge(g, t, idx, p):
    """p lasciato SOPRA l'uguale in idx (il pezzo trascinato è già tolto da g): 1 pezzo del gradino dopo; nel cespuglio rado si apre
    e il fitto accanto diventa rado. None se non si fonde."""
    if g[idx] != p or t[idx] == 2 or p % 12 + 1 >= 12: return None
    g = list(g); t = list(t); g[idx] = p + 1
    if t[idx] == 1:
        t[idx] = 0
        for nn in nbs(idx):
            if t[nn] == 2: t[nn] = 1
    return g, t
def ref_plan(g, t, si, ti):
    """trascinamento dal tabellone: vuota → sposta; uguale → fonde (o niente); diverso → lo prende il trascinato e quello sotto
    va nella casella libera più vicina; a pari distanza quella nella direzione della spinta, poi la prima (non sotto il cespuglio)."""
    if t[ti] == 2 or g[si] == EMPTY or si == ti: return None
    p, q = g[si], g[ti]; g2 = list(g); g2[si] = EMPTY
    if q == p:
        return ref_merge(g2, t, ti, p)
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
    pg.wait_for_function("!__v2.busy() && !__v2.task.flowing()", timeout=ms)
    if pg.evaluate("__v2.party()"): pg.evaluate("__v2.act.closeParty()")
    pg.wait_for_timeout(30)
def drain(pg, ms=9000):
    """aspetta la fine di missioni e feste, toccando ogni festa; restituisce i testi delle feste e se il giardino era aperto"""
    out = []; t_end = time.time() + ms / 1000; quiet = 0
    while time.time() < t_end:
        if pg.evaluate("__v2.party()"):
            out.append((pg.locator('#party').inner_text(), pg.evaluate("document.getElementById('garden').classList.contains('on')")))
            pg.locator('#party').click(); pg.wait_for_timeout(150); quiet = 0; continue
        if pg.evaluate("__v2.busy() || __v2.task.flowing()"): pg.wait_for_timeout(80); quiet = 0; continue
        quiet += 1
        if quiet > 8: break
        pg.wait_for_timeout(100)
    return out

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
    pg.evaluate("([g, t, x]) => __v2.set(S => { S.grid = g; S.tile = t; S.chest = {}; eval(x); })", [grid or [EMPTY] * SIZE, tile or [0] * SIZE, extra])
def code(k): return 'ABCD'.index(k[0]) * 12 + int(k[1:]) - 1
RW = 120                                                       # premi a catena (2/12 sera): 120–123 cariche 1·2·5·12, 132–135 monete 1·3·8·20 (__v2.K.RW)
COLL_PREMI = """(() => { const b = document.querySelector('#coll .cw[data-w="premi"]'), c = document.querySelector('#coll .coll[data-w="premi"]'), ws = [...document.querySelectorAll('#coll .cw')].map(x => x.dataset.w);
  return { ws, title: b ? b.innerText.trim() : '', open: !!c && !c.hidden, found: c ? [...c.querySelectorAll('[data-found]')].map(x => [x.dataset.found, x.querySelectorAll('b.rwn').length, x.querySelector('img').getAttribute('src').split('/').pop().split('?')[0]]) : [],
    hidden: c ? [...c.querySelectorAll('[data-hidden]')].map(x => x.dataset.hidden) : [] }; })()"""
def board(**kw):
    g = [EMPTY] * SIZE
    for k, cells in kw.items():
        for i in cells: g[i] = code(k)
    return g
TB = [0] * SIZE; TB[BIN] = 3                                   # tabellone senza cespuglio, con la compostiera
def S(pg): return pg.evaluate("__v2.S()")
def grades(g): return [0 if x == EMPTY or x >= RW else x % 12 + 1 for x in g]   # i premi come le caselle vuote (nel simulatore il posto del premio non ha pezzo)
def reload_game(pg):                 # il gioco si apre sul giardino: per le prove sul tabellone si passa alla scheda Gioco
    pg.reload(); pg.wait_for_load_state('networkidle'); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(60)
LAYERS = "[...document.querySelectorAll('#garden .scene img.sc')].map(i => [i.getAttribute('src').split('/').pop().split('?')[0], (i.style.webkitMaskImage || i.style.maskImage || '').replace(/url\\(\"?([^\")]*)\"?\\)/g, (m, u) => u.split('/').pop().split('?')[0]), i.dataset.fresh || ''])"
PLAYER = """() => { const S = __v2.S(), K = __v2.K, A = __v2.task.area(), T = A ? __v2.task.list(A) : [];
  for (let i = 0; i < K.SIZE; i++) if (S.tile[i] === K.T_NONE && S.grid[i] >= K.RW) return ['c', i];   // premio fuori dal cespuglio (o dal pulsante): si incassa col doppio tocco (gratis, come nel simulatore)
  const todo = A ? [0, 1, 2].filter(c => !__v2.task.done(A, c)) : [];
  for (const c of todo) if (__v2.task.ready(c)) return ['t', c];
  const top = Math.max(S.done ? 0 : S.level + 4, ...todo.filter(c => __v2.task.prog(A, c) < T[c].n).map(c => T[c].g));
  const free = []; for (let i = 0; i < K.SIZE; i++) if (S.tile[i] === K.T_NONE && S.grid[i] >= 0) free.push(i);
  const gr = i => S.grid[i] % 12 + 1, dist = i => Math.hypot(Math.floor(i / K.N) - (K.ROWS + .3), i % K.N - (K.N - 1) / 2);
  const glass = []; for (let i = 0; i < K.SIZE; i++) if (S.tile[i] === K.T_GLASS) glass.push(i);
  glass.sort((a, b) => gr(a) - gr(b) || dist(b) - dist(a));
  for (const j of glass) { if (gr(j) >= top) continue; const s = free.find(i => S.grid[i] === S.grid[j]); if (s !== undefined) return ['m', s, j]; }
  const by = {}; for (const i of free) (by[gr(i)] = by[gr(i)] || []).push(i);
  for (const k of Object.keys(by).map(Number).sort((a, b) => a - b)) if (k < top && by[k].length >= 2) return ['m', by[k][0], by[k][1]];
  return ['s']; }"""

ART = None
with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and not ('Failed to load resource' in m.text and '127.0.0.1' not in (m.location or {}).get('url', '')) and errs.append(m.text))   # Firebase da internet: qui non si raggiunge
    # pagina principale delle prove: ?noauto=1 = senza consegna automatica delle missioni (i pezzi restano dove li mette la prova);
    # la consegna si accende, con __v2.task.auto(true), nelle prove delle missioni. Le altre pagine (mondi, fumetti, online, dev) la tengono accesa.
    # &shopfree=1: shop gratis come nelle prove di prima; i prezzi veri (quelli del gioco pubblicato) si provano in 4e con __v2.shop.free(false)
    pg.goto(URL + '&noauto=1&shopfree=1&fit=0'); pg.wait_for_load_state('networkidle'); pg.wait_for_timeout(300)
    ART = pg.evaluate("(() => { const A = window.ART[1]; return { levels: A.levels, scene: A.garden.scene }; })()")
    HITS = [len(h) for h in ART['scene']['hits']]
    lay0 = pg.evaluate(LAYERS)
    start = [pg.evaluate("document.getElementById('garden').classList.contains('on')"), pg.locator('#gpanel [data-play]').count(), pg.locator('#gpanel [data-task]').count(),
             pg.locator('#gpanel .gnext').inner_text(), pg.locator('#garden .need').count(), pg.locator('#garden .hit').count()]
    check(start[:3] == [True, 1, 3] and "L'ingresso" in start[3] and 'ivello' not in start[3] and start[4] == 3 and start[5] == sum(HITS[:3]) and lay0 == [['stelle_prima.webp', '', '']],
          f'si parte dal giardino: il disegno "prima", i fumetti delle 3 missioni dell\'ingresso e il tasto Gioca ({start})')
    pg.wait_for_timeout(400); tut0 = [pg.locator('#tut').is_visible(), pg.locator('#tutTxt').inner_text(), pg.locator('#tutHand').is_visible()]
    pg.locator('#gpanel [data-play]').click(); pg.wait_for_timeout(450)
    check(pg.evaluate("document.getElementById('game').classList.contains('on')"), 'Gioca porta al tabellone')
    tut1 = pg.locator('#tutTxt').inner_text(); pg.locator('#tutSkip').click(); pg.wait_for_timeout(300)
    check(tut0[0] and 'Benvenuto' in tut0[1] and tut0[2] and 'fulmine' in tut1 and S(pg)['tut'] == -1 and not pg.locator('#tut').is_visible() and not pg.locator('#tutHand').is_visible(),
          f'partita nuova: la guida si apre col benvenuto e la manina su Gioca, poi passa al pulsante col fulmine; "Salta la guida" la chiude ({tut0[1][:30]}…, {tut1[:30]}…)')

    # ---------- 1) regola ----------
    rng = random.Random(7); bad = 0; cases = 0; merges = 0; batch = []
    for _ in range(3000):
        g, t = rand_board(rng, fill=rng.choice([.4, .6, .8]), kinds=rng.choice([2, 3, 12]))
        full = [i for i in range(SIZE) if g[i] != EMPTY and t[i] != 2]
        idx = rng.choice(full) if full and rng.random() < .9 else rng.randrange(SIZE)
        p = g[idx] if g[idx] != EMPTY and rng.random() < .85 else rng.randrange(36)
        if rng.random() < .2 and g[idx] != EMPTY: g[idx] = g[idx] // 12 * 12 + 11; p = g[idx]   # qualche 12º
        batch.append((g, t, idx, p))
    out = pg.evaluate("b => b.map(([g, t, i, p]) => { const r = __v2.logic.mergeOnto(g, t, i, p); return r ? [r.g, r.t, r.steps.length, r.steps[0].n] : null; })", batch)
    for (g, t, idx, p), j in zip(batch, out):
        r = ref_merge(g, t, idx, p); cases += 1; merges += bool(r)
        if (j is None) != (r is None) or (r and [list(r[0]), list(r[1]), 1, 2] != j): bad += 1
    check(bad == 0, f'fusione a 2: 2 uguali → 1 del gradino dopo, nel cespuglio rado si apre; uguale al riferimento su {cases} casi ({merges} fusioni)' + (f' — {bad} diversi' if bad else ''))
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
        if (j is None) != (r is None) or (r and [list(r[0]), list(r[1])] != j[:2]): bad += 1
    check(bad == 0, f'trascinamento: vuota → sposta, uguale → fonde, diverso → quello sotto va nella libera più vicina, uguale al riferimento su {len(batch)} casi ({kinds_})' + (f' — {bad} diversi' if bad else ''))

    # ---------- 3a) partita nuova: primo tabellone ----------
    s = S(pg); tiled = [i for i in range(SIZE) if s['tile'][i] in (1, 2)]
    C1 = LV.RICETTE[0][0]
    check(s['v'] == 6 and s['level'] == 1 and s['garden'] == {} and not s['done'] and s['tiles0'] == C1 and len(s['grid']) == 30 and pg.evaluate("[__v2.K.N, __v2.K.ROWS]") == [5, 6],
          'partita nuova: tabellone 5 colonne × 6 righe, primo tabellone, giardino da fare')
    check(len(tiled) == C1 and C1 >= .5 * 29 and s['tile'][BIN] == 3 and s['grid'][BIN] == EMPTY and pg.locator(f'[data-cell="{BIN}"] img.binImg').count() == 1,
          f'cespuglio su metà del tabellone ({len(tiled)} caselle su 29); la casella in basso a destra è la compostiera')
    hid = sorted(s['grid'][i] % 12 + 1 for i in tiled if EMPTY < s['grid'][i] < RW); ch1 = sorted(i for i in tiled if s['grid'][i] >= RW)
    check(not (Counter(hid) - Counter(LV.hidden_of(LV.RICETTE[0]))) and len(hid) == C1 - 2 and set(hid) == {1, 2} and 1 <= hid.count(2) <= 3 and all(s['grid'][i] // 12 == 0 for i in tiled if EMPTY < s['grid'][i] < RW) and s['grid'][LV.ORDER[-1]] == code('A2') and LV.ORDER[-1] == 4
          and any(s['tile'][i] == 1 and s['grid'][i] == code('A2') for i in tiled),
          f'nel cespuglio del 1º tabellone solo Semi e qualche Germoglio (2 posti sono premi), niente più Fiore in fondo; un Germoglio nel cespuglio rado, per la guida ({hid})')
    eg, et, _, ech = LV.build(LV.hidden_of(LV.RICETTE[0]), [], 1)
    check(len(ch1) == 2 and ch1 == sorted(ech) and [s['grid'][i] for i in ech] == [RW, RW + 12] and all(s['tile'][i] in (1, 2) for i in ch1) and not s.get('chest'),
          f'2 premi 1× nel cespuglio del 1º tabellone (1 carica, poi 1 moneta), nei posti dei forzieri del simulatore ({ch1})')
    check(et[BIN] == 3, 'anche nel simulatore la casella in basso a destra è la compostiera')
    check(grades(s['grid']) == eg and s['tile'] == et, 'primo tabellone uguale a quello del simulatore (tools/livelli.py)')
    js_rec = [[l['cover'], [tuple(x) for x in l['hidden']], [(t['g'], t['n']) for t in l['tasks']]] for l in ART['levels']]
    py_rec = [[c, list(h), LV.missioni(L)] for L, (c, h) in enumerate(LV.RICETTE, 1)]
    shape = all(sum(n for _, n in h) == c and 15 <= c <= 22 and c >= .5 * 29 and all(1 <= g <= max(2, L - 1) for g, _ in h)
                and [t[0] for t in m] == [L + 2, L + 3, L + 4] and [t[1] for t in m] == [3, 2, 1] for L, (c, h, m) in enumerate(js_rec, 1))
    # regola dell'utente (1/12 sera): "(tutto quello coperto dal tabellone) × 2 = penultimo oggetto (circa)": il cespuglio di un tabellone,
    # tolti i pezzi dove ci sono i premi (prima forzieri), vale circa 2^(G−3) semi (metà del pezzo G−1); nei primi 2 è il minimo possibile (quasi solo semi)
    tops = [max(g for g, _ in h) for L, (c, h, m) in enumerate(js_rec, 1)]
    vals = pg.evaluate("[1, 2, 3, 4, 5, 6, 7, 8].map(L => { const st = __v2.level.build(L, []); return st.grid.reduce((a, x) => a + (x < 0 || x >= __v2.K.RW ? 0 : 2 ** (x % 12)), 0); })")
    rule = [2 ** (L + 1) for L in range(1, 9)]
    check(js_rec == py_rec and shape and all(l['area'] and all(t['t'] and t['ok'] for t in l['tasks']) for l in ART['levels'])
          and tops == [2, 1, 2, 3, 4, 5, 6, 7] and all(.85 * r <= v <= 1.15 * r for v, r in zip(vals[2:], rule[2:])) and vals[0] <= 17 and vals[1] <= 14 and all(b >= a for a, b in zip(vals[1:], vals[2:])),
          f'ricette e missioni di art/mondo1.js uguali a quelle del simulatore: cespuglio dal 50% al 75% del tabellone; tutto il coperto vale circa metà del penultimo oggetto (in semi {vals}, regola {rule}; nei primi 2 il minimo), niente pezzo obiettivo − 1 in fondo, il più alto {tops}; missioni 3 × G−2, 2 × G−1, 1 × G')
    b3 = pg.evaluate("(() => { const st = __v2.level.build(3, []); return __v2.level.order.filter(i => st.tile[i] !== 0 && st.tile[i] !== 3).map(i => st.grid[i] >= __v2.K.RW ? 0 : st.grid[i] % 12 + 1); })()")
    b5 = pg.evaluate("(() => { const st = __v2.level.build(5, []); return __v2.level.order.filter(i => st.tile[i] !== 0 && st.tile[i] !== 3).map(i => st.grid[i] >= __v2.K.RW ? 0 : st.grid[i] % 12 + 1); })()")
    check(all(dict(h).get(1, 0) >= 3 for c, h in LV.RICETTE[:5]) and all(1 not in dict(h) for c, h in LV.RICETTE[5:]) and b3[-1] == 2 and b5[-1] == 4 and b5[:-1] != sorted(b5[:-1]) and len(set(b5[:6])) >= 2
          and pg.evaluate("__v2.level.spawnW") == LV.SPAWN_W == [8, 4, 2, 1],
          f"semi nel cespuglio nei primi 5 tabelloni; i pezzi sono mescolati, in fondo uno dei più alti (tabellone 5: {b5}); dal pulsante più spesso il Seme (8:4:2:1)")
    rng = random.Random(3); bcases = []
    for L in range(1, 9):
        for _ in range(3): bcases.append((L, sorted(rng.choice([1, 1, 2, 3, 4, 5, 6]) for _ in range(rng.randrange(0, 12)))))
    bcases.append((8, [1] * 40)); bcases.append((7, [3, 3, 2, 2, 1] * 4))
    js = pg.evaluate("cs => cs.map(([L, c]) => { const st = __v2.level.build(L, c.map(g => __v2.K.SEED + g - 1)); const R = __v2.K.RW; return [st.grid.map(x => x < 0 || x >= R ? 0 : x % 12 + 1), st.tile.map((t, i) => t === 0 && st.grid[i] >= R ? 4 : t), st.tiles0, st.unlocked, st.queue.map(x => x % 12 + 1), st.grid.map((x, i) => x >= R ? i : -1).filter(i => i >= 0)]; })", bcases)
    bad = 0
    for (L, carry), j in zip(bcases, js):
        g, t, q, ch = LV.build(LV.hidden_of(LV.RICETTE[L - 1]), list(carry), L)
        bad += [g, t, LV.RICETTE[L - 1][0], 0, q, sorted(ch)] != j
    check(bad == 0 and js[-2][4] == [1] * (40 - (29 - LV.RICETTE[7][0])), f'tutti i tabelloni, con i pezzi del tabellone prima (anche quando non ci stanno: quelli in più in coda), e i premi nei posti dei forzieri, uguali al simulatore ({len(bcases)} casi; premi per tabellone {[len(j[5]) for j in js[::3][:8]]})')
    tot, wout, wlog = LV.world(verbose=False)
    MAXE, STE = pg.evaluate("[__v2.K.MAX_E, __v2.K.START_E]")
    t3 = [o['taps'] for o in wout]; op3 = [round(o['open'], 2) for o in wout]
    check(all(o['compost'] == 0 for o in wout) and 4600 <= tot <= 5800 and MAXE == 200 and STE == 100 and len(wlog) == 24 and tot == sum(t3),
          f"simulatore con la consegna automatica (1/12 sera): mai bloccato; {tot} tocchi a mondo, tabelloni {t3} (in giorni: tools/durata.py)")
    check(t3[0] >= 20 and all(b > a for a, b in zip(t3, t3[1:])) and t3[0] + t3[1] >= STE and all(x >= .9 for x in op3),
          f"il tabellone aiuta ma non toglie le cariche: ogni tabellone costa più del precedente ({t3}; prima, giocando solo i tabelloni, 3 tocchi in tutto), le 100 cariche iniziali finiscono entro il 2º, il cespuglio si apre tutto ({op3})")
    check([o['area'] for o in wout] == [L + 1 for L in range(1, 9)] and [(z, c) for z, c, _ in wlog] == [(z, c) for z in range(1, 9) for c in range(3)]
          and all(wlog[3 * L - 1][2] == sum(t3[:L]) for L in range(1, 9)),
          f"giardino e tabelloni vanno insieme: la terza missione di ogni zona si chiude con l'obiettivo del tabellone, allo stesso tocco ({[x[2] for x in wlog[2::3]]})")
    fr = [i for i in tiled if any(s['tile'][k] == 0 for k in nbs(i))]
    check(all(s['tile'][i] == 1 for i in fr) and all(s['tile'][i] == 2 for i in tiled if i not in fr) and s['tile'].count(2) > 0,
          f"cespuglio accanto all'area libera rado ({s['tile'].count(1)}), il resto fitto ({s['tile'].count(2)})")
    check(all(s['grid'][i] == EMPTY for i in range(SIZE) if s['tile'][i] == 0), 'area libera vuota')
    check(s['energy'] == 100 and pg.locator('#eVal').inner_text() == '100' and pg.evaluate("__v2.time.rate()") == 240 and 'ricarica ogni 4:00' in pg.locator('#eRate').inner_text(),
          'si parte con 100 ⚡ e ricarica ogni 4:00')
    check(s['bag'] == [] and pg.locator('[data-slot], [data-buy], #bag, #trash').count() == 0, 'niente zaino e niente riga sotto il tabellone')
    bar = pg.evaluate("[...document.querySelectorAll('#goal .li')].map(e => [+e.dataset.g, e.className.replace('li ', ''), e.querySelector('img').alt])")
    check(len(bar) == 12 and [b[2] for b in bar] == A and bar[4][1] == 'tgt' and 'Obiettivo!' in pg.locator('#goal .tgt').inner_text() and all(b[1] == 'next' for b in bar[:4])
          and all(b[1] == 'after' for b in bar[5:]) and pg.locator('#goal .ln').count() == 11 and pg.locator('#goal .ln.on').count() == 0 and 'Obiettivo: Pianta fiorita' in pg.locator('#goal .lvh').inner_text() and 'ivello' not in pg.locator('#goal').inner_text(),
          'barra in alto come Merge Smith: i 12 oggetti dal Seme all\'Albero delle stelle, la Pianta fiorita nel riquadro rosso "Obiettivo!", "Obiettivo: Pianta fiorita" (niente "livello")')
    vis = pg.evaluate("(() => { const t = document.getElementById('lvtrack').getBoundingClientRect(), g = document.querySelector('#goal .tgt').getBoundingClientRect(); return g.left >= t.left - 1 && g.right <= t.right + 1; })()")
    tks = pg.evaluate("[...document.querySelectorAll('#goal .tk')].map(b => [b.querySelector('.tt').textContent, b.querySelector('.tn').textContent, b.querySelector('img').alt, b.className, Math.round(b.querySelector('img').getBoundingClientRect().width), getComputedStyle(b.querySelector('img')).opacity])")
    check(vis and tks == [['Piantina', '0/3', 'Piantina', 'tk big', 50, '1'], ['Fiore', '0/2', 'Fiore', 'tk big', 50, '1'], ['Pianta fiorita', '0/1', 'Pianta fiorita', 'tk big', 50, '1']],
          f"l'obiettivo si vede nella barra; sotto le 3 missioni con l'oggetto grande, quanti ne hai e il suo nome (0/3 Piantina, 0/2 Fiore, 0/1 Pianta fiorita) ({tks})")

    # ---------- 3b) cesta: un seme a ogni tocco, subito ----------
    pg.locator('#gen').click(); s = S(pg)
    spawned = [i for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY]
    top_free = next(i for i in range(SIZE) if s['tile'][i] == 0)
    check(s['energy'] == 99 and len(spawned) == 1 and spawned[0] == top_free == 15 and s['grid'][spawned[0]] == 0, f"il pulsante costa 1 ⚡ e mette subito un Seme nella prima casella libera dall'alto, appena sotto il cespuglio ({spawned})")
    gb_ = pg.locator('#gen').bounding_box(); tb_ = pg.locator('#energy').bounding_box(); fb_ = pg.locator('#phase').bounding_box()
    check(pg.locator('#eVal').inner_text() == '99' and pg.locator('#energy #eVal').count() == 1, 'cariche in basso a sinistra: 100 → 99 al primo tocco')
    check(tb_['x'] + tb_['width'] <= gb_['x'] + 1 and fb_['x'] >= gb_['x'] + gb_['width'] - 1 and abs((tb_['y'] + tb_['height'] / 2) - (gb_['y'] + gb_['height'] / 2)) < 20
          and '+1 tra' in pg.locator('#energy').inner_text() and pg.locator('#phase').inner_text().replace('\n', ' ') == 'Fase: 1/12',
          f"in basso come Merge Smith: a sinistra cariche e ricarica, in mezzo la cesta, a destra la fase ({pg.locator('#phase').inner_text()!r})")
    check(pg.locator('#goal .li.got').count() == 1 and pg.locator('#goal .li[data-g="1"]').get_attribute('class') == 'li got', 'nella barra il Seme si accende')
    pg.evaluate("__v2.rw.rnd(() => .5)")                              # niente premio del 4% in questi 6 tocchi (a caso faceva fallire la prova)
    for _ in range(6): pg.locator('#gen').click(delay=0)
    pg.evaluate("__v2.rw.rnd(null)")
    s = S(pg); n = sum(1 for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY)
    check(pg.locator('#eVal').inner_text() == '93' and n == 7 and all(s['grid'][i] == 0 for i in range(SIZE) if s['tile'][i] == 0 and s['grid'][i] != EMPTY), '6 tocchi rapidi = 6 Semi subito, il numerone scende (93)')
    txt = pg.locator('#eNext').inner_text()
    check(txt.startswith('+1 tra 3:') or txt.startswith('+1 tra 4:00'), f'timer della prossima carica ({txt})')
    setup(pg, board(A1=[15, 16, 25])); pg.evaluate("__v2.rw.rnd(() => .5)")   # niente premio del 4% dal pulsante: qui si contano i semi
    mid = pg.evaluate("""async () => { const p = __v2.act.dropOn('board', 25, {kind: 'cell', i: 16}); for (let k = 0; k < 3; k++) __v2.act.spawn();
      const m = [__v2.busy(), __v2.S().grid.filter(x => x === 0).length]; await p; return m; }""")
    wait_idle(pg); s = S(pg); pg.evaluate("__v2.rw.rnd(null)")
    check(mid[0] and mid[1] == 5 and s['grid'][16] == code('A2') and s['grid'].count(code('A1')) == 4, f'la cesta funziona anche mentre una fusione si anima: semi subito e fusione giusta ({mid})')

    # ---------- 3b2) 10 tocchi al secondo col dito, con il volo dalla cesta ----------
    cdp0 = ctx.new_cdp_session(pg)
    setup(pg, extra='S.energy = 100;')
    gx, gy = sel_xy(pg, '#gen')
    pg.evaluate("window.__flies = 0; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => n.dataset && n.dataset.fx === 'volo' && __flies++))).observe(document.body, {childList: true})")
    t0 = time.time()
    for k in range(20):
        cdp0.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': gx + (k % 3) * 6 - 6, 'y': gy}]})
        cdp0.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        if k == 9: mid = pg.evaluate("__v2.S().grid.filter(x => x >= 0).length")
        time.sleep(max(0, t0 + (k + 1) * 0.1 - time.time()))
    s = S(pg); n = sum(1 for x in s['grid'] if x != EMPTY)
    flies = pg.evaluate("__flies"); pg.wait_for_timeout(700)
    hidden = pg.evaluate("[...document.querySelectorAll('#board img.pc')].filter(i => i.style.opacity === '0').length")
    check(n == 20 and s['energy'] == 80 and mid == 10, f'10 tocchi al secondo per 2 secondi = 20 semi, nessuno perso ({n}, a metà {mid})')
    check(flies == 20 and hidden == 0, f'ogni seme vola dalla cesta alla casella e poi si vede ({flies} voli, {hidden} ancora nascosti)')
    redraw = pg.evaluate("""async () => { __v2.set(S => { S.grid.fill(-1); S.energy = 100; }); await new Promise(r => setTimeout(r, 100));
      const cv = document.getElementById('crust'), d0 = +cv.dataset.draws;
      for (let k = 0; k < 10; k++) { __v2.act.spawn(); await new Promise(r => requestAnimationFrame(r)); }
      await new Promise(r => setTimeout(r, 300)); return +cv.dataset.draws - d0; }""")
    check(redraw == 0, f'toccando la cesta il cespuglio non si ridisegna (così il volo non scatta sul telefono): {redraw} ridisegni')
    cost = pg.evaluate("""() => { __v2.set(S => { S.grid.fill(-1); S.tile.fill(0); S.energy = 100; });
      const t = performance.now(); for (let k = 0; k < 30; k++) __v2.act.spawn(); return (performance.now() - t) / 30; }""")
    check(cost < 6, f'un tocco sulla cesta costa {cost:.2f} ms (ben sotto i 100 ms tra un tocco e l\'altro)')
    pg.wait_for_timeout(300)
    pg.evaluate("""() => { __v2.set(S => { S.grid.fill(-1); S.tile.fill(0); S.energy = 100; }); window.__tt = []; window.__vis = [];
      document.getElementById('gen').addEventListener('pointerdown', () => __tt.push(performance.now()), true);
      const bd = document.getElementById('board');
      (function poll() { const n = [...bd.querySelectorAll('img.pc')].filter(i => getComputedStyle(i).opacity === '1').length;
        while (__vis.length < n) __vis.push(performance.now()); if (__vis.length < 10) requestAnimationFrame(poll); })(); }""")
    t0 = time.time()
    for k in range(10):
        cdp0.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': gx, 'y': gy}]})
        cdp0.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        time.sleep(max(0, t0 + (k + 1) * 0.1 - time.time()))
    pg.wait_for_timeout(900)                               # l'ultimo seme vola ~550 ms dopo l'ultimo tocco: con 500 ms di attesa a volte mancava
    tt, vis_ = pg.evaluate("[__tt, __vis]"); lat = [b_ - a_ for a_, b_ in zip(tt, vis_)]
    SPMS = pg.evaluate("__v2.K.SPAWN_MS")
    check(len(lat) == 10 and SPMS == 500 and 500 <= min(lat) and max(lat) < 650, f'10 tocchi al secondo: ogni seme vola dal centro della cesta alla casella in almeno mezzo secondo (in media {sum(lat) / max(1, len(lat)):.0f} ms, da {min(lat or [0]):.0f} a {max(lat or [0]):.0f} ms)')
    pg.wait_for_timeout(400)

    # ---------- 3c-d) spostamento e pezzo diverso (mouse) ----------
    setup(pg, board(A1=[25], B1=[26]))
    mouse_drag(pg, cell_xy(pg, 25), cell_xy(pg, 15)); wait_idle(pg); s = S(pg)
    check(s['grid'][15] == code('A1') and s['grid'][25] == EMPTY, 'spostamento su casella vuota')
    mouse_drag(pg, cell_xy(pg, 15), cell_xy(pg, 26)); hop = pg.locator('[data-fx="salto"]').count(); wait_idle(pg); s = S(pg)
    check(s['grid'][26] == code('A1') and s['grid'][15] == EMPTY and s['grid'][27] == code('B1') and hop == 1,
          f'su un pezzo diverso niente scambio: il trascinato prende il posto e quello sotto salta nella casella libera più vicina, nella direzione della spinta (27) ({hop} salto)')
    setup(pg, board(A1=[11], B1=[12], C1=[13, 7, 17]))
    mouse_drag(pg, cell_xy(pg, 11), cell_xy(pg, 12)); wait_idle(pg); s = S(pg)
    check(s['grid'][12] == code('A1') and s['grid'][11] == EMPTY and s['grid'][8] == code('B1'), 'spinto da sinistra con destra, sopra e sotto occupate: va in diagonale in avanti (8)')
    g_ = [code('C1')] * SIZE; g_[11] = code('A1'); g_[12] = code('B1'); setup(pg, g_)
    mouse_drag(pg, cell_xy(pg, 11), cell_xy(pg, 12)); wait_idle(pg); s = S(pg)
    check(s['grid'][12] == code('A1') and s['grid'][11] == code('B1'), 'tabellone pieno: l\'unica casella libera è quella da cui arrivi, e va lì')

    # ---------- 3d2) presa su tutto il quadrato, non solo sul disegno ----------
    cdp = ctx.new_cdp_session(pg)
    def cell_box(i): return pg.locator(f'[data-cell="{i}"]').bounding_box()
    setup(pg, board(B1=[25]))
    b0 = cell_box(25); corner = (b0['x'] + 2, b0['y'] + 2)
    t1 = cell_box(18); tcorner = (t1['x'] + t1['width'] - 2, t1['y'] + t1['height'] - 2)
    touch_drag(cdp, corner, tcorner); wait_idle(pg); s = S(pg)
    ok1 = s['grid'][18] == code('B1') and s['grid'][25] == EMPTY
    b1 = cell_box(18); line = (b1['x'] + b1['width'] + 0.5, b1['y'] + b1['height'] / 2)
    mouse_drag(pg, (b1['x'] + b1['width'] - 1, b1['y'] + 3), cell_xy(pg, 7)); wait_idle(pg); s = S(pg)
    ok2 = s['grid'][7] == code('B1')
    b2 = cell_box(10); edge = (b2['x'] - 4, b2['y'] + b2['height'] / 2)
    setup(pg, board(B1=[10]))
    touch_drag(cdp, edge, cell_xy(pg, 13)); wait_idle(pg); s = S(pg)
    ok3 = s['grid'][13] == code('B1')
    check(ok1 and ok2 and ok3, f'il pezzo si prende e si lascia da tutto il quadrato: angoli, righe della griglia, bordo del tabellone ({ok1}, {ok2}, {ok3})')
    check(pg.evaluate("[__v2.cellAt(%f, %f), __v2.cellAt(%f, %f)]" % (line[0], line[1], corner[0], corner[1])) in ([19, 25], [18, 25]), 'sulle righe della griglia la casella è quella più vicina, mai "nessuna"')

    # ---------- 3e) fusione a 2 (dito): solo lasciandolo SOPRA ----------
    setup(pg, board(A1=[20, 21, 29]), extra='S.found = {};')
    touch_drag(cdp, cell_xy(pg, 29), cell_xy(pg, 22)); wait_idle(pg); s = S(pg)
    check(s['grid'][22] == code('A1') and s['grid'][20] == code('A1') and s['grid'][21] == code('A1') and s['grid'][29] == EMPTY, 'lasciato ACCANTO a 2 Semi uguali: si sposta e basta')
    sc0 = S(pg)['score']
    touch_drag(cdp, cell_xy(pg, 22), cell_xy(pg, 21))
    try: pg.wait_for_function("__v2.party()", timeout=3000); party = True
    except Exception: party = False
    ptxt = pg.locator('#party').inner_text() if party else ''
    wait_idle(pg); s = S(pg)
    check(s['grid'][21] == code('A2') and s['grid'][20] == code('A1') and s['grid'][22] == EMPTY, 'col dito, lasciato SOPRA un Seme: 2 Semi → 1 Germoglio dove l\'hai lasciato; il terzo Seme accanto resta (niente gruppi)')
    check(party and 'Germoglio' in ptxt and '+2' in ptxt and '+20' not in ptxt and s['found'].get('A2') is not None and s['coins'] >= 2, f'festa per il pezzo nuovo con premio ({ptxt.splitlines()[:4]})')
    check(s['score'] == sc0 + 20, f"punti: Germoglio = 10 × 2º gradino = +20 ({s['score'] - sc0})")
    setup(pg, board(A1=[15, 16, 17, 29]))
    mouse_drag(pg, cell_xy(pg, 29), cell_xy(pg, 16)); wait_idle(pg); s = S(pg)
    check(s['grid'][16] == code('A2') and s['grid'][15] == code('A1') and s['grid'][17] == code('A1') and s['grid'][29] == EMPTY, 'con altri Semi intorno si fondono solo il trascinato e quello sotto')
    setup(pg, board(A3=[15, 29])); sc0 = S(pg)['score']
    a, b = cell_xy(pg, 29), cell_xy(pg, 15); pg.mouse.move(*a); pg.mouse.down()
    for k in range(1, 9): pg.mouse.move(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8)
    prev = pg.evaluate("(() => { const r = document.querySelector('[data-cell=\"15\"] .res img'); return r ? r.getAttribute('src') : ''; })()")
    pg.mouse.up(); wait_idle(pg); s = S(pg)
    now_src = pg.locator('[data-cell="15"] img.pc').get_attribute('src')
    check(s['grid'][15] == code('A4') and s['grid'][29] == EMPTY and s['score'] == sc0 + 40 and prev == now_src, f'basta una coppia: 2 Piantine → 1 Fiore (+40 punti), e mentre trascini l\'anteprima mostra il Fiore ({prev.split("/")[-1]})')
    setup(pg, board(A1=[16, 29], A2=[11, 17, 18]))
    pg.evaluate("window.__banners = []; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => n.classList && n.classList.contains('banner') && __banners.push(n.textContent)))).observe(document.getElementById('boardWrap'), {childList: true})")
    mouse_drag(pg, cell_xy(pg, 29), cell_xy(pg, 16)); pg.wait_for_timeout(700); wait_idle(pg); s = S(pg)
    check(s['grid'].count(code('A2')) == 4 and code('A3') not in s['grid'] and pg.evaluate("window.__banners") == [], 'niente combo: il Germoglio nuovo accanto ad altri Germogli resta lì')

    # ---------- 3i) il 12º non si fonde ----------
    setup(pg, board(B12=[15, 29]))
    mouse_drag(pg, cell_xy(pg, 29), cell_xy(pg, 15)); wait_idle(pg); s = S(pg)
    check(s['grid'][15] == code('B12') and s['grid'][29] == code('B12') and 'ultimo gradino' in pg.locator('#toast').inner_text(), 'due pezzi del 12º non si fondono (il pezzo torna e lo dice)')

    # ---------- 3j-k) cespuglio e ricarica più corta ----------
    tile = [0] * SIZE; tile[17] = 2; tile[15] = 1; tile[10] = 2
    g = board(C1=[15, 20, 29], A1=[25]); g[17] = code('A5'); g[10] = code('B4')
    setup(pg, g, tile, extra='S.unlocked = 0; S.tiles0 = 12;')
    mouse_drag(pg, cell_xy(pg, 29), cell_xy(pg, 17)); wait_idle(pg); s = S(pg)
    check(s['grid'][29] == code('C1') and s['tile'][17] == 2 and 'coperte' in pg.locator('#toast').inner_text(), 'sul cespuglio fitto non si appoggia: il pezzo torna al suo posto')
    mouse_drag(pg, cell_xy(pg, 25), cell_xy(pg, 15)); wait_idle(pg); s = S(pg)
    check(s['grid'][25] == code('A1') and s['grid'][15] == code('C1') and s['tile'][15] == 1 and 'cespuglio' in pg.locator('#toast').inner_text(), 'pezzo diverso sul cespuglio rado: torna al suo posto e lo dice')
    mouse_drag(pg, cell_xy(pg, 29), cell_xy(pg, 16)); wait_idle(pg); s = S(pg)
    check(s['grid'][16] == code('C1') and s['tile'][15] == 1, 'lasciato accanto al pezzo uguale nel cespuglio: si sposta, il cespuglio resta')
    crust_js = "(() => { const d = document.getElementById('crust').dataset; const c = d.cracks ? d.cracks.split(',').map(Number) : []; return [+d.rock, c.length, c]; })()"
    crust0 = pg.evaluate(crust_js)[:2]
    mouse_drag(pg, cell_xy(pg, 16), cell_xy(pg, 15)); t_free = time.time()
    while pg.evaluate("__v2.busy()") and time.time() - t_free < 3: pg.wait_for_timeout(15)
    t_free = time.time() - t_free; leaves_now = pg.locator('.frag[data-fx="foglia"]').count(); fx = 0; fl = []; frags = 0; shat = 0; stay = 0
    for _ in range(60):
        frags = max(frags, pg.locator('.frag[data-fx="foglia"]').count()); shat = max(shat, pg.locator('.shatter[data-fx="rottura"]').count())
        stay = max(stay, pg.locator('.frag[data-fx="fogliolina"]').count())
        fx = max(fx, pg.locator('.spark[data-fx="ricarica"]').count()); fl = fl or pg.locator('.floaty[data-fx="ricarica"]').all_inner_texts()
        if fl: break
        pg.wait_for_timeout(50)
    wait_idle(pg); s = S(pg)
    check(t_free < .5 and leaves_now >= 3, f'il cespuglio si apre e si può giocare subito ({t_free:.2f} s), mentre le foglie volano ancora ({leaves_now})')
    check(s['grid'][15] == code('C2') and s['tile'][15] == 0 and s['grid'][20] == code('C1') and s['grid'][16] == EMPTY, 'lasciato SOPRA il pezzo uguale nel cespuglio rado: si fondono e il cespuglio si apre (il terzo uguale accanto resta)')
    check(s['tile'][10] == 1 and s['tile'][17] == 2, 'il cespuglio fitto accanto alla casella aperta diventa rado (si vede il pezzo), quello non accanto resta fitto')
    pg.wait_for_timeout(100); crust1 = pg.evaluate(crust_js)
    check(crust0 == [3, 1] and crust1[0] == 2 and crust1[2] == [10] and frags >= 5 and shat == 1 and stay == 3,
          f'cespuglio: quando si apre fruscia, le foglie volano e 3 foglioline restano sul pezzo; i rametti passano sulla casella accanto ({crust0} → {crust1[:2]}, {frags} foglie, {stay} foglioline)')
    shards = pg.evaluate("""async () => { const A = window.ART[1], bush = A.crust; A.crust = A.rock;
      __v2.fx.crustBreak(10, 1); await new Promise(r => setTimeout(r, 120));
      const n = [document.querySelectorAll('.shatter[data-fx="rottura"] .shard').length, document.querySelectorAll('.frag[data-fx="frammento"]').length];
      A.crust = bush; return n; }""")
    pg.wait_for_timeout(1700)
    check(shards[0] == 4 and shards[1] >= 3, f'la roccia (pronta per un altro mondo) si rompe ancora in 4 pezzi e frammenti ({shards})')
    r1 = pg.evaluate("__v2.time.rate()")
    check(s['unlocked'] == 1 and abs(r1 - 232.5) < 1e-6 and 'ricarica ogni 3:53' in pg.locator('#eRate').inner_text(), f'casella aperta: ricarica da 4:00 a 3:52,5 (−90 s / 12 caselle del livello 1 = {240 - r1:.1f} s)')
    check(fx > 0 and any('7,5 s' in x for x in fl), f'effetto: scintille verso la carica e "−7,5 s" ({fx} scintille, {fl})')
    pg.evaluate("__v2.set(S => { S.unlocked = 12; })")
    check(pg.evaluate("__v2.time.rate()") == 150 and 'ricarica ogni 2:30' in pg.locator('#eRate').inner_text(), 'cespuglio tutto aperto: ricarica ogni 2:30')
    pg.screenshot(path=os.path.join(SHOTS, 'fase1_tessere.png'))

    # ---------- 3l2) dalla cesta oggetti a caso secondo il tabellone ----------
    got = {}
    for L_ in (1, 2, 3, 4, 5, 6, 7, 8):
        seen_ = set()
        for _ in range(5):
            setup(pg, None, TB, extra=f"S.level = {L_}; S.energy = 200;")
            pg.evaluate("for (let k = 0; k < 24; k++) __v2.act.spawn()"); pg.wait_for_timeout(50)
            seen_ |= {x % 12 + 1 for x in S(pg)['grid'] if x != EMPTY}
        got[L_] = sorted(seen_)
    check(got == {1: [1], 2: [1], 3: [1, 2], 4: [1, 2], 5: [1, 2, 3], 6: [1, 2, 3], 7: [1, 2, 3, 4], 8: [1, 2, 3, 4]} and pg.evaluate("[1,2,3,4,5,6,7,8].map(__v2.spawnTop)") == [1, 1, 2, 2, 3, 3, 4, 4],
          f'dalla cesta: tabelloni 1-2 solo Semi, 3-4 anche Germogli, 5-6 anche Piantine, 7-8 anche Fiori ({got})')
    pg.wait_for_timeout(700)

    # ---------- 3l-m) cariche ad app chiusa, cariche finite ----------
    pg.evaluate("__v2.set(S => { S.energy = 50; S.unlocked = 0; S.tiles0 = 12; S.eAt = Date.now() - 20 * 60000 - 1000; })"); reload_game(pg)
    check(S(pg)['energy'] == 55, 'app chiusa per 20 minuti con la ricarica a 4:00: +5 ⚡')
    pg.evaluate("__v2.set(S => { S.energy = 50; S.unlocked = 6; S.tiles0 = 12; S.eAt = Date.now() - 975 * 1000 - 1000; })"); reload_game(pg)
    check(S(pg)['energy'] == 55 and pg.evaluate("__v2.time.rate()") == 195, 'con metà cespuglio aperto la ricarica è 3:15: 16 minuti e 15 = +5 ⚡')
    pg.evaluate("__v2.set(S => { S.energy = 198; S.eAt = Date.now() - 1000 * 60000; })"); reload_game(pg)
    check(S(pg)['energy'] == 200, 'mai oltre 200 con la ricarica')
    pg.evaluate("__v2.set(S => { S.energy = 0; S.eAt = Date.now(); })")
    before = S(pg)['grid']; pg.locator('#gen').click(); pg.wait_for_timeout(150)
    check(S(pg)['grid'] == before and 'Cariche finite' in pg.locator('#toast').inner_text(), 'senza cariche la cesta non dà semi e lo dice')
    pg.evaluate("__v2.set(S => { S.energy = 10; })")
    setup(pg, [0] * SIZE)
    pg.locator('#gen').click(); pg.wait_for_timeout(150)
    check(S(pg)['energy'] == 10 and 'pieno' in pg.locator('#toast').inner_text(), 'tabellone pieno: la cesta trema e avvisa, nessuna carica spesa')

    # ---------- 3o) compostiera: metà dei semi che è costato (massimo 20, i semi niente) ----------
    setup(pg, board(A3=[25], A1=[27], A9=[26]), TB, extra='S.energy = 50;')
    a = cell_xy(pg, 25); b = cell_xy(pg, 29)
    pg.mouse.move(*a); pg.mouse.down()
    for k in range(1, 9): pg.mouse.move(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8)
    badge = pg.locator('[data-cell="29"] .binN').inner_text(); aim = pg.evaluate("document.querySelector('[data-cell=\"29\"]').classList.contains('aim')")
    pg.mouse.up(); wait_idle(pg); t_ = pg.locator('#toast').inner_text(); pg.wait_for_timeout(1500); s = S(pg)
    check(badge == '+2 ⚡' and aim and s['grid'][25] == EMPTY and s['energy'] == 52 and pg.locator('#eVal').inner_text() == '52' and '+2' in t_ and pg.locator('.binN').count() == 0,
          f'Piantina (4 semi) nella compostiera: mentre la porti segna "+2 ⚡", poi sparisce e le 2 cariche volano alla cesta ({badge}, {s["energy"]}, {t_})')
    mouse_drag(pg, cell_xy(pg, 27), cell_xy(pg, 29)); wait_idle(pg); s = S(pg)
    check(s['grid'][27] == EMPTY and s['energy'] == 52 and 'non rendono' in pg.locator('#toast').inner_text(), 'un Seme si butta ma non rende cariche')
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 29)); wait_idle(pg); pg.wait_for_timeout(1500); s = S(pg)
    check(s['grid'][26] == EMPTY and s['energy'] == 72, f'un pezzo grande rende al massimo 20 cariche ({s["energy"]} = 52 + 20)')
    check(pg.evaluate("[1, 2, 3, 4, 5, 6, 12].map(g => __v2.act.compostOf(g - 1))") == [0, 1, 2, 4, 8, 16, 20], 'resa per gradino: 0, 1, 2, 4, 8, 16, poi al massimo 20')
    g_ = [code('B1')] * SIZE; g_[29] = EMPTY; g_[28] = EMPTY
    setup(pg, g_, TB, extra='S.energy = 50;'); pg.locator('#gen').click(); pg.wait_for_timeout(300); s = S(pg)
    pg.locator('#gen').click(); pg.wait_for_timeout(200); s2 = S(pg)
    check(s['grid'][28] != EMPTY and s['grid'][29] == EMPTY and s2['energy'] == 49 and 'cestino' in pg.locator('#toast').inner_text(), 'la cesta non mette mai un seme nella compostiera; a tabellone pieno ricorda la compostiera')
    setup(pg, board(A1=[23], B1=[24], C1=[19]), TB)
    mouse_drag(pg, cell_xy(pg, 23), cell_xy(pg, 24)); wait_idle(pg); s = S(pg)
    check(s['grid'][24] == code('A1') and s['grid'][29] == EMPTY and s['grid'][18] == code('B1'), 'spingendo un pezzo verso la compostiera, quello sotto va in un\'altra casella libera')
    pg.evaluate("__v2.act.tap(29)")
    check(pg.locator('#toast').inner_text().startswith('Cestino:') and 'cestino.webp' in pg.locator('[data-cell="29"] img.binImg').get_attribute('src') and pg.locator('[data-cell="29"] img.binImg').evaluate('i => i.naturalWidth') == 256,
          'tocco sul cestino (fino al 2/12 «compostiera»): spiega a cosa serve; il disegno è il cestino del riciclo')

    # ---------- 4a) barra e missioni sul tabellone ----------
    pg.evaluate("__v2.task.auto(true)")
    setup(pg, board(A3=[25, 26], A1=[27]), TB, extra="S.level = 1; S.done = false; S.garden = {}; S.tprog = {}; S.score = 0; S.found.A2 = S.found.A3 = S.found.A4 = S.found.A5 = 1;")
    bar = pg.evaluate("[...document.querySelectorAll('#goal .li')].map(e => e.className.replace('li ', ''))")
    tk0 = pg.locator('#goal [data-task="0"]')
    check(bar[:5] == ['got', 'got', 'got', 'next', 'tgt'] and pg.locator('#goal .ln.on').count() == 2 and tk0.locator('.tn').inner_text() == '0/3' and 'ready' not in tk0.get_attribute('class'),
          f'barra: la linea verde arriva al pezzo più grande sul tabellone (Piantina); la missione parte da 0/3 ({bar[:5]})')
    # consegna automatica (1/12 sera): i pezzi che servono alla zona volano nella missione appena sono liberi
    pg.evaluate("__v2.task.deliver()"); pg.wait_for_timeout(130); flying = pg.locator('[data-fx="volo"]').count(); pg.wait_for_timeout(400); s = S(pg)
    tk0 = pg.locator('#goal [data-task="0"]')
    check(flying >= 2 and s['grid'][25] == s['grid'][26] == EMPTY and s['grid'][27] == code('A1') and s['tprog'] == {'1-0': 2} and tk0.locator('.tn').inner_text() == '2/3' and 'ready' not in tk0.get_attribute('class')
          and s['garden'] == {} and pg.locator('.cell.tkm').count() == 0,
          f"consegna automatica: le 2 Piantine volano da sole nella missione, che segna 2/3; il Seme resta; niente più riquadri sui pezzi ({s['tprog']})")
    tk0.click(); pg.wait_for_timeout(100)
    tt0 = pg.locator('#toast').inner_text()
    check('servono 3 × Piantina' in tt0 and 'ne sono arrivati 2' in tt0 and S(pg)['garden'] == {}, f'missione non ancora piena: non parte e dice quanti pezzi sono arrivati ({tt0})')
    pg.locator('#goal [data-g="5"]').click(); pg.wait_for_timeout(80)
    check('Pianta fiorita' in pg.locator('#toast').inner_text() and 'obiettivo del tabellone' in pg.locator('#toast').inner_text(), 'tocco sull\'obiettivo nella barra: nome e "obiettivo del tabellone"')
    pg.evaluate(f"__v2.set(S => {{ S.grid[25] = {code('A2')}; S.grid[26] = {code('A2')}; }})")
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); wait_idle(pg); pg.wait_for_timeout(450); s = S(pg)
    tk0 = pg.locator('#goal [data-task="0"]')
    check('ready' in tk0.get_attribute('class') and tk0.locator('i').inner_text() == 'Vai!' and tk0.locator('.tn').inner_text() == '3/3' and s['grid'][25] == EMPTY and s['tprog'] == {'1-0': 3} and s['garden'] == {},
          f'la terza Piantina, appena creata con una fusione, vola via da sola: missione piena (3/3) con "Vai!", senza interrompere il gioco ({s["tprog"]})')
    pg.evaluate(f"__v2.set(S => {{ S.grid[20] = {code('A3')}; }})"); pg.evaluate("__v2.task.deliver()"); pg.wait_for_timeout(300)
    check(S(pg)['grid'][20] == code('A3') and S(pg)['tprog'] == {'1-0': 3}, 'a missione piena le Piantine in più restano sul tabellone (servono per andare avanti)')
    pg.evaluate("__v2.set(S => { S.grid[20] = -1; })")
    pg.screenshot(path=os.path.join(SHOTS, 'fase4_missione_pronta.png'))
    c0, sc0 = S(pg)['coins'], S(pg)['score']
    pg.evaluate("__v2.snd.clear()")
    tk0.click(force=True); pg.wait_for_timeout(550); gon = pg.evaluate("document.getElementById('garden').classList.contains('on')"); lay = pg.evaluate(LAYERS)
    pg.wait_for_timeout(700); clouds = pg.locator('[data-fx="nuvola"]').count()
    wait_idle(pg); s = S(pg); t_ = pg.locator('#toast').inner_text()
    check(gon and lay == [['stelle_prima.webp', '', ''], ['stelle_dopo.webp', 'm01.png', '1']] and s['grid'][27] == code('A1') and s['tprog'] == {},
          f'"Vai!": si apre il giardino e nel disegno si scopre il "dopo" con la maschera della missione ({lay})')
    lgm = pg.evaluate("__v2.snd.log()")
    check(clouds >= 4 and 'Piantine piantate!' in t_ and s['garden'].get('1-0') and not s['garden'].get('1-1') and 'missione' in lgm and 'nuvola' in lgm and 'tasto' not in lgm,
          f'mentre cambia, le nuvolette coprono il passaggio, col loro suono; poi "Piantine piantate!" ({clouds} nuvole, {lgm})')
    check(s['score'] == sc0 + 300 and s['coins'] == c0 + 3 and '1 di 24' in pg.locator('.ghead').inner_text(), f"premio: 100 punti per gradino e tante monete quanto il gradino (Piantina: +300 punti, +3 monete) ({s['score'] - sc0}, {s['coins'] - c0})")
    lay = pg.evaluate(LAYERS); needs = pg.evaluate("[...document.querySelectorAll('#garden .need')].map(b => [b.dataset.task, b.querySelector('img').alt, (b.querySelector('b') || {}).textContent || ''])")
    check(lay == [['stelle_prima.webp', '', ''], ['stelle_dopo.webp', 'm01.png', '']] and needs == [['1', 'Fiore', '×2'], ['2', 'Pianta fiorita', '']] and pg.locator('#garden .hit').count() == HITS[1] + HITS[2],
          f'nel giardino restano i fumetti delle altre 2 missioni (Fiore ×2, Pianta fiorita) ({needs})')
    check('done' in pg.locator('#gpanel [data-task="0"]').get_attribute('class') and pg.locator('#gpanel [data-task="0"] .ti b').inner_text() == '✓', 'nel pannello la missione fatta ha la spunta')
    pg.evaluate(f"__v2.set(S => {{ S.grid[15] = {code('A4')}; S.grid[16] = {code('A4')}; }})"); pg.evaluate("__v2.task.deliver()"); pg.wait_for_timeout(200)
    pg.evaluate("__v2.tab('garden')"); pg.wait_for_timeout(100)
    rdy = pg.locator('#garden .need[data-task="1"]').get_attribute('class')
    pg.locator('#garden .need[data-task="1"]').click(force=True); pg.wait_for_timeout(1700); wait_idle(pg); s = S(pg)
    lay = pg.evaluate(LAYERS)
    check('ready' in rdy and s['garden'].get('1-1') and s['grid'][15] == s['grid'][16] == EMPTY and 'Cancelletto fiorito!' in pg.locator('#toast').inner_text() and lay[1][1] == 'm01.png, m02.png',
          f'la missione piena si fa anche dal fumetto nel giardino (il fumetto pulsa); il "dopo" ora si vede su 2 maschere ({lay[1][1]})')
    pg.locator('#garden .need[data-task="2"]').click(force=True); pg.wait_for_timeout(150)
    on1 = pg.evaluate("[document.getElementById('game').classList.contains('on'), document.getElementById('garden').classList.contains('on')]"); tt1 = pg.locator('#toast').inner_text() if pg.locator('#toast.on').count() else ''
    pg.evaluate("__v2.tab('garden')"); pg.wait_for_timeout(100); pg.locator('#gpanel [data-task="2"]').click(); pg.wait_for_timeout(150)
    on2 = pg.evaluate("document.getElementById('game').classList.contains('on')")
    check(on1 == [True, False] and 'serve' not in tt1 and on2 and not S(pg)['garden'].get('1-2'), f'nel giardino, toccando la nuvoletta (o la scheda) di una missione non ancora piena si va al tabellone ({on1}, {tt1!r})')
    pg.evaluate("__v2.task.auto(false)")
    pg.evaluate("__v2.tab('garden')"); pg.wait_for_timeout(100)
    gfit = pg.evaluate("""(() => { const g = document.getElementById('garden').getBoundingClientRect(), t = document.querySelector('.tabs').getBoundingClientRect(), p = document.getElementById('gpanel').getBoundingClientRect(),
      h = document.querySelector('.ghead').getBoundingClientRect();
      const vis = [...document.querySelectorAll('#garden .need')].every(e => { const r = e.getBoundingClientRect(); return r.top >= h.bottom - 4 && r.bottom <= p.top + 4 && r.left >= 0 && r.right <= innerWidth; });
      return [vis, Math.round(g.bottom - t.top), Math.round(g.top - document.getElementById('bar').getBoundingClientRect().bottom), Math.round(g.width - innerWidth), p.bottom <= g.bottom]; })()""")
    check(gfit[0] and gfit[1] == 0 and gfit[2] == 0 and gfit[3] == 0 and gfit[4], f'giardino a pagina intera, con i fumetti visibili tra l\'intestazione e il pannello ({gfit})')
    imgs = pg.evaluate("[...document.querySelectorAll('img[data-ui], #garden img')].map(i => [i.getAttribute('src'), i.complete && i.naturalWidth > 0])")
    masks_ok = pg.evaluate("Promise.all(window.ART[1].garden.scene.masks.map(u => new Promise(r => { const i = new Image(); i.onload = () => r(i.naturalWidth === 512 && i.naturalHeight === 768); i.onerror = () => r(false); i.src = u; })))")
    check(imgs and all(ok for _, ok in imgs) and all(masks_ok) and len(masks_ok) == 24, f'disegni del giardino e 24 maschere caricati ({len(imgs)} immagini)')
    pg.screenshot(path=os.path.join(SHOTS, 'fase2_giardino.png'))

    # ---------- 4b) cambio di tabellone quando crei l'obiettivo ----------
    pg.evaluate("__v2.tab('game')")
    # le prime 2 missioni della zona sono già piene (i loro pezzi sono volati via man mano), col «Vai!» non ancora toccato
    pg.evaluate("__v2.task.auto(true)")
    setup(pg, board(A4=[25, 26], A2=[27], A3=[20]), TB, extra="S.level = 1; S.done = false; S.garden = {}; S.tprog = {'1-0': 3, '1-1': 2}; S.found = {A1: 1, A2: 1, A3: 1, A4: 1}; S.powers = {shovel: 0, shears: 0, magnet: 0};")
    pg.evaluate("window.__fx = {}; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => { if (n.dataset && n.dataset.fx) __fx[n.dataset.fx] = (__fx[n.dataset.fx] || 0) + 1; }))).observe(document.body, {childList: true})")
    c0 = S(pg)['coins']
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25))
    try: pg.wait_for_function("__v2.party()", timeout=3000); p1 = pg.locator('#party').inner_text()
    except Exception: p1 = ''
    pg.wait_for_timeout(400); wait1 = [S(pg)['level'], S(pg)['grid'][25] == code('A5'), S(pg)['garden']]
    pg.locator('#party').click(); slid = False; gseen = False; gdone = []
    for _ in range(400):
        slid = slid or pg.evaluate("document.getElementById('boardWrap').getAnimations().length > 0")
        if pg.evaluate("document.getElementById('garden').classList.contains('on')"): gseen = True; gdone = sorted(S(pg)['garden'])
        if S(pg)['level'] == 2 and not pg.evaluate("__v2.busy() || __v2.task.flowing()"): break
        pg.wait_for_timeout(50)
    pg.wait_for_timeout(300); s = S(pg); fx = pg.evaluate("__fx")
    free_ = {i: s['grid'][i] for i in range(SIZE) if s['grid'][i] != EMPTY and s['tile'][i] == 0}
    eg, et, *_ = LV.build(LV.hidden_of(LV.RICETTE[1]), [3, 2], 2)
    check('Pianta fiorita' in p1 and wait1 == [1, True, {}], f"creata la Pianta fiorita (nuova): prima la festa del pezzo nuovo, il resto aspetta ({wait1})")
    check(gseen and gdone == ['1-0', '1-1', '1-2'] and sorted(s['garden']) == ['1-0', '1-1', '1-2'] and s['tprog'] == {} and fx.get('nuvola', 0) >= 12,
          f"chiusa la festa: la Pianta fiorita vola nella terza missione (0/1 → 1/1), si apre il giardino e si vedono cambiare le missioni non ancora guardate: zona finita ({gdone}, {fx.get('nuvola')} nuvole)")
    check(fx.get('alla-cesta') == 2 and slid and s['level'] == 2 and pg.evaluate("document.getElementById('game').classList.contains('on')"),
          f"poi si torna da soli al tabellone: i 2 pezzi rimasti volano nella cesta, il tabellone esce a sinistra ed entra il nuovo, i pezzi escono dalla cesta ({fx})")
    check(free_ == {15: code('A3'), 16: code('A2')} and code('A5') not in s['grid'] and grades(s['grid']) == eg and s['tile'] == et and s['tiles0'] == LV.RICETTE[1][0] and s['coins'] == c0 + 5 + 3 + 4 + 5,
          f"tabellone nuovo: cespuglio con la sua ricetta e i pezzi rimasti nelle prime caselle libere dall'alto; l'obiettivo non passa (è nella missione); +5 monete del tabellone e i premi delle 3 missioni (3, 4, 5) ({free_})")
    check('Obiettivo: Cespuglietto fiorito' in pg.locator('#goal .lvh').inner_text() and pg.locator('#fVal').inner_text() == '5/12' and pg.locator('#goal .tgt').get_attribute('data-g') == '6'
          and [pg.locator(f'#goal [data-task="{c_}"] .tn').inner_text() for c_ in range(3)] == ['0/3', '0/2', '0/1'] and pg.locator('#goal [data-task="0"] img').get_attribute('alt') == 'Fiore',
          'obiettivo Cespuglietto fiorito; in alto le 3 missioni della zona dopo (Fiore 0/3 …)')
    pg.screenshot(path=os.path.join(SHOTS, 'fase4_tabellone2.png'))
    ptx = drain(pg); s = S(pg)
    check([x[0].splitlines()[0] for x in ptx] == ['Nuovo potere: Martello!'] and s['powers']['shovel'] == 3, f'col 2º tabellone si apre il Martello (prima «Pala») con 3 usi ({[x[0].splitlines()[0] for x in ptx]})')
    # l'obiettivo arrivato prima che le altre missioni siano piene (pennello dev, salvataggi di prima): resta nella sua missione, il tabellone finisce a zona piena
    setup(pg, board(A6=[25], A1=[27]), TB, extra="S.level = 2; S.done = false; S.tprog = {}; S.found.A6 = 1;")
    pg.evaluate("__v2.task.deliver()"); pg.wait_for_timeout(700); s = S(pg)
    check(s['level'] == 2 and s['grid'][25] == EMPTY and s['tprog'] == {'2-2': 1} and sorted(s['garden']) == ['1-0', '1-1', '1-2'] and not pg.evaluate("__v2.busy() || __v2.task.flowing()"),
          f"obiettivo arrivato a zona non piena: vola nella terza missione e si resta sul tabellone finché le altre due non sono piene ({s['tprog']})")
    t_ = list(TB)
    for i_ in range(5): t_[i_] = 2
    for i_ in range(5, 10): t_[i_] = 1
    setup(pg, board(A5=[25, 26], A1=[0, 1, 2, 3, 4], A2=[5, 6, 7, 8, 9]), t_, extra="S.level = 2; S.done = false; S.found.A6 = 1; S.powers = {shovel: 3, shears: 0, magnet: 0}; S.garden = {'1-0': 1, '1-1': 1, '1-2': 1}; S.tprog = {'2-0': 3, '2-1': 2};")
    pg.evaluate("window.__fx = {}"); mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); ptx = drain(pg, 20000); pg.wait_for_timeout(600); s = S(pg); fx = pg.evaluate("__fx")
    free_ = sorted(x % 12 + 1 for i, x in enumerate(s['grid']) if x >= 0 and s['tile'][i] == 0)
    check(s['level'] == 3 and free_ == [1] * 5 + [2] * 5 and fx.get('rottura', 0) >= 10 and fx.get('alla-cesta') == 10 and len(s['garden']) == 6,
          f'obiettivo con il cespuglio ancora chiuso: l\'obiettivo va nella missione, poi il cespuglio si toglie e tutti gli altri pezzi (anche quelli che c\'erano sotto) passano al tabellone dopo ({free_}, {fx})')
    pg.evaluate("__v2.task.auto(false)"); pg.evaluate("__v2.set(S => { S.garden = {}; S.tprog = {}; })")
    g_ = [code('A1')] * SIZE; g_[BIN] = EMPTY; g_[25] = g_[26] = code('A10')
    setup(pg, g_, TB, extra="S.level = 7; S.done = false; S.found.A11 = 1; S.queue = [];")
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); drain(pg); pg.wait_for_timeout(400); s = S(pg)
    free_ = sorted(x % 12 + 1 for i, x in enumerate(s['grid']) if x >= 0 and s['tile'][i] == 0); q_ = [x % 12 + 1 for x in s['queue']]
    badge = pg.evaluate("[document.getElementById('genQ').classList.contains('on'), document.querySelector('#genQ b').textContent, document.querySelector('#genQ img').alt]")
    check(s['level'] == 8 and free_ == [1] * 6 + [11] and q_ == [1] * 21 and badge == [True, '21', 'Seme'],
          f'cambio tabellone coi pezzi che non ci stanno: i più alti sul tabellone, gli altri in coda sul pulsante del fulmine (si vede il prossimo e quanti sono) ({free_}, {len(q_)} in coda, {badge})')
    setup(pg, None, TB, extra=f"S.level = 3; S.energy = 0; S.queue = [{code('A3')}, {code('A1')}];")
    pg.locator('#gen').click(); pg.wait_for_timeout(120); s1_ = S(pg); b1 = pg.locator('#genQ b').inner_text()
    pg.locator('#gen').click(); pg.wait_for_timeout(120); s2_ = S(pg); on2 = pg.evaluate("document.getElementById('genQ').classList.contains('on')")
    pg.locator('#gen').click(); pg.wait_for_timeout(120); s3_ = S(pg)
    pg.evaluate("__v2.set(S => { S.energy = 5; })"); pg.locator('#gen').click(); pg.wait_for_timeout(120); s4_ = S(pg)
    got_ = sorted(x % 12 + 1 for x in s2_['grid'] if x >= 0)
    check(s1_['energy'] == 0 and got_ == [1, 3] and b1 == '1' and not on2 and s2_['queue'] == [] and s3_['energy'] == 0 and sum(1 for x in s3_['grid'] if x >= 0) == 2 and s4_['energy'] == 4,
          f'toccando il pulsante escono prima gli oggetti in coda, gratis (anche a cariche finite); poi gli oggetti nuovi costano 1 ⚡ ({got_}, {s4_["energy"]})')
    setup(pg, board(A11=[25, 26]), TB, extra="S.level = 8; S.done = false; S.found.A12 = 1;")
    c0 = S(pg)['coins']; mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); ptx = drain(pg); s = S(pg)
    check(s['done'] and s['level'] == 8 and s['grid'][25] == code('A12') and s['coins'] == c0 + 12 and 'Albero delle stelle creato!' in pg.locator('#goal .lvh').inner_text() and pg.locator('#goal .tgt').count() == 0,
          'creato l\'Albero delle stelle (ultimo tabellone): si resta su questo tabellone, l\'albero resta lì per il giardino')

    # ---------- 4c) primi tabelloni giocati davvero, come il simulatore ----------
    pg.evaluate("__v2.set(S => { Object.assign(S, __v2.level.build(1, [])); S.level = 1; S.done = false; S.garden = {}; S.tprog = {}; S.score = 0; S.energy = 200; S.found = {A1: 1}; S.powers = {shovel: 0, shears: 0, magnet: 0}; })")
    pg.evaluate("__v2.task.auto(true)"); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(100)
    r_ = random.Random(1); pg.evaluate("q => { let k = 0; __v2.rw.rnd(() => k < q.length ? q[k++] : Math.random()); }", [r_.random() for _ in range(6000)])   # il pulsante coi numeri a caso del simulatore (premi del 4% compresi)
    taps = 0; steps = 0; log = []; seen = set(); changes = []; snap = None; last = None; chests_opened = 0; board2 = None; carry2 = None; tabs_seen = set(); t_end = time.time() + 240
    while steps < 2500 and time.time() < t_end:
        st = pg.evaluate("(() => { const S = __v2.S(); return { level: S.level, garden: Object.keys(S.garden), party: __v2.party(), busy: __v2.busy() || __v2.level.pending() || __v2.task.flowing(), tab: document.body.dataset.tab }; })()")
        for k in sorted(st['garden']):                    # missioni fatte: col «Vai!» del giocatore di prova o da sole a zona finita
            if k not in seen: seen.add(k); log.append((int(k[0]), int(k[2]), taps))
        lv = st['level']
        if lv != (changes[-1][0] if changes else 1):
            changes.append((lv, taps))
            if lv == 2:                                    # tabellone 2 = ricetta + i pezzi liberi dopo la fusione che ha fatto l'obiettivo, tolto l'obiettivo (è volato nella sua missione)
                g2, t2 = ref_plan(snap['grid'], snap['tile'], last[1], last[2])
                carry2 = [x % 12 + 1 for i, x in enumerate(g2) if 0 <= x < RW]     # anche i pezzi del cespuglio rimasto passano (i premi passano anche loro, ma il simulatore li ha già incassati)
                carry2.remove(5)
            if lv == 3: break
        if st['tab'] == 'garden': tabs_seen.add(lv)
        if st['party']: pg.locator('#party').click(); pg.wait_for_timeout(120); continue
        if st['busy']: pg.wait_for_timeout(60); continue
        if st['tab'] != 'game': pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(60); continue
        if lv == 2 and board2 is None: board2 = S(pg)
        a_ = pg.evaluate(PLAYER); steps += 1
        if a_[0] == 's': pg.evaluate("__v2.act.spawn()"); taps += 1; pg.wait_for_timeout(20)
        elif a_[0] == 'm':
            snap = S(pg); last = a_
            pg.evaluate(f"__v2.act.dropOn('board', {a_[1]}, {{kind: 'cell', i: {a_[2]}}})"); pg.wait_for_timeout(100)
        elif a_[0] == 'c': pg.evaluate(f"__v2.act.tap({a_[1]}); __v2.act.tap({a_[1]})"); chests_opened += 1; pg.wait_for_timeout(60)   # doppio tocco: si incassa
        else: pg.evaluate(f"__v2.task.do({a_[1]})"); pg.wait_for_timeout(200)          # «Vai!» appena la missione è piena
    pg.evaluate("__v2.rw.rnd(null)")
    cum = [sum(o['taps'] for o in wout[:k]) for k in (1, 2)]
    simlog = [tuple(x) for x in wlog if x[2] <= cum[1]]
    check([t for _, t in changes] == cum and log == simlog and len(log) == 6 and log[2][2] == cum[0] and log[5][2] == cum[1],
          f"primi 2 tabelloni giocati davvero: cambi di tabellone ai tocchi {[t for _, t in changes]} e missioni {log}, come il simulatore ({cum}, {simlog}); la terza missione si chiude con l'obiettivo")
    eg, et, *_ = LV.build(LV.hidden_of(LV.RICETTE[1]), carry2, 2)
    left = {g_: n_ for g_, n_ in LV.missioni(2)}                 # all'arrivo, i pezzi che servono alla zona 2 volano subito nelle missioni
    for i in LV.ORDER:
        if et[i] == 0 and eg[i] and left.get(eg[i], 0) > 0: left[eg[i]] -= 1; eg[i] = 0
    check(board2 is not None and grades(board2['grid']) == eg and [4 if t_ == 0 and et[i] == 4 and board2['grid'][i] >= RW else t_ for i, t_ in enumerate(board2['tile'])] == et and 5 not in carry2 + [0] * 0 and 1 in tabs_seen,
          f"tabellone 2 uguale al simulatore con i pezzi portati: l'obiettivo non passa (è nella sua missione); a zona finita si è aperto il giardino ({sorted(carry2, reverse=True)})")
    pg.evaluate("__v2.task.auto(false)")

    # ---------- 4d) poteri: Cesoia al 3º tabellone, Calamita al 5º ----------
    drain(pg); pg.wait_for_timeout(2500)                  # fine del cambio di tabellone e dei messaggi
    pg.evaluate("__v2.tab('game')")
    setup(pg, board(A5=[25, 26]), TB, extra="S.level = 2; S.done = false; S.powers = {shovel: 0, shears: 0, magnet: 0}; S.found.A6 = 1;")
    cls = pg.evaluate("[...document.querySelectorAll('[data-pw]')].map(b => b.className)")
    pg.locator('[data-pw="shears"]').click(); pg.wait_for_timeout(80); tlock = pg.locator('#toast').inner_text()
    check(pg.evaluate("[...document.querySelectorAll('[data-pw]')].map(b => b.dataset.pw)") == ['shovel', 'shears', 'magnet'] and 'lock' not in cls[0] and all('lock' in c for c in cls[1:]) and 'quando crei un Cespuglietto fiorito' in tlock,
          f'poteri in alto: il Martello aperto, Lama e Calamita col lucchetto ({tlock})')
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); ptx = drain(pg); s = S(pg)
    heads = [x[0].splitlines()[0] for x in ptx]
    check(heads == ['Nuovo potere: Lama!'] and s['level'] == 3 and s['powers'] == {'shovel': 1, 'shears': 3, 'magnet': 0},
          f'creato il Cespuglietto fiorito: tabellone nuovo e "Nuovo potere: Lama" (prima «Cesoia») con 3 usi ({heads})')
    setup(pg, board(A1=[12], A3=[7]), TB)
    pg.locator('[data-pw="shears"]').click(); pg.wait_for_timeout(80)
    aim = pg.evaluate("""(() => { const b = document.getElementById('boardWrap').getBoundingClientRect(), e = document.getElementById('energy').getBoundingClientRect(),
      g = document.getElementById('gen').getBoundingClientRect(), p = document.getElementById('pwBig').getBoundingClientRect(), top = document.getElementById('bar').getBoundingClientRect();
      const at = (x, y) => { const el = document.elementFromPoint(x, y); return el ? (el.id || el.className) : ''; };
      return [at(b.left + b.width / 2, b.top + b.height / 2).includes('cell'), at(e.left + e.width / 2, e.top + e.height / 2), at(top.left + 20, top.top + 10),
        Math.abs((p.left + p.width / 2) - (g.left + g.width / 2)) < 2 && Math.abs((p.top + p.height / 2) - (g.top + g.height / 2)) < 2, p.width >= 96, document.getElementById('pwBig').dataset.big]; })()""")
    pg.mouse.click(*pg.evaluate("(() => { const e = document.getElementById('energy').getBoundingClientRect(); return [e.left + 10, e.top + 10]; })()")); pg.wait_for_timeout(80)
    off = pg.evaluate("[__v2.power.mode(), document.getElementById('pwShade').classList.contains('on')]"); t_off = pg.locator('#toast').inner_text()
    check(aim == [True, 'pwShade', 'pwShade', True, True, 'shears'] and off == [None, False] and 'Annullato' in t_off,
          f'potere scelto: tutto scuro tranne il tabellone, la Lama grande sopra il pulsante del fulmine; toccando lo scuro si annulla ({aim}, {off})')
    pg.locator('[data-pw="shears"]').click(); pg.mouse.click(*cell_xy(pg, 12)); pg.wait_for_timeout(100)
    tb_ = pg.locator('#toast').inner_text()
    pg.mouse.click(*cell_xy(pg, 7)); pg.wait_for_timeout(350); s = S(pg)
    a2 = [i for i in range(SIZE) if s['grid'][i] == code('A2')]
    check('base' in tb_ and len(a2) == 2 and 7 in a2 and any(i in nbs(7) for i in a2 if i != 7) and code('A3') not in s['grid'] and s['powers']['shears'] == 2,
          f'Lama: un Seme non si divide; la Piantina diventa 2 Germogli, il secondo accanto ({a2})')
    # Pala: libera un pezzo nel cespuglio rado; il cespuglio fitto non si rompe
    t_ = list(TB)
    for i_ in range(10): t_[i_] = 2                                # righe 1-2 cespuglio fitto, riga 3 cespuglio rado
    for i_ in range(10, 15): t_[i_] = 1
    setup(pg, board(A2=[10, 15], A3=[5], A4=[0], A1=[11, 12, 13, 14]), t_, extra="S.powers.shovel = 2; S.unlocked = 0;")
    pg.locator('[data-pw="shovel"]').click(); pg.mouse.click(*cell_xy(pg, 5)); pg.wait_for_timeout(100)
    tc_ = pg.locator('#toast').inner_text(); s = S(pg)
    ok_cover = s['tile'][5] == 2 and s['powers']['shovel'] == 2
    pg.mouse.click(*cell_xy(pg, 10)); pg.wait_for_timeout(400); s = S(pg)
    check(ok_cover and 'tutto coperto' in tc_ and 'Martello' in tc_ and 'cespuglio' not in tc_ and s['tile'][10] == 0 and s['grid'][10] == code('A2') and s['tile'][5] == 1 and s['tile'][0] == 2 and s['tile'][6] == 2 and s['unlocked'] == 1 and s['powers']['shovel'] == 1,
          f'Martello: dove è tutto coperto non va ({tc_}); sull\'oggetto che si intravede libera il Germoglio, il fitto accanto diventa rado; 1 uso in meno')
    pg.locator('[data-pw="magnet"]').click(); pg.wait_for_timeout(80)
    check('quando crei un Alberello in fiore' in pg.locator('#toast').inner_text(), 'Calamita ancora chiusa: si apre quando crei un Alberello in fiore')
    setup(pg, board(A7=[25, 26]), TB, extra="S.level = 4; S.powers = {shovel: 1, shears: 2, magnet: 0}; S.found.A8 = 1;")
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); ptx = drain(pg); s = S(pg)
    heads = [x[0].splitlines()[0] for x in ptx]
    check(heads == ['Nuovo potere: Calamita!'] and s['level'] == 5 and s['powers'] == {'shovel': 2, 'shears': 3, 'magnet': 3},
          f'tabellone nuovo: +1 uso ai poteri già aperti (Cesoia 2 → 3) e con l\'Alberello in fiore si apre la Calamita con 3 usi ({heads}, {s["powers"]})')
    setup(pg, board(A3=[0, 4, 25, 28]), TB, extra="S.score = 0;")
    pg.locator('[data-pw="magnet"]').click(); pg.mouse.click(*cell_xy(pg, 0)); pg.wait_for_timeout(600); s = S(pg)
    a4 = [i for i in range(SIZE) if s['grid'][i] == code('A4')]
    check(code('A3') not in s['grid'] and len(a4) == 2 and 0 in a4 and any(i in nbs(0) for i in a4 if i != 0) and s['powers']['magnet'] == 2 and s['score'] == 80,
          f'Calamita: le 4 Piantine sparse volano a quella toccata e si fondono in 2 Fiori, uno accanto all\'altro ({a4}, punti {s["score"]})')
    setup(pg, board(A2=[0, 4, 26]), TB)
    pg.locator('[data-pw="magnet"]').click(); pg.mouse.click(*cell_xy(pg, 4)); pg.wait_for_timeout(600); s = S(pg)
    a3 = [i for i in range(SIZE) if s['grid'][i] == code('A3')]; a2 = [i for i in range(SIZE) if s['grid'][i] == code('A2')]
    check(a3 == [4] and len(a2) == 1 and a2[0] in nbs(4) and s['powers']['magnet'] == 1, f'Calamita con 3 uguali: 1 Piantina dove hai toccato e il Germoglio avanzato accanto ({a3}, {a2})')

    # ---------- 4e) shop: prezzi veri (gioco pubblicato), poi gratis per le prove ----------
    setup(pg, extra='S.energy = 50; S.coins = 100; S.gems = 0; S.shopDay = null;')
    pg.evaluate("__v2.shop.free(false)"); pg.evaluate("__v2.tab('shop')"); pg.wait_for_timeout(100)
    nofree = pg.locator('#shop .free').count(); sh0 = S(pg)
    pg.locator('[data-buy-item="e20"]').click(); pg.wait_for_timeout(150); sh1 = S(pg)
    pg.locator('[data-buy-item="e20"]').click(); pg.wait_for_timeout(150); sh2 = S(pg); t2s = pg.locator('#toast').inner_text()
    pg.locator('[data-buy-power="shears"]').click(); pg.wait_for_timeout(150); sh3 = S(pg); t3s = pg.locator('#toast').inner_text()
    pg.locator('[data-buy-item="e100"]').click(); pg.wait_for_timeout(150); sh4 = S(pg); t4s = pg.locator('#toast').inner_text()
    pg.evaluate("__v2.set(S => { S.coins = 1000; S.energy = 50; })")
    for _ in range(3): pg.locator('[data-buy-item="e20"]').click(); pg.wait_for_timeout(150)
    sh5 = S(pg); t5s = pg.locator('#toast').inner_text()
    pg.locator('[data-buy-power="shears"]').click(); pg.wait_for_timeout(150); sh6 = S(pg)
    check(pg.evaluate("new URLSearchParams(location.search).has('shopfree')") and nofree == 0 and (sh1['coins'], sh1['energy']) == (40, 70) and (sh2['coins'], sh2['energy']) == (40, 70) and 'Servono 60' in t2s
          and sh3['powers']['shears'] == sh0['powers']['shears'] and 'Servono 150' in t3s and sh4['energy'] == 70 and 'Servono 40' in t4s
          and (sh5['coins'], sh5['energy']) == (880, 90) and 'Per oggi basta' in t5s and sh6['coins'] == 730 and sh6['powers']['shears'] == sh0['powers']['shears'] + 1,
          f"shop a pagamento (gioco pubblicato): +20 cariche costa 60 monete, al massimo 3 al giorno; senza monete o gemme non si compra ({t2s!r}, {t3s!r}, {t4s!r}); il potere costa 150 monete ({sh5['coins']} → {sh6['coins']})")
    pg.evaluate("__v2.shop.free(true)")
    setup(pg, extra='S.energy = 130;')
    pg.evaluate("__v2.tab('shop')"); pg.wait_for_timeout(100)
    s = S(pg); c0, r0 = s['coins'], s['powers']['shears']
    free_txt = pg.locator('#shop .free').inner_text()
    pg.locator('[data-buy-item="e20"]').click(); pg.locator('[data-buy-power="shears"]').click()
    pg.wait_for_timeout(200); s = S(pg)
    secs = pg.evaluate("[...document.querySelectorAll('#shop h2')].map(h => h.textContent)"); shop_t = pg.locator('#shop').inner_text()
    pw_prices = pg.evaluate("[...document.querySelectorAll('[data-buy-power]')].map(b => b.textContent.replace(/\\D/g, ''))")
    check('gratis' in free_txt and s['energy'] == 150 and s['coins'] == c0 and s['powers']['shears'] == r0 + 1 and secs == ['Cariche', 'Poteri', 'Kit', 'Monete', 'Gemme']
          and pg.locator('[data-buy-item="seeds"]').count() == 0 and pw_prices == ['150', '150', '150'] and pg.locator('#shop img[src*="pala"]').count() == 0 and all(n_ in shop_t for n_ in ('Martello', 'Lama', 'Calamita', '1 Martello, 1 Lama, 1 Calamita')) and 'Pala' not in shop_t and 'Cesoi' not in shop_t
          and '30 minuti di cariche gratis' in shop_t and '10.000 monete' in shop_t and 'Kit grande' in shop_t,
          f'shop gratis: +20 cariche, +1 Lama, monete non toccate; sezioni Cariche, Poteri (Martello, Lama, Calamita, tutti a 150 monete), Kit, Monete, Gemme; niente più oggetti da comprare ({secs}, {pw_prices})')
    check(pg.locator('#shop .btn[disabled]').count() == 3 and '0,99' in pg.locator('#shop').inner_text(), 'gemme con soldi veri: si vedono ma arrivano con gli store')
    pg.wait_for_function("[...document.querySelectorAll('#shop .sh img')].every(i => i.complete)", timeout=5000)
    imgs = pg.evaluate("[...document.querySelectorAll('#shop .sh img')].map(i => [i.src.split('/').pop().split('?')[0], i.naturalWidth > 0])")
    check(all(ok for _, ok in imgs) and {'cariche20.webp', 'cariche50.webp', 'cariche_gratis.webp', 'kit1.webp', 'kit3.webp', 'monete3.webp', 'gemme2.webp', 'calamita.webp'} <= {n for n, _ in imgs},
          f'nello shop le icone disegnate (cariche, kit, monete, gemme, poteri), tutte caricate ({len(imgs)})')
    pg.wait_for_timeout(1600); pg.locator('[data-buy-item="e100"]').click(); pg.wait_for_timeout(120)
    fl = pg.locator('[data-fx="guadagno-energy"]').count(); shown_ = pg.locator('#bar [data-cnt="energy"] b').inner_text(); pg.wait_for_timeout(1600)
    check(pg.locator('#bar [data-cnt]').count() == 3 and pg.locator('#bar').is_visible() and fl >= 3 and shown_ == '150' and pg.locator('#bar [data-cnt="energy"] b').inner_text() == '200',
          f'nello shop monete, cariche e gemme nella barra in alto; comprando +50, le cariche volano al contatore: 150 → 200 ({fl}, {shown_})')
    dis = pg.evaluate("[...document.querySelectorAll('[data-buy-item=\"e20\"], [data-buy-item=\"e100\"]')].map(b => [b.disabled, b.textContent])")
    check(all(d and 'piene' in t for d, t in dis), f'da 200 in su le cariche non si comprano ("Cariche piene") ({dis})')
    pg.evaluate("__v2.time.shift(30 * 60000)"); pg.wait_for_timeout(1100)
    check(S(pg)['energy'] == 200, 'a 200 la ricarica è ferma (dopo 30 minuti sempre 200)')
    pg.evaluate("__v2.set(S => { S.energy = 199; })"); pg.evaluate("__v2.tab('shop')"); pg.wait_for_timeout(80)
    pg.locator('[data-buy-item="e100"]').click(); pg.wait_for_timeout(100)
    check(S(pg)['energy'] == 249, 'con 199 cariche compri +50 e arrivi a 249 (arrivano intere)')
    s = S(pg); pw0 = dict(s['powers']); c0 = s['coins']
    pg.locator('[data-buy-item="k1"]').click(); pg.wait_for_timeout(100); pg.locator('[data-buy-item="c1000"]').click(); pg.wait_for_timeout(1700); s = S(pg)
    check(s['energy'] == 349 and all(s['powers'][k] == pw0.get(k, 0) + 1 for k in ('shovel', 'shears', 'magnet')) and s['coins'] == c0 + 1000,
          f'kit piccolo: 100 cariche (intere anche oltre 200) e 1 di ogni potere; pacco da 1.000 monete ({s["energy"]}, {s["powers"]}, {s["coins"] - c0})')
    pg.locator('[data-buy-item="free30"]').click(); pg.wait_for_timeout(100); pg.evaluate("__v2.tab('game')")
    setup(pg, None, TB, extra='S.energy = 0;'); pg.wait_for_timeout(1100); en_ = pg.locator('#energy').inner_text()
    pg.locator('#gen').click(); pg.locator('#gen').click(); pg.wait_for_timeout(150); s = S(pg)
    pg.evaluate("__v2.time.shift(31 * 60000)"); pg.wait_for_timeout(1100); e_after = S(pg)['energy']; pg.locator('#gen').click(); pg.wait_for_timeout(150); s2_ = S(pg)
    check(s['energy'] == 0 and sum(1 for x in s['grid'] if x >= 0) == 2 and ('gratis 30:00' in en_ or 'gratis 29:' in en_) and e_after >= 1 and s2_['energy'] == e_after - 1 and 'gratis' not in pg.locator('#energy').inner_text(),
          f'30 minuti di cariche gratis: il pulsante non consuma cariche (anche a 0) e sotto le cariche si vede quanto manca; dopo 30 minuti si torna normali ({en_!r}, {s["energy"]}, {sum(1 for x in s["grid"] if x >= 0)}, {sum(1 for x in s2_["grid"] if x >= 0)})')
    pg.evaluate("__v2.set(S => { S.freeUntil = 0; })")
    pg.evaluate("__v2.tab('game')")
    setup(pg, board(A2=[25, 26]), TB, extra='S.energy = 249; delete S.found.A3;')
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); pg.wait_for_function("!__v2.busy()"); pg.wait_for_timeout(300); e_party = S(pg)['energy']
    pg.locator('#party').click(); pg.wait_for_timeout(1500)
    check(e_party == 252 and S(pg)['energy'] == 252 and pg.locator('#eVal').inner_text() == '252', 'anche i premi arrivano interi sopra il massimo (Piantina scoperta: 249 + 3; il numero sale quando chiudi la festa)')
    pg.evaluate("__v2.tab('shop')"); pg.screenshot(path=os.path.join(SHOTS, 'fase3_shop.png'), full_page=True); pg.evaluate("__v2.tab('game')")

    # ---------- 4e2) minigioco "Taglia la frutta": cariche, 1 giro gratis all'ora ----------
    pg.evaluate("__v2.tab('game')")
    setup(pg, None, TB, extra="S.energy = 100; S.mg = {next: 0, runs: 0, best: 0};")
    pg.evaluate("__v2.tab('garden')"); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(1100)
    btn0 = pg.evaluate("[document.getElementById('mgBtn').classList.contains('ready'), document.getElementById('mgSt').textContent, !!document.querySelector('.genCol #gen + #mgBtn')]")
    pg.locator('#mgBtn').click(force=True); pg.wait_for_timeout(200); intro = pg.locator('#mgCard').inner_text()
    pg.locator('[data-mg="play"]').click(); pg.wait_for_timeout(1600); st1 = pg.evaluate("__v2.mg.state()"); ready1 = pg.evaluate("__v2.mg.ready()")
    ttl = pg.evaluate("""(() => { const t = document.getElementById('mgTitle'), r = t.getBoundingClientRect(), top = document.querySelector('.mgTop').getBoundingClientRect(), cv = document.getElementById('mgCv');
      return { txt: t.textContent, size: parseFloat(getComputedStyle(t).fontSize), under: r.top >= top.bottom - 2, inside: r.left >= 0 && r.right <= innerWidth && r.bottom < innerHeight * .25,
               behind: !!(t.compareDocumentPosition(cv) & Node.DOCUMENT_POSITION_FOLLOWING), pass: getComputedStyle(t).pointerEvents === 'none', card: document.getElementById('mgCard').classList.contains('on') }; })()""")
    pg.screenshot(path=os.path.join(SHOTS, 'fase4_minigioco_titolo.png'))
    check(ttl['txt'] == 'Taglia la frutta' and ttl['size'] >= 24 and ttl['under'] and ttl['inside'] and ttl['behind'] and ttl['pass'] and not ttl['card'],
          f"minigioco: il titolo «Taglia la frutta» resta in alto in grande per tutto il giro, sotto il tempo e dietro ai frutti, senza prendere tocchi ({ttl})")
    check(btn0 == [True, 'gratis!', True] and 'Taglia la frutta' in intro and 'Gioca (gratis)' in intro and st1 and st1['obj'] >= 1 and not ready1,
          f'bottone con la pesca accanto alla cesta, "gratis!"; il giro parte e i frutti saltano; il prossimo giro gratis è tra un\'ora ({btn0}, {st1})')
    pg.evaluate("__v2.mg.freeze(true); __v2.mg.clear()"); W_, H_ = pg.evaluate("[innerWidth, innerHeight]")
    def swipe(y, x0=.1, x1=.9):
        pg.mouse.move(W_ * x0, y); pg.mouse.down()
        for k in range(1, 13): pg.mouse.move(W_ * (x0 + (x1 - x0) * k / 12), y)
        pg.mouse.up(); pg.wait_for_timeout(60)
    pg.evaluate(f"__v2.mg.put({W_ * .5}, {H_ * .35})"); n0 = pg.evaluate("__v2.mg.state()")
    swipe(H_ * .35); s1 = pg.evaluate("__v2.mg.state()")
    for xx in (.3, .5, .7): pg.evaluate(f"__v2.mg.put({W_ * xx}, {H_ * .5})")
    pg.mouse.move(W_ * .1, H_ * .5); pg.mouse.down(); pg.mouse.move(W_ * .9, H_ * .5); pg.mouse.up(); pg.wait_for_timeout(200); s2 = pg.evaluate("__v2.mg.state()")   # colpo veloce: 3 tagli a pochi ms
    for xx in (.3, .7): pg.evaluate(f"__v2.mg.put({W_ * xx}, {H_ * .58})")
    pg.mouse.move(W_ * .1, H_ * .58); pg.mouse.down()
    for k in range(1, 9): pg.mouse.move(W_ * (.1 + .8 * k / 8), H_ * .58); pg.wait_for_timeout(110)
    pg.mouse.up(); pg.wait_for_timeout(200); s2b = pg.evaluate("__v2.mg.state()")                          # strisciata lenta: tagli a più di 0,3 s
    pg.evaluate(f"__v2.mg.put({W_ * .5}, {H_ * .65})"); pg.mouse.click(W_ * .5, H_ * .65); pg.wait_for_timeout(60); st_tap = pg.evaluate("__v2.mg.state()")
    swipe(H_ * .65); s3 = pg.evaluate("__v2.mg.state()")
    for xx in (.3, .7): pg.evaluate(f"__v2.mg.put({W_ * xx}, {H_ * .42})")
    pg.mouse.move(W_ * .1, H_ * .42); pg.mouse.down()
    for k in range(1, 5): pg.mouse.move(W_ * (.1 + .3 * k / 4), H_ * .42)
    pg.wait_for_timeout(450)
    for k in range(1, 9): pg.mouse.move(W_ * (.4 + .5 * k / 8), H_ * .42)
    pg.mouse.up(); pg.wait_for_timeout(60); s3b = pg.evaluate("__v2.mg.state()")
    check(s1['n'] == n0['n'] + 1 and s1['cut'] == n0['cut'] + 1 and s2['n'] == s1['n'] + 5 and s2['cut'] == s1['cut'] + 3 and s2b['n'] == s2['n'] + 2 and s2b['cut'] == s2['cut'] + 2
          and st_tap['n'] == s2b['n'] and st_tap['cut'] == s2b['cut'] and s3['n'] == s2b['n'] + 1 and s3b['n'] == s3['n'] + 2 and s3b['cut'] == s3['cut'] + 2
          and 'Striscia il dito' in intro and '3 frutti 5' in intro and '−5' in intro and '−2' in intro and 'cesoie' in intro,
          f'+1 ⚡ a frutto; 3 frutti tagliati insieme (a pochi ms) = 2 × 3 − 1 = +5; strisciata lenta (tagli a più di 0,3 s) o dito tenuto giù: niente combo; il solo tocco non taglia ({n0} → {s1} → {s2} → {s2b} → {st_tap} → {s3} → {s3b})')
    s3 = s3b
    pg.evaluate(f"__v2.mg.put({W_ * .5}, {H_ * .8}, 'wasp')"); swipe(H_ * .8); s4 = pg.evaluate("__v2.mg.state()")
    pg.evaluate(f"__v2.mg.put({W_ * .5}, {H_ * .2}, 'shears')"); swipe(H_ * .2); s5 = pg.evaluate("__v2.mg.state()")
    anim = pg.evaluate("document.getElementById('mgFlash').getAnimations().length + document.getElementById('mg').getAnimations().length")
    check(s4['n'] == max(0, s3['n'] - 5) and s5['n'] == max(0, s4['n'] - 2) and s5['hits'] == 2 and s5['cut'] == s3['cut'] and anim >= 1,
          f'la vespa toglie 5 ⚡, le cesoie 2; lo sbaglio si vede (lampo rosso e schermo che trema) ({s3} → {s4} → {s5})')
    d0, d1 = pg.evaluate("[__v2.mg.diff(0), __v2.mg.diff(29.5)]")
    check(d0['wasp'] == 0 and d0['shears'] == 0 and d0['k'] == 1 and d1['gap'] < d0['gap'] / 3 and d1['k'] >= 4 and d1['wasp'] > .6 and d1['shears'] > .5 and d1['g'] > 2 and d1['size'] < .75,
          f'sempre più difficile: all\'inizio un frutto alla volta, lento, niente vespe né cesoie; alla fine 4 frutti ogni quarto di secondo, più veloci e piccoli, vespe e cesoie quasi sempre ({d0} → {d1})')
    s3 = s5
    pg.evaluate("__v2.mg.clear(); __v2.mg.freeze(false); __v2.mg.spawnWasp()"); w1 = pg.evaluate("__v2.mg.wasp()"); pg.wait_for_timeout(700); w2 = pg.evaluate("__v2.mg.wasp()")
    pg.wait_for_timeout(500); w3 = pg.evaluate("__v2.mg.wasp()"); pg.evaluate("__v2.mg.freeze(true); __v2.mg.clear()")
    check(w1 and w2 and w3 and w1['x'] < 0 and w2['x'] > w1['x'] + W_ * .1 and w3['x'] > w2['x'] and w2['vx'] > 0 and all(abs(w['y'] - w1['y0']) < H_ * .07 for w in (w2, w3)) and abs(w2['y'] - w3['y']) > .5,
          f"la vespa non viene lanciata: entra da un lato e passa di traverso ondeggiando ({[round(w['x']) for w in (w1, w2, w3)]}, {[round(w['y']) for w in (w1, w2, w3)]})")
    pg.evaluate("__v2.mg.end()"); pg.wait_for_timeout(300); res = pg.locator('#mgCard').inner_text(); prize = pg.evaluate("__v2.mg.prize()")
    e0 = S(pg)['energy']; pg.locator('[data-mg="take"]').click(); pg.wait_for_timeout(1600); s = S(pg)
    check(f"Hai tagliato {s3['cut']} frutti" in res and f"+{s3['n']}" in res and prize == s3['n'] and s['energy'] == e0 + prize and not pg.evaluate("document.getElementById('mg').classList.contains('on')")
          and s['mg']['runs'] == 1 and s['mg']['best'] == prize, f'fine del giro: quanti frutti e quante cariche; "Prendi le cariche" le porta alla cesta ({e0} → {s["energy"]})')
    st_ = pg.locator('#mgSt').inner_text()
    pg.locator('#mgBtn').click(force=True); pg.wait_for_timeout(200); intro2 = pg.locator('#mgCard').inner_text()
    pg.locator('[data-mg="pay"]').click(); pg.wait_for_timeout(300); paid = pg.evaluate("__v2.mg.state()"); pg.evaluate("__v2.mg.end()"); pg.wait_for_timeout(300); pg.locator('[data-mg="take"]').click(); pg.wait_for_timeout(200)
    pg.evaluate("__v2.time.shift(61 * 60000)"); pg.wait_for_timeout(1100); still = pg.evaluate("__v2.mg.ready()")
    pg.evaluate("__v2.time.shift(60 * 60000)"); pg.wait_for_timeout(1100)
    check((st_ == '2:00:00' or st_.startswith('1:59:')) and 'Prossimo giro gratis tra' in intro2 and 'gratis per le prove' in intro2 and paid and S(pg)['mg']['runs'] == 2
          and not still and pg.evaluate("__v2.mg.ready()") and pg.locator('#mgSt').inner_text() == 'gratis!' and 'Taglia la frutta' in pg.evaluate("document.getElementById('info').textContent"),
          f'dopo il giro gratis il bottone conta 2 ore ({st_}); intanto si gioca con le gemme (gratis per le prove); dopo un\'ora non ancora, dopo 2 ore di nuovo "gratis!"')

    # ---------- 4e4) suoni scelti dall'utente ----------
    pg.evaluate("__v2.tab('game')"); setup(pg, board(A1=[25, 26]), TB, extra='S.energy = 100; S.mute = false;'); pg.evaluate("__v2.snd.clear()")
    pg.locator('#gen').click(); pg.wait_for_timeout(120); mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); wait_idle(pg)
    log_ = pg.evaluate("__v2.snd.log()"); ch_ = pg.evaluate("__v2.snd.choice")
    # suoni proposti l'1/12 (scrigno, tasto, acquisto, nuvolone) e musica del minigioco: 3 versioni ciascuno, la musica parte e si ferma
    prop = pg.evaluate("""(async () => { SUONI.unlock(); const ev = ['forziere', 'tasto', 'acquisto', 'nuvola'], inList = ev.every(e => SUONI.list.some(l => l[0] === e));
      let thrown = 0; const P = SUONI.play; ev.forEach(e => SUONI.variants.forEach(v => { try { P.call(SUONI, e, v); } catch (x) { thrown++; } }));
      SUONI.music.start('B', { dur: 30, x0: .9 }); await new Promise(r => setTimeout(r, 500)); const i = SUONI.music.info(), on = SUONI.music.playing(); SUONI.music.stop();
      return { inList, thrown, vars: SUONI.music.variants, on, steps: i && i.steps, level: i && i.level, bpm: i && i.bpm, off: !SUONI.music.playing() }; })()""")
    check(prop['inList'] and prop['thrown'] == 0 and prop['vars'] == ['A', 'B', 'C'] and prop['on'] and prop['steps'] >= 1 and prop['level'] == 4 and prop['bpm'] > 190 and prop['off'],
          f'suoni proposti: scrigno, tasto, acquisto, nuvolone in 3 versioni; musica del minigioco A/B/C che parte, a fine giro è al massimo (grado 4, oltre 190 battiti) e si ferma ({prop})')
    check('spawn' in log_ and 'merge' in log_ and pg.evaluate("typeof SUONI.play") == 'function' and ch_ == {'spawn': 'A', 'merge': 'A', 'nuovo': 'C', 'cespuglio': 'C', 'missione': 'C', 'tabellone': 'A', 'monete': 'B', 'potere': 'C', 'errore': 'B', 'compost': 'C', 'taglio': 'C', 'combo': 'C', 'vespa': 'B', 'cesoie': 'B', 'fine': 'C', 'stelle': 'C', 'forziere': 'A', 'tasto': 'C', 'acquisto': 'A', 'nuvola': 'A', 'muro': 'A', 'mattone': 'B', 'vaso': 'C', 'rovente': 'A', 'rete': 'C', 'pesce': 'C', 'granchio': 'B', 'scarpone': 'A'} and pg.evaluate("__v2.snd.music") == 'B' and 'tasto' not in log_
          and pg.evaluate("['cespuglio', 'taglio', 'cesoie', 'vespa'].map(e => __v2.snd.of(e)).join()") == 'cespuglio,taglio,cesoie,vespa',
          f'suoni: le scelte dell\'utente (anche scrigno A, tasto C, acquisto A, nuvolone A, musica B); il pulsante col fulmine e la fusione suonano, senza «toc» ({log_})')
    # suoni scelti l'1/12 nel gioco: «toc» a ogni pulsante (non se il pulsante ha già il suo suono), acquisto, scrigno, musica del minigioco
    def heard(act, ms=160):
        pg.evaluate("__v2.snd.clear()"); act(); pg.wait_for_timeout(ms); return pg.evaluate("__v2.snd.log()")
    h_tab = heard(lambda: pg.locator('.tabs [data-tab="shop"]').click())
    bc = pg.evaluate("(() => { const r = document.querySelector('[data-buy-power=\"shears\"]').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    h_buy = heard(lambda: pg.locator('[data-buy-power="shears"]').click()); sp = pg.evaluate("[...document.querySelectorAll('.spark')].map(s => [parseFloat(s.style.left), parseFloat(s.style.top)])")
    pg.evaluate("__v2.set(S => { S.powers.shears--; })")
    check(len(sp) >= 10 and all(abs(x - bc[0]) < 3 and abs(y - bc[1]) < 3 for x, y in sp), f'comprando un potere lo sbuffo di scintille parte dal suo bottone, come con le cariche gratis ({len(sp)} scintille da {sp[:1]}, bottone {[round(v) for v in bc]})')
    pg.evaluate("__v2.tab('game')")
    setup(pg, board(A1=[25]), TB, extra=f'S.grid[7] = {RW + 12}; S.energy = 100;')
    h_chest = heard(lambda: pg.mouse.dblclick(*cell_xy(pg, 7)), 250); pg.wait_for_timeout(900); h_after = pg.evaluate("__v2.snd.log()")
    check(h_tab == ['tasto'] and 'acquisto' in h_buy and 'tasto' not in h_buy and h_chest == ['monete'] and h_after.count('monete') == 1,
          f'suoni scelti: «toc» sulle schede, «ca-cin» comprando (senza toc), le monete quando incassi un premio col doppio tocco (una volta sola, non di nuovo quando arrivano) ({h_tab}, {h_buy}, {h_chest}, {h_after})')
    def mg_round():
        pg.evaluate("__v2.mg.open(); __v2.mg.start(true)"); pg.wait_for_timeout(300); a = pg.evaluate("SUONI.music.info()")
        pg.evaluate("__v2.mg.end()"); pg.locator('[data-mg="take"]').wait_for(state='visible', timeout=6000); b = pg.evaluate("SUONI.music.playing()")
        pg.locator('[data-mg="take"]').click(); pg.wait_for_timeout(200); return a, b
    pg.evaluate("__v2.set(S => { S.mute = true; })"); m_mute = mg_round(); pg.evaluate("__v2.set(S => { S.mute = false; })"); m_on = mg_round()
    # a tempo scaduto gli ultimi oggetti volano ancora (fino a 1,6 s): la musica resta, al massimo, e si ferma con la scheda di fine giro
    pg.evaluate("__v2.mg.dur(1)"); pg.evaluate("__v2.mg.open(); __v2.mg.start(true)"); pg.wait_for_timeout(100); pg.evaluate("__v2.mg.freeze(true); __v2.mg.put(120, 300)")
    pg.wait_for_timeout(1500); tail = pg.evaluate("[SUONI.music.playing(), (SUONI.music.info() || {}).x, document.getElementById('mgTime').textContent, !!document.querySelector('#mgCard [data-mg=\"take\"]')]")
    pg.locator('[data-mg="take"]').wait_for(state='visible', timeout=6000); m_after = pg.evaluate("SUONI.music.playing()"); pg.locator('[data-mg="take"]').click(); pg.wait_for_timeout(200); pg.evaluate("__v2.mg.dur(30)")
    check(tail == [True, 1, '0:00', False] and m_after is False, f'musica del minigioco: a tempo scaduto, finché gli ultimi oggetti volano, suona ancora (al massimo); si ferma quando compare la scheda di fine giro ({tail}, poi {m_after})')
    check(m_mute == (None, False) and m_on[0] and m_on[0]['v'] == 'B' and m_on[0]['level'] == 0 and m_on[1] is False,
          f'musica del minigioco: parte col giro (versione B, calma all\'inizio), si ferma a fine giro; con «Suoni: no» non parte ({m_mute}, {m_on})')
    pg.locator('#gear').click(); pg.wait_for_timeout(100); pg.locator('.setTabs [data-set="snd"]').click(); pg.wait_for_timeout(80)
    pg.locator('#sndBtn').click(); pg.wait_for_timeout(80); b_ = pg.locator('#sndBtn').inner_text(); m_ = S(pg).get('mute')
    pg.locator('#sndBtn').click(); pg.wait_for_timeout(80)
    check(b_ == 'Suoni: no' and m_ is True and pg.locator('#sndBtn').inner_text() == 'Suoni: sì' and S(pg).get('mute') is False, "nell'ingranaggio, sezione Suoni: i suoni si spengono e si riaccendono")
    pg.locator('#setX').click(); pg.evaluate("__v2.tab('game')")

    # ---------- 4e3) compiti del giorno (scheda Missioni) ----------
    pg.evaluate("__v2.set(S => { S.daily = null; })"); pg.evaluate("__v2.tab('quest')"); pg.wait_for_timeout(200)
    d0 = pg.evaluate("__v2.daily.state()"); rows = pg.locator('#quest .sh.q').count(); tabs_ = pg.evaluate("[...document.querySelectorAll('.tabs button')].map(b => b.textContent.trim())")
    check(len(d0['tasks']) == 3 and len({t['id'] for t in d0['tasks']}) == 3 and rows == 4 and tabs_ == ['Missioni', 'Collezione', 'Home', 'Classifica', 'Shop'] and pg.locator('#quest [data-q][disabled]').count() == 3
          and pg.locator('#quest img[src*="forziere"]').count() == 1 and 'Nuovi compiti tra' in pg.locator('#quest').inner_text()
          and pg.locator('#quest .qpr img').count() == 3 and all(x.strip().isdigit() for x in pg.locator('#quest .qpr').all_inner_texts())
          and pg.locator('#quest .qbx').inner_text().split() == ['10', '30'] and pg.locator('#quest .qbx img').count() == 2 and 'gemm' not in pg.locator('#quest').inner_text().lower()
          and 'giardino' not in pg.locator('#quest').inner_text() and 'cespuglio' not in pg.locator('#quest').inner_text(),
          f'scheda Missioni: 3 compiti diversi del giorno (scritte uguali per tutti i mondi), il premio nella riga (numero e icona), il forziere del giorno con 10 monete e 30 cariche, niente gemme ({[t["id"] for t in d0["tasks"]]})')
    pg.evaluate("__v2.daily.force(['merge', 'spawn', 'bush'])"); pg.evaluate("__v2.tab('game')")
    t_ = list(TB); t_[0] = 1
    setup(pg, board(A1=[25, 26], A2=[0, 27]), t_, extra='S.energy = 100;')
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); wait_idle(pg); mouse_drag(pg, cell_xy(pg, 27), cell_xy(pg, 0)); wait_idle(pg)
    pg.locator('#gen').click(); pg.wait_for_timeout(150); d1 = {t['id']: t['have'] for t in pg.evaluate("__v2.daily.state()")['tasks']}
    check(d1 == {'merge': 2, 'spawn': 1, 'bush': 1}, f'i compiti contano davvero: 2 fusioni, 1 tocco sul pulsante, 1 casella del cespuglio liberata ({d1})')
    pg.evaluate("__v2.daily.bump('merge', 100); __v2.daily.bump('spawn', 100); __v2.daily.bump('bush', 100)")
    dot = pg.evaluate("document.querySelector('.tabs [data-tab=\"quest\"]').classList.contains('badge')")
    pg.evaluate("__v2.tab('quest')"); pg.wait_for_timeout(150); s0 = S(pg)
    fly_q = []
    for k in range(3): pg.locator(f'#quest [data-q="{k}"]').click(); pg.wait_for_timeout(120); fly_q.append(pg.locator('[data-fx^="guadagno-"]').count())
    pg.wait_for_timeout(300); s1 = S(pg); bonus_btn = pg.locator('#quest [data-qb]').is_enabled()
    pg.evaluate("__v2.snd.clear()")
    pg.locator('#quest [data-qb]').click(); pg.wait_for_timeout(400); s2 = S(pg)
    lq = pg.evaluate("__v2.snd.log()")
    check('forziere' in lq and 'tasto' not in lq, f'il forziere del giorno suona come lo scrigno, senza «toc» ({lq})')
    dot2 = pg.evaluate("document.querySelector('.tabs [data-tab=\"quest\"]').classList.contains('badge')")
    tb_ = pg.evaluate("(() => { const q = document.querySelector('.tabs [data-tab=\"quest\"]').getBoundingClientRect(), g = document.querySelector('.tabs [data-tab=\"garden\"]').getBoundingClientRect(); return [Math.round(q.height), Math.round(g.height)]; })()")
    check(tb_[0] == tb_[1] and tb_[0] > 40, f'il tasto Missioni col pallino rosso è alto come gli altri (evidenziato tutto, non solo una striscia) ({tb_})')
    check(dot and s1['coins'] == s0['coins'] + 6 + 5 and s1['energy'] == s0['energy'] + 15 and bonus_btn and s2['coins'] == s1['coins'] + 10 and s2['energy'] == s1['energy'] + 30
          and (s2.get('gems') or 0) == (s1.get('gems') or 0) and pg.locator('#quest img[src*="forziere_aperto"]').count() == 1 and not dot2
          and all(n_ >= 3 for n_ in fly_q) and pg.locator('#bar').is_visible(),
          f'compiti fatti: pallino rosso sulla scheda, "Prendi" dà i premi (monete e fulmini volano alla barra in alto) (6 e 5 monete, 15 cariche), poi il forziere del giorno: 10 monete e 30 cariche, niente gemme')
    pg.evaluate("__v2.time.shift(24 * 3600e3)"); pg.wait_for_timeout(1200); d2 = pg.evaluate("__v2.daily.state()")
    check(d2['day'] != d0['day'] and not d2['bonus'] and all(t['have'] == 0 and not t['got'] for t in d2['tasks']) and pg.locator('#quest [data-q][disabled]').count() == 3,
          f'il giorno dopo compiti nuovi ({d0["day"]} → {d2["day"]})')
    pg.evaluate("__v2.tab('game')")

    # ---------- 4e5) premi a catena al posto dei forzieri (2/12 sera, l'utente: "farei le catene anche per il forziere, eliminando il forziere,
    # sotto i cespugli (e similari). catena1: 1x fulmine, 2x fulmine, 5x fulmine, 12x fulmine. catena2: 1x moneta, 3x moneta, 8x moneta, 20x moneta";
    # poi: "sotto farei trovare solo 1x", "ceste va bene 4%", icone di adesso col numero, "i poteri non mettiamoli") ----------
    E1, E2, E4, M1 = RW, RW + 1, RW + 3, RW + 12
    vals_ = pg.evaluate(f"[[{RW}, {RW + 1}, {RW + 2}, {RW + 3}].map(__v2.rw.val), [{RW + 12}, {RW + 13}, {RW + 14}, {RW + 15}].map(__v2.rw.val), __v2.K.RW, __v2.rw.p, __v2.rw.e]")
    check(vals_ == [[1, 2, 5, 12], [1, 3, 8, 20], RW, .04, .7], f'premi a catena: cariche 1, 2, 5, 12 e monete 1, 3, 8, 20 (i numeri dell\'utente); dal pulsante il 4% (70% cariche) ({vals_})')
    def rw_board(L, extra=''):
        pg.evaluate(f"__v2.set(S => {{ Object.assign(S, __v2.level.build({L}, [])); S.level = {L}; S.done = false; S.energy = 300; S.powers.shovel = 2; S.found.A{L + 4} = 1; {extra} }})"); pg.wait_for_timeout(120)
        s_ = S(pg); return sorted(i for i in range(SIZE) if s_['grid'][i] >= RW)
    t_ = list(TB)
    for i in range(10): t_[i] = 2
    for i in range(10, 15): t_[i] = 1
    setup(pg, board(A1=[12, 20], A3=[10, 11, 13, 14]), t_, extra=f'S.grid[7] = {E1}; S.level = 3; S.done = false; S.energy = 300; S.powers.shovel = 2; S.found.A2 = 1; S.found.A3 = 1;')
    s0 = S(pg); hid0 = pg.locator('[data-cell="7"] img.pc').count()
    mouse_drag(pg, cell_xy(pg, 20), cell_xy(pg, 12)); wait_idle(pg); tt = pg.locator('#toast').inner_text(); s1 = S(pg)
    cell7 = pg.evaluate("(() => { const c = document.querySelector('[data-cell=\"7\"]'), im = c.querySelector('img.pc'); return [im ? im.className : '', im ? im.getAttribute('src').split('/').pop().split('?')[0] : '', (c.querySelector('b.rwn') || {}).textContent || '']; })()")
    check(hid0 == 0 and s1['tile'][12] == 0 and s1['tile'][7] == 0 and s1['grid'][7] == E1 and [s1['tile'][k] for k in (2, 6, 8)] == [1, 1, 1] and 'rw' in cell7[0] and cell7[1:] == ['premio_e1.webp', '']
          and s1['unlocked'] == s0['unlocked'] + 2 and '1 carica' in tt and 'incass' in tt,
          f'premio raggiunto: esce da solo dal cespuglio (niente parte trasparente sopra), il cespuglio accanto diventa rado; si vede il disegno della carica, senza numero ({cell7}, {tt})')
    pg.mouse.click(*cell_xy(pg, 7)); pg.wait_for_timeout(700); s1b = S(pg)
    pg.mouse.dblclick(*cell_xy(pg, 7)); pg.wait_for_timeout(900); s2 = S(pg)
    check(s1b['grid'][7] == E1 and s1b['energy'] == s1['energy'] and s2['grid'][7] == EMPTY and s2['tile'][7] == 0 and s2['unlocked'] == s1['unlocked'] and s2['energy'] == s1['energy'] + 1 and s2['coins'] == s1['coins'] and 'E1' in s2['found'],
          f'un tocco solo non fa niente; col doppio tocco si incassa: +1 carica, la casella si vuota; la carica 1× è nella collezione')
    # fusione, ultimo gradino, cestino, poteri
    setup(pg, None, TB, extra=f'S.grid[20] = {E1}; S.grid[21] = {E1}; S.grid[15] = {E4}; S.grid[16] = {E4}; S.grid[22] = {M1}; S.level = 5; S.done = false; S.energy = 300; S.powers.magnet = 1; S.powers.shears = 1; S.powers.shovel = 1; ["E1", "E2", "E3", "E4", "M1"].forEach(k => {{ S.found[k] = 1; }});')
    mouse_drag(pg, cell_xy(pg, 20), cell_xy(pg, 21)); wait_idle(pg); s1 = S(pg)
    mouse_drag(pg, cell_xy(pg, 15), cell_xy(pg, 16)); wait_idle(pg); t_top = pg.locator('#toast').inner_text(); s2 = S(pg)
    mouse_drag(pg, cell_xy(pg, 22), cell_xy(pg, BIN)); wait_idle(pg); t_bin = pg.locator('#toast').inner_text(); s3 = S(pg)
    res_ = []
    for pw_, c_ in (('magnet', 21), ('shears', 21), ('shovel', 21)):
        pg.evaluate(f"__v2.power.pick('{pw_}')"); pg.wait_for_timeout(80); pg.mouse.click(*cell_xy(pg, c_)); pg.wait_for_timeout(120); res_.append(pg.locator('#toast').inner_text())
        if pg.evaluate("__v2.power.mode()"): pg.evaluate(f"__v2.power.pick('{pw_}')"); pg.wait_for_timeout(80)
    s4 = S(pg)
    check(s1['grid'][21] == E2 and s1['grid'][20] == EMPTY and [s2['grid'][15], s2['grid'][16]] == [E4, E4] and 'premio più grande' in t_top
          and s3['grid'][22] == M1 and s3['coins'] == s2['coins'] and 'cestino' in t_bin and s4['powers'] == s3['powers'] and s4['grid'] == s3['grid']
          and 'non attira i premi' in res_[0] and 'non si dividono' in res_[1] and 'solo sugli oggetti coperti' in res_[2],
          f'due premi uguali si fondono nel gradino dopo (1 → 2 cariche); 12 cariche è l\'ultimo; i premi non vanno nel cestino; Calamita, Lama e Martello non li toccano e non si consumano ({t_top}, {t_bin}, {res_})')
    # dal pulsante: il 4% delle volte un premio 1× (70% carica, 30% moneta)
    tut0 = S(pg)['tut']
    setup(pg, None, TB, extra='S.level = 5; S.done = false; S.energy = 300; S.queue = []; S.freeUntil = 0; S.tut = -1;')
    sp_ = pg.evaluate("""(() => { const R = Math.random, out = []; let q;
      const one = v => { q = v.slice(); Math.random = () => q.length ? q.shift() : .5; const S = __v2.S(), e = S.energy; __v2.act.spawn(); const i = S.grid.findIndex(x => x >= 0); out.push([S.grid[i], e - S.energy]); S.grid[i] = -1; };
      try { one([.01, .2]); one([.01, .9]); one([.039, .69]); one([.05]); __v2.S().tut = 0; one([.01, .2]); } finally { Math.random = R; __v2.S().tut = -1; } return out; })()""")
    pg.evaluate(f"__v2.set(S => {{ S.tut = {tut0}; }})")
    SEED_ = pg.evaluate("__v2.K.SEED")
    check([x[0] for x in sp_] == [E1, M1, E1, SEED_, SEED_] and all(x[1] == 1 for x in sp_),
          f'dal pulsante (sempre 1 carica): sotto il 4% un premio 1× (sotto il 70% una carica, sopra una moneta), altrimenti un oggetto; durante la guida del primo minuto mai premi ({sp_})')
    # le 2 catene dei premi nella Collezione (2/12 sera, l'utente: "metti le 2 catene in collezione"); un premio nuovo fa la festa come gli oggetti
    setup(pg, None, TB, extra=f'S.grid[20] = {M1}; S.grid[21] = {M1}; ["E2", "E3", "E4", "M2", "M3", "M4"].forEach(k => {{ delete S.found[k]; }}); S.found.E1 = 1; S.found.M1 = 1;')
    mouse_drag(pg, cell_xy(pg, 20), cell_xy(pg, 21)); pg.wait_for_function("__v2.party()", timeout=4000); pty = pg.locator('#party').inner_text(); pg.locator('#party').click(); wait_idle(pg)
    pg.evaluate("__v2.tab('coll')"); pg.wait_for_timeout(200)
    col_ = pg.evaluate(COLL_PREMI)
    pg.screenshot(path=f'{SHOTS}/collezione_premi.png'); pg.evaluate("__v2.tab('game')")
    check('3 monete' in pty and 'Monete' in pty and '2º di 4' in pty and col_['ws'][-1] == 'premi' and str(pg.evaluate('__v2.world.now')) in col_['ws'] and col_['ws'][:-1] == sorted(col_['ws'][:-1], key=int, reverse=True) and col_['title'] == 'Premi' and col_['open']
          and col_['found'] == [['E1', 0, 'premio_e1.webp'], ['M1', 0, 'premio_m1.webp'], ['M2', 0, 'premio_m2.webp']] and col_['hidden'] == ['E2', 'E3', 'E4', 'M3', 'M4'],
          f'le 2 catene dei premi nella Collezione, in fondo sotto i mondi (il più nuovo in alto): disegno senza numero (c’è scritto sotto), «?» per quelli da scoprire; fondendo un premio nuovo arriva la festa «Nuovo!» ({pty!r}, {col_})')
    # fine tabellone (2/12, l'utente: "a fine tabellone non si incassano, passano all'altra mappa come gli oggetti"): i premi rimasti, fuori o dentro
    # il cespuglio, passano al tabellone dopo (dopo gli oggetti; quelli che non ci stanno in coda); nel tabellone nuovo anche i suoi 3 premi 1×
    ch = rw_board(5)
    pg.evaluate(f"""__v2.set(S => {{ S.grid[25] = __v2.K.SEED + 8; S.tile[{ch[0]}] = 0; const f = S.grid.findIndex((x, i) => x < 0 && S.tile[i] === 0 && i !== {BIN}); S.grid[f] = {E2}; }})"""); s0 = S(pg)   # Albero in fiore (9º): obiettivo del 5º tabellone; un premio già fuori, uno dal pulsante
    pg.evaluate("__v2.level.check()"); drain(pg, 12000); s1 = S(pg)
    _, _, _, ech6 = LV.build(LV.hidden_of(LV.RICETTE[5]), [], 6)
    rw6 = sorted(x for x in s1['grid'] + s1['queue'] if x >= RW)
    check(len(ch) == 3 and [s0['grid'][i] for i in sorted(ch, key=LV.ORDER.index)] == [E1, M1, E1] and s1['level'] == 6 and s1['coins'] == s0['coins'] + 9 and s1['energy'] == s0['energy']
          and [s1['grid'][i] for i in ech6] == [E1, M1, E1] and rw6 == sorted([E1, M1, E1] + [E1, E1, M1, E2]),
          f'a fine tabellone i premi rimasti (fuori o dentro il cespuglio) non si incassano: passano al tabellone nuovo come gli oggetti; lì ci sono anche i suoi 3 premi 1× (carica, moneta, carica) ({rw6}, coda {[x for x in s1["queue"] if x >= RW]})')
    # salvataggi di prima: i forzieri diventano premi 1× negli stessi posti (uno fuori dal cespuglio, uno ancora dentro)
    t_ = list(TB)
    for i in (0, 1, 2, 3, 4, 8, 9): t_[i] = 2                 # intorno al 3 tutto coperto: resta nel cespuglio fitto anche dopo il caricamento
    o7 = min((7, 3), key=LV.ORDER.index)
    setup(pg, board(A1=[20]), t_, extra='S.chest = {7: 1, 3: 1}; S.tile[7] = 4;')
    reload_game(pg); s1 = S(pg)
    check(s1['chest'] == {} and s1['tile'][7] == 0 and s1['tile'][3] == 2 and s1['grid'][o7] == E1 and s1['grid'][10 - o7] == M1 and s1['grid'][20] == code('A1') and pg.locator('[data-cell="7"] b.rwn').count() == 0,
          f'salvataggio di prima con 2 forzieri: diventano premi 1× negli stessi posti (fuori dal cespuglio si vede, dentro resta coperto) ({[s1["grid"][7], s1["tile"][7], s1["grid"][3], s1["tile"][3]]})')
    pg.evaluate("__v2.tab('game')")

    # ---------- 4f) salvataggio ----------
    pg.evaluate("__v2.set(S => { S.grid[20] = 2; S.tile[20] = 0; })")
    before = S(pg); reload_game(pg); after = S(pg)
    keys = ('grid', 'tile', 'bag', 'coins', 'unlocked', 'tiles0', 'found', 'level', 'garden', 'done', 'powers', 'score', 'gems')
    check(all(before[k] == after[k] for k in keys), 'dopo aver ricaricato la pagina tutto è come prima ' + str([k for k in keys if before[k] != after[k]]))
    pg.evaluate("__v2.set(S => { S.tile[29] = 1; S.grid[29] = 27; S.tile[28] = 0; S.grid[28] = -1; })")
    pg.evaluate("localStorage.setItem(__v2.K.KEY, JSON.stringify(__v2.S()))"); reload_game(pg); s = S(pg)
    check(s['tile'][29] == 3 and s['grid'][29] == EMPTY and s['grid'].count(27) == 1 and pg.locator('[data-cell="29"] img.binImg').count() == 1, 'salvataggio senza compostiera (versione di prima): la casella in basso a destra lo ridiventa e il suo pezzo va in una casella libera')

    # ---------- 4g) tocco e Collezione ----------
    pg.locator('[data-cell="20"]').click(); pg.wait_for_timeout(100)
    check('Piantina' in pg.locator('#toast').inner_text(), 'tocco su un pezzo: nome, catena e gradino')
    pg.locator('.tabs [data-tab="coll"]').click(); pg.wait_for_timeout(150)
    nf = pg.locator('#coll .coll[data-w="1"] [data-found]').count(); nh = pg.locator('#coll .coll[data-w="1"] [data-hidden]').count(); nr = pg.locator('#coll .coll[data-w="premi"] .it').count()
    cw1 = pg.evaluate("[...document.querySelectorAll('#coll .cw')].map(b => [b.querySelector('.cwn').textContent, !!b.querySelector('img.wb'), b.getAttribute('aria-expanded')])")
    check(nf + nh == 12 and nf == len([k for k in S(pg)['found'] if k[0] == 'A']) and pg.locator('[data-hidden] .q').first.inner_text() == '?' and cw1 == [['Giardino', True, 'true'], ['Premi', True, 'true']] and nr == 8,
          f'Collezione: un solo mondo aperto, titolo «Giardino» con la sua icona e la freccetta, sotto la catena delle piante, {nf} scoperti e {nh} col "?"; sotto i Premi (2 catene da 4) ({cw1})')
    pg.screenshot(path=os.path.join(SHOTS, 'fase1_collezione.png'), full_page=True)
    pg.evaluate("__v2.tab('game')")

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
        else: ok = got == exp; merged += sum(1 for x in exp[0] if x != EMPTY) < sum(1 for x in s['grid'] if x != EMPTY)
        mism += not ok; done += 1
    check(mism == 0, f'{done} trascinamenti veri a caso (mouse e dito): esito uguale all\'anteprima ({merged} con fusioni)')

    # ---------- 4h) giardino finito: mondo completato ----------
    allg = ', '.join(f"'{L}-{c}': 1" for L in range(1, 9) for c in range(3) if (L, c) != (8, 2))
    setup(pg, board(A12=[15]), TB, extra=f"S.level = 8; S.done = true; S.garden = {{{allg}}};")
    pg.evaluate("__v2.task.auto(true); __v2.task.deliver()"); pg.wait_for_function("__v2.party()", timeout=8000); t8 = pg.locator('#party').inner_text()     # l'Albero delle stelle vola nell'ultima missione: giardino finito
    pg.locator('#party').click(); pg.wait_for_timeout(2500); pg.wait_for_load_state('networkidle'); pg.wait_for_function("!!window.__v2 && __v2.party()", timeout=8000)
    in2 = pg.evaluate("__v2.S().world"); pg.locator('#party').click()
    pg.evaluate("__v2.world.go(1)"); pg.wait_for_timeout(2500); pg.wait_for_load_state('networkidle'); pg.wait_for_function("!!window.__v2", timeout=8000); pg.wait_for_timeout(300); s = S(pg)
    lay = pg.evaluate(LAYERS)
    check('Giardino completato!' in t8 and 'borgo delle fontane' in t8 and in2 == 2 and s['world'] == 1 and s['done'] and len(s['garden']) == 24 and lay == [['stelle_dopo.webp', '', '']] and pg.locator('#garden .need, #garden .hit').count() == 0
          and 'Giardino completato' in pg.locator('#gpanel .gnext').inner_text() and 'Giardino completato' in pg.locator('.ghead').inner_text() and pg.locator('#gpanel .fin [data-world="2"]').count() == 1,
          f'fatta l\'ultima missione del giardino: "Giardino completato!", si va nel Borgo; tornando, il giardino è tutto "dopo", senza più fumetti, con «Vai nel Borgo» ({t8.splitlines()[:2]})')
    pg.screenshot(path=os.path.join(SHOTS, 'fase4_mondo_finito.png'))
    pg.evaluate("__v2.tab('game')")
    g0 = S(pg)['grid']; pg.locator('#gen').click(); pg.wait_for_timeout(100)
    check("Crea l'Albero delle stelle: 100 monete!" in pg.locator('#goal .lvh').inner_text() and pg.locator('#goal .tgt, #goal .tk').count() == 0 and S(pg)['grid'] != g0,
          'a mondo finito niente più missioni: si continua a giocare sul tabellone e in alto c\'è la sfida dell\'Albero delle stelle')
    setup(pg, board(A11=[25, 26], A3=[27]), TB, extra=f"S.level = 8; S.done = true; S.garden = {{{allg}, '8-2': 1}}; S.found.A12 = 1;")
    s0 = S(pg); pg.evaluate("window.__fx = {}; if (!window.__fxObs) { window.__fxObs = new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => { if (n.dataset && n.dataset.fx) __fx[n.dataset.fx] = (__fx[n.dataset.fx] || 0) + 1; }))); __fxObs.observe(document.body, {childList: true}); }")
    mouse_drag(pg, cell_xy(pg, 26), cell_xy(pg, 25)); pg.wait_for_timeout(2200); s = S(pg); fx = pg.evaluate("__fx")
    check(code('A12') not in s['grid'] and s['grid'][27] == code('A3') and s['coins'] == s0['coins'] + 100 and s['energy'] == s0['energy'] + 50 and s['gems'] == (s0.get('gems') or 0) + 2
          and fx.get('esplosione', 0) >= 10 and s['level'] == 8,
          f"a mondo finito l'Albero delle stelle esplode in monetine: +100 monete, +50 cariche, +2 gemme, e si resta a giocare ({fx})")

    # ---------- 4i) vecchi salvataggi (livelli e zone): si riparte dal primo tabellone ----------
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('semeV2.save'));
      const old = { v: 4, level: 3, play: 3, done: false, stars: {1: 3, 2: 2}, scores: {1: 100, 2: 250}, taps: 40, orders: [], bag: [],
        powers: {rake: 2, shears: 1, joker: 1, transform: 0, magnet: 0}, gems: 3, coins: 77, energy: 150, eAt: Date.now(), found: s.found, grid: Array(64).fill(-1), tile: Array(64).fill(0), unlocked: 5, tiles0: 51 };
      localStorage.setItem('semeV2.save', JSON.stringify(old)); Storage.prototype.setItem = () => {}; }""")
    reload_game(pg); s = S(pg)
    check(s['v'] == 6 and s['level'] == 1 and s['garden'] == {} and not s['done'] and s['powers'] == {'shovel': 2, 'shears': 1, 'magnet': 0} and s['coins'] == 77 and s['gems'] == 3
          and s['energy'] == 150 and s['score'] == 350 and sum(1 for x in s['tile'] if x in (1, 2)) == C1 and len(s['grid']) == 30,
          f"salvataggio dei livelli di prima: si riparte dal primo tabellone con monete, gemme, cariche, punti e Lama ({s['level']}, {s['powers']})")
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('semeV2.save'));
      const old = { v: 5, zone: 3, tasks: {'1-0': 1, '1-1': 1, '1-2': 1, '2-0': 1}, gifts: [], done: false, score: 1200, powers: {shears: 2, transform: 1, magnet: 1},
        gems: 0, coins: 10, energy: 40, eAt: Date.now(), found: s.found, grid: Array(64).fill(-1), tile: Array(64).fill(0), unlocked: 5, tiles0: 51, bag: [] };
      localStorage.setItem('semeV2.save', JSON.stringify(old)); Storage.prototype.setItem = () => {}; }""")
    reload_game(pg); s = S(pg)
    check(s['level'] == 1 and s['garden'] == {} and s['score'] == 1200 and s['powers'] == {'shovel': 0, 'shears': 2, 'magnet': 1} and s['coins'] == 10 and s['energy'] == 40,
          f"salvataggio delle zone: si riparte dal primo tabellone, con punti, monete, cariche e poteri (la Trasfigurazione non c'è più) ({s['powers']})")
    d0 = pg.evaluate("+document.getElementById('crust').dataset.draws"); pg.evaluate("__v2.tab('garden')"); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(200)
    check(pg.evaluate("+document.getElementById('crust').dataset.draws") > d0 and pg.evaluate("+document.getElementById('crust').dataset.rock") == C1, f'il cespuglio si ridisegna ogni volta che si apre il tabellone ({C1} caselle)')
    g64 = [-1] * 64; t64 = [0] * 64; t64[63] = 3; g64[40] = code('A5'); g64[41] = code('A3'); t64[2] = 2; g64[2] = code('A9')
    pg.evaluate("""([g, t]) => { const s = JSON.parse(localStorage.getItem('semeV2.save'));
      Object.assign(s, { v: 6, level: 2, done: false, garden: {'1-0': 1, '1-1': 1, '1-2': 1, '2-0': 1}, grid: g, tile: t, coins: 555, unlocked: 3, tiles0: 16 });
      localStorage.setItem('semeV2.save', JSON.stringify(s)); Storage.prototype.setItem = () => {}; }""", [g64, t64])
    reload_game(pg); pg.evaluate("__v2.task.auto(true); __v2.task.deliver()"); pg.wait_for_timeout(400); s = S(pg); pg.evaluate("__v2.task.auto(false)")
    free_ = sorted(x % 12 + 1 for i, x in enumerate(s['grid']) if x >= 0 and s['tile'][i] == 0)
    check(s['level'] == 2 and sorted(s['garden']) == ['1-0', '1-1', '1-2', '2-0'] and s['coins'] == 555 and len(s['grid']) == 30 and s['tiles0'] == LV.RICETTE[1][0] and free_ == [3] and s.get('tprog') == {'2-1': 1} and s['tile'][BIN] == 3,
          f"salvataggio del tabellone 8×8: stesso tabellone e missioni fatte, tabellone nuovo 5×6 con i pezzi liberi; la Pianta fiorita, che serve alla zona di adesso, vola subito nella sua missione ({free_}, {s.get('tprog')})")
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
    pg.evaluate("__v2.sett.open('info')"); pg.wait_for_timeout(100)
    info = pg.locator('#info').inner_text()
    check('missioni' in info and 'Vai!' in info and '200' in info and 'riquadrati' not in info and 'volano da soli' in info and 'ivell' not in info and 'volano nella cesta' in info, 'Info spiega tabelloni, giardino, pezzi riquadrati e cariche (fino a 200), senza "livelli"')
    pg.evaluate("__v2.sett.sec('prof')"); pg.locator('#reset').click(); pg.locator('#reset').click(); pg.wait_for_load_state('load'); pg.wait_for_timeout(600); s = S(pg)
    check(s['level'] == 1 and s['garden'] == {} and s['coins'] == 0 and s['energy'] == 100, f"\"Ricomincia da capo\": partita nuova davvero (il salvataggio all'uscita non la riscrive) ({s['coins']}, {s['energy']})")

    # ---------- primo minuto guidato, tutto ----------
    def hand_on(sel):
        h = pg.locator('#tutHand').bounding_box(); t = pg.locator(sel).bounding_box()
        return bool(h and t) and abs(h['x'] + 18 - (t['x'] + t['width'] / 2)) < 40 and abs(h['y'] + 4 - (t['y'] + t['height'] / 2)) < 50
    pg.wait_for_timeout(500); steps = []
    steps.append(['benvenuto', S(pg)['tut'] == 0 and 'Benvenuto' in pg.locator('#tutTxt').inner_text() and pg.evaluate("parseFloat(getComputedStyle(document.getElementById('tutTxt')).fontSize)") >= 22])
    pg.locator('#gpanel [data-play]').click(); pg.wait_for_timeout(1300)
    hit = "sel => { const r = document.querySelector(sel).getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return e ? (e.id || (e.closest('[id]') || {}).id || '') : ''; }"
    shade_gen = [pg.evaluate(hit, '#gen'), pg.evaluate(hit, '.tabs [data-tab="shop"]'), pg.evaluate(hit, '#mgBtn') if pg.locator('#mgBtn').count() else 'tutShade']
    steps.append(['fulmine', 'fulmine' in pg.locator('#tutTxt').inner_text() and hand_on('#gen') and pg.locator('#tutShade.on').count() == 1 and shade_gen[0] != 'tutShade' and shade_gen[1:] == ['tutShade', 'tutShade'], shade_gen])
    pg.locator('#gen').click(); pg.wait_for_timeout(700); pg.locator('#gen').click(); pg.wait_for_timeout(1300)
    steps.append(['trascina', 'Trascina' in pg.locator('#tutTxt').inner_text() and pg.locator('#tutHand').is_visible() and pg.evaluate(hit, '#board') != 'tutShade' and pg.evaluate(hit, '#gen') == 'tutShade'])
    f_ = pg.evaluate("__v2.S().grid.map((x, i) => x === 0 && __v2.S().tile[i] === 0 ? i : -1).filter(i => i >= 0)")
    mouse_drag(pg, cell_xy(pg, f_[1]), cell_xy(pg, f_[0])); pg.wait_for_function("!__v2.busy()"); drain(pg); pg.wait_for_timeout(700)
    t3 = pg.locator('#tutTxt').inner_text()
    if 'cespuglio' in t3:
        pr_ = pg.evaluate("__v2.tut.drag()"); s3 = S(pg)
        ok3 = bool(pr_) and s3['grid'][pr_[0]] == s3['grid'][pr_[1]] == code('A2') and s3['tile'][pr_[0]] == 0 and s3['tile'][pr_[1]] == 1 and pg.evaluate(hit, '#board') != 'tutShade'
        steps.append(['cespuglio', ok3, pr_])
        if pr_:
            mouse_drag(pg, cell_xy(pg, pr_[0]), cell_xy(pg, pr_[1]))
        else:
            j, fr = pg.evaluate("(() => { const S = __v2.S(); const g = __v2.level.order.filter(i => S.tile[i] === 1 && S.grid[i] >= 0); const f = __v2.level.order.filter(i => S.tile[i] === 0 && S.grid[i] < 0); return [g[0], f[0]]; })()")
            pg.evaluate(f"__v2.set(S => {{ S.grid[{fr}] = S.grid[{j}]; }})"); pg.wait_for_timeout(100)
            mouse_drag(pg, cell_xy(pg, fr), cell_xy(pg, j))
        pg.wait_for_function("!__v2.busy()"); drain(pg); pg.wait_for_timeout(700)
    steps.append(['missioni', 'missioni' in pg.locator('#tutTxt').inner_text() and pg.locator('#tutNext').inner_text() == 'Avanti' and pg.locator('#tut').evaluate("e => e.classList.contains('bottom')")])
    pg.locator('#tutNext').click(); pg.wait_for_timeout(400)
    steps.append(['obiettivo', 'riquadro rosso' in pg.locator('#tutTxt').inner_text() and pg.locator('#tutNext').inner_text() == 'Inizia!'])
    pg.locator('#tutNext').click(); pg.wait_for_timeout(400)
    steps.append(['fine', S(pg)['tut'] == -1 and not pg.locator('#tut').is_visible() and not pg.locator('#tutHand').is_visible() and pg.locator('#tutShade.on').count() == 0])
    check(all(s_[1] for s_ in steps), f'primo minuto guidato, con scritte grandi, la manina e lo scuro su tutto tranne quello da toccare: Gioca → pulsante col fulmine (2 semi) → trascina un seme sull\'altro → la manina dal Germoglio fatto a quello nel cespuglio → le missioni → l\'obiettivo → fine ({steps})')

    # ---------- mondi 2 e 3: si passa al Borgo finito il Giardino, si può tornare; minigiochi nuovi ----------
    W = pg.evaluate("[2, 3].map(w => { const A = window.ART[w], B = window.ART[1]; return [A.short, A.worldChain, A.minigame.kind, A.levels.map((l, k) => l.cover === B.levels[k].cover && JSON.stringify(l.hidden) === JSON.stringify(B.levels[k].hidden) && l.tasks.map(t => [t.g, t.n]).join() === B.levels[k].tasks.map(t => [t.g, t.n]).join() && !!l.area && l.tasks.every(t => t.t && t.ok)).every(Boolean), A.levels[0].area, A.levels[7].tasks[2].t]; })")
    check(W == [['Borgo', 'C', 'bolle', True, 'La porta del borgo', 'La Fontana delle stelle'], ['Villaggio', 'B', 'mattoni', True, 'La fornace', 'Il Cancello delle stelle']],
          f'mondi 2 (Borgo, acqua, bolle) e 3 (Villaggio, mattoni): stessi tabelloni del mondo 1 (durata uguale), missioni 3 × G−2, 2 × G−1, 1 × G con i nomi della proposta ({W})')
    cw = br.new_context(viewport={'width': 390, 'height': 844}); pw = cw.new_page(); werr = []
    pw.on('pageerror', lambda e: werr.append(str(e))); pw.goto(URL); pw.wait_for_load_state('networkidle')
    keys = [f'{L}-{c}' for L in range(1, 9) for c in range(3) if f'{L}-{c}' != '8-2']
    pw.evaluate(f"__v2.set(S => {{ S.tut = -1; S.level = 8; S.done = true; S.garden = Object.fromEntries({json.dumps(keys)}.map(k => [k, 1])); S.grid[25] = __v2.K.SEED + 11; S.coins = 4321; S.gems = 7; S.powers = {{shovel: 2, shears: 3, magnet: 4}}; S.score = 99000; }})")
    pw.evaluate("__v2.tab('game')"); pw.evaluate("__v2.task.deliver()"); pw.wait_for_function("__v2.party()", timeout=8000); p1 = pw.locator('#party').inner_text()
    pw.locator('#party').click(); pw.wait_for_timeout(2500); pw.wait_for_load_state('networkidle'); pw.wait_for_function("!!window.__v2 && __v2.party()", timeout=8000)
    s2 = pw.evaluate("__v2.S()"); p2 = pw.locator('#party').inner_text()
    check('Giardino completato' in p1 and 'borgo delle fontane' in p1 and s2['world'] == 2 and s2['maxWorld'] == 2 and s2['level'] == 1 and not s2['garden'] and '1' in s2.get('wsave', {})
          and all(x < 0 or x >= RW or x // 12 == 2 for x in s2['grid']) and s2['coins'] >= 4321, f"finito il Giardino: festa, poi si va nel Borgo (mondo 2, catena dell'acqua, tabellone 1) ({p1[:60]!r})")
    check('Benvenuto nel borgo delle fontane' in p2 and s2['gems'] == 7 and s2['powers'] == {'shovel': 2, 'shears': 3, 'magnet': 4} and s2['score'] >= 99000,
          f'nel Borgo: benvenuto; monete, gemme, poteri e punti sono quelli di prima ({p2[:50]!r})')
    pw.locator('#party').click()
    # Collezione (1/12, ordine 3/12): tutte le catene dei mondi aperti, il più nuovo in alto e i Premi in fondo; aperto il mondo di adesso, gli altri chiusi (si aprono dal titolo)
    CJ = "[...document.querySelectorAll('#coll .cw')].map(b => [b.querySelector('.cwn').textContent, !!b.querySelector('.wb'), !!b.querySelector('.ar'), b.getAttribute('aria-expanded') === 'true', [...b.nextElementSibling.querySelectorAll('.it')].map(i => (i.dataset.found || i.dataset.hidden)[0]).join(''), b.nextElementSibling.offsetParent !== null])"
    pw.evaluate("__v2.set(S => { S.found.A1 = 1; S.found.A2 = 1; S.found.A12 = 1; })")
    pw.evaluate("__v2.tab('coll')"); pw.wait_for_timeout(200); c2a = pw.evaluate(CJ)
    pw.locator('#coll .cw[data-w="1"]').click(); pw.wait_for_timeout(150); c2b = pw.evaluate(CJ); nfA = pw.locator('#coll .coll[data-w="1"] [data-found]').count()
    pw.screenshot(path=f'{SHOTS}/collezione_mondi.png', full_page=True)
    pw.locator('#coll .cw[data-w="1"]').click(); pw.wait_for_timeout(150); c2c = pw.evaluate(CJ)
    check(c2a == [['Borgo', True, True, True, 'C' * 12, True], ['Giardino', True, True, False, 'A' * 12, False], ['Premi', True, True, True, 'E' * 4 + 'M' * 4, True]] and c2b[1][3] and c2b[1][5] and c2b[0][3] and nfA == len([k for k in pw.evaluate('__v2.S()')['found'] if k[0] == 'A']) and nfA >= 3
          and c2c == c2a, f'Collezione nel Borgo: in alto «Borgo» aperto con la catena dell\'acqua, sotto «Giardino» chiuso, in fondo i Premi; toccando il titolo si apre (piante: {nfA} scoperte) e si richiude ({c2a})')
    pw.evaluate("__v2.tab('garden')"); pw.wait_for_timeout(300)
    gws = pw.evaluate("[...document.querySelectorAll('#garden .gw')].map(b => [b.textContent.trim().replace(/^[^A-Za-z]+/, ''), b.classList.contains('on'), !!b.querySelector('.wb')])")
    pos2 = pw.evaluate("(() => { const g = document.getElementById('gscroll'), s = document.querySelector('#garden .scene').getBoundingClientRect(), p = document.getElementById('gpanel').getBoundingClientRect(); return [Math.round(s.top + g.scrollTop), Math.round(p.height)]; })()")
    pw.locator('#garden .gw[data-world="1"]').click(); pw.wait_for_timeout(2500); pw.wait_for_load_state('networkidle'); pw.wait_for_function("!!window.__v2", timeout=8000); pw.wait_for_timeout(500)
    s1 = pw.evaluate("__v2.S()"); t1 = pw.locator('#toast').inner_text()
    pos1 = pw.evaluate("(() => { const g = document.getElementById('gscroll'), s = document.querySelector('#garden .scene').getBoundingClientRect(), p = document.getElementById('gpanel').getBoundingClientRect(); return [Math.round(s.top + g.scrollTop), Math.round(p.height)]; })()")
    check(abs(pos1[0] - pos2[0]) <= 3 and abs(pos1[1] - pos2[1]) <= 3, f'il disegno sta alla stessa altezza nel Borgo in corso e nel Giardino finito (pannello in basso alto uguale: {pos2} e {pos1})')
    check(gws == [['Giardino', False, True], ['Borgo', True, True]] and s1['world'] == 1 and s1['level'] == 8 and len(s1['garden']) == 24 and '2' in s1['wsave'] and 'giardino' in t1,
          f'dalla Home si torna nel Giardino (tutto com\'era, tabellone infinito) e il Borgo resta salvato ({gws}, {t1!r})')
    pw.evaluate("__v2.tab('coll')"); pw.wait_for_timeout(200); c1 = pw.evaluate(CJ); pw.evaluate("__v2.tab('garden')"); pw.wait_for_timeout(200)
    check([x[0] for x in c1] == ['Borgo', 'Giardino', 'Premi'] and [x[3] for x in c1] == [False, True, True] and c1[1][4] == 'A' * 12 and c1[2][4] == 'E' * 4 + 'M' * 4 and c1[0][4] == 'C' * 12,
          f'Collezione tornati nel Giardino: sempre in ordine, in alto «Borgo» (il più nuovo) chiuso, poi «Giardino» aperto, in fondo i Premi ({[x[:4] for x in c1]})')
    pw.locator('#garden .gw[data-world="2"]').click(); pw.wait_for_timeout(2500); pw.wait_for_load_state('networkidle'); pw.wait_for_function("!!window.__v2", timeout=8000)
    # minigioco del Borgo: bolle che salgono, si scoppiano strisciando
    pw.evaluate("__v2.shop.free(true); __v2.mg.open(); __v2.mg.start(true)"); pw.wait_for_timeout(200); pw.evaluate("__v2.mg.freeze(true); __v2.mg.clear()")     # il giro in più costa gemme: per la prova gratis
    title2 = pw.evaluate("__v2.mg.title")
    pw.evaluate("__v2.mg.put(120, 400); __v2.mg.put(200, 400)"); mouse_drag(pw, (60, 380), (260, 380)); pw.wait_for_timeout(400)
    b0 = pw.evaluate("__v2.mg.state()")                                # strisciando non si scoppia: vale solo il tocco
    pw.mouse.click(120, 400); pw.mouse.click(200, 400); pw.wait_for_timeout(500)
    b1 = pw.evaluate("__v2.mg.state()")
    pw.evaluate("__v2.mg.put(200, 600, 'wasp')"); pw.mouse.click(200, 600); pw.wait_for_timeout(300); b2 = pw.evaluate("__v2.mg.state()")
    pw.evaluate("__v2.mg.freeze(false); __v2.mg.clear(); __v2.mg.put(150, 700, undefined, -300)"); pw.wait_for_timeout(400)
    rise = [o for o in pw.evaluate("__v2.mg.objs()") if abs(o['x'] - 150) < 1]      # la bolla messa dalla prova (intanto il gioco ne lancia altre dal fondo)
    pw.evaluate("__v2.mg.end()"); pw.locator('[data-mg="take"]').wait_for(state='visible', timeout=6000); card2 = pw.locator('#mgCard').inner_text(); pw.locator('[data-mg="take"]').click()
    check(title2 == 'Scoppia le bolle' and b0['n'] == 0 and b0['obj'] == 2 and b1['n'] == 3 and b1['cut'] == 2 and b2['n'] == 0 and b2['hits'] == 1 and rise and rise[0]['rise'] and rise[0]['y'] < 700 and 'bolle' in card2,
          f'Borgo: «Scoppia le bolle» solo col tocco (strisciando non scoppiano), 2 bolle toccate di fila = 3 ⚡, la medusa toglie 5, le bolle salgono ({b0}, {b1}, {b2}, {rise[:1]}, {card2[:40]!r})')
    # disegni del Borgo (30/11): bolle al posto del cespuglio, borgo prima/dopo con 24 maschere, sfondo, minigioco; parole delle bolle
    A2 = pw.evaluate("""(async () => { const A = window.ART[2], sc = A.garden.scene, mg = A.minigame, C = A.crust, K8 = [1, 2, 3, 4, 5, 6, 7, 8];
      const urls = [...K8.map(C.pile), ...[1, 2, 3, 4].map(C.bubble), ...[1, 2, 3, 4].map(C.pop), ...[...K8, 9, 10, 11, 12].map(C.frag), sc.prima, sc.dopo, ...sc.masks, A.background.url,
        mg.bg, mg.bad1, mg.bad2, mg.prize, ...mg.items.flatMap(i => [i.whole, i.pop])];
      const ok = await Promise.all(urls.map(u => fetch(u).then(r => r.ok, () => false)));
      return { n: urls.length, bad: urls.filter((u, i) => !ok[i]), all: [sc.hits, sc.spots, sc.need, sc.boxes].map(x => x.length), z1: sc.hits.slice(0, 3).flat().length, mondo2: urls.every(u => u.includes('/mondo2/')) }; })()""")
    pw.evaluate("__v2.tab('game')"); pw.wait_for_timeout(600)
    bg2 = pw.evaluate("[getComputedStyle(document.getElementById('bgGame')).backgroundImage, document.getElementById('bgGame').classList.contains('on')]")
    s2b = pw.evaluate("__v2.S()"); gi = next((i for i in range(len(s2b['tile'])) if s2b['tile'][i] == 1 and s2b['grid'][i] >= 0), None)
    tg = ''
    if gi is not None:
        pw.mouse.click(*cell_xy(pw, gi)); pw.wait_for_timeout(250); tg = pw.locator('#toast').inner_text()
    pw.screenshot(path=f'{SHOTS}/mondo2_tabellone.png')
    # bolle del Borgo (1/12): solo disegni interi. Caselle fitte = mucchi pieni; caselle rade = una bolla grande col centro trasparente
    # e l'oggetto dentro; niente sulle caselle libere; nessun disegno esce dal tabellone; niente lastra da ritagliare
    fo = pw.evaluate("""(() => { const cv = document.getElementById('crust'), x = cv.getContext('2d'), W = cv.width, H = cv.height, d = x.getImageData(0, 0, W, H).data;
      const S = __v2.S(), N = 5, R = 6, cw = W / N, ch = H / R, al = (px, py) => d[(Math.round(py) * W + Math.round(px)) * 4 + 3], C = window.ART[2].crust;
      let cov = 0, covOk = 0, gl = 0, glRim = 0, glMid = 0, free = 0, freeInk = 0;
      S.tile.forEach((t, i) => { const c = i % N, r = Math.floor(i / N), mx = (c + .5) * cw, my = (r + .5) * ch;
        if (t === 2) { cov++; let ok = 1; for (let a = .2; a <= .81; a += .1) for (let b = .2; b <= .81; b += .1) if (al((c + a) * cw, (r + b) * ch) < 250) ok = 0; covOk += ok; }
        else if (t === 1) { gl++; let rim = 0; for (let b = .03; b <= .13; b += .01) rim = Math.max(rim, al(mx, (r + b) * ch)); if (rim > 150) glRim++; if (al(mx, my) < 40) glMid++; }
        else if (t === 0) { free++; if (al(mx, my) > 20) freeInk++; } });
      const pcs = [...document.querySelectorAll('#board .cell')].map((el, i) => [S.tile[i], el.querySelector('img.pc')]).filter(([t, im]) => im);
      const sc = im => +new DOMMatrix(getComputedStyle(im).transform).a.toFixed(2);
      return { cov, covOk, gl, glRim, glMid, free, freeInk, whole: cv.dataset.whole, old: ['slab', 'crack', 'clump'].filter(k => k in C),
        inBubble: [...new Set(pcs.filter(([t]) => t === 1).map(([t, im]) => sc(im)))], freePieces: [...new Set(pcs.filter(([t]) => t === 0).map(([t, im]) => sc(im)))] }; })()""")
    check(fo['whole'] == '1' and not fo['old'] and fo['cov'] > 0 and fo['cov'] == fo['covOk'] and fo['gl'] > 0 and fo['gl'] == fo['glRim'] == fo['glMid'] and fo['freeInk'] == 0
          and fo['inBubble'] == [.84] and fo['freePieces'] in ([1], []),
          f'Borgo: solo disegni interi (niente lastra ritagliata, niente fuori dal tabellone): mucchi pieni sulle caselle fitte, una bolla grande col centro trasparente e l\'oggetto dentro sulle rade, niente sulle libere ({fo})')
    tl2 = [0] * SIZE; tl2[BIN] = 3; tl2[15] = 1; setup(pw, board(C1=[15, 16]), tl2, extra='S.unlocked = 0; S.tiles0 = 1;'); pw.wait_for_timeout(300)
    mouse_drag(pw, cell_xy(pw, 16), cell_xy(pw, 15)); dr = [0, 0, 0]
    for _ in range(30):
        dr = [max(dr[0], pw.locator('.frag[data-fx="goccia"]').count()), max(dr[1], pw.locator('.frag[data-fx="gocciolina"]').count()), max(dr[2], pw.locator('.frag[data-fx="foglia"], .frag[data-fx="fogliolina"]').count())]
        pw.wait_for_timeout(60)
    srcs = pw.evaluate("[...new Set([...document.querySelectorAll('.frag')].map(i => i.src.split('/').pop().split('?')[0]))]")
    wait_idle(pw); s2c = pw.evaluate("__v2.S()")
    check(s2c['grid'][15] == code('C2') and s2c['tile'][15] == 0 and dr[0] >= 4 and dr[1] >= 1 and dr[2] == 0,
          f'Borgo: le bolle si rompono in goccioline che cadono (non foglie/piume), 3 restano sul pezzo e colano ({dr}, {srcs})')
    pw.evaluate("__v2.tab('garden')"); pw.wait_for_timeout(900)
    home2 = pw.evaluate("[[...document.querySelectorAll('#garden .scene img.sc')].map(i => i.src.split('/').pop().split('?')[0]), document.querySelectorAll('#garden .hit').length, document.querySelectorAll('#garden .need').length]")
    pw.screenshot(path=f'{SHOTS}/mondo2_home.png')
    check(A2['n'] == 71 and not A2['bad'] and A2['all'] == [24, 24, 24, 24] and A2['mondo2'] and 'mondo2/sfondo_gioco' in bg2[0] and bg2[1]
          and home2 == [['borgo_prima.webp'], A2['z1'], 3] and 'nella bolla' in tg and 'cespuglio' not in tg,
          f'Borgo con i disegni dell\'utente: {A2["n"]} immagini (mucchi, bolle grandi e scoppi, gocce, borgo con 24 maschere, sfondo, minigioco) tutte presenti, Home col borgo «prima», sul tabellone si parla della bolla ({A2["bad"]}, {home2}, {tg!r})')
    # mondo 3: «Acchiappa i mattoni» con la carriola
    pw.evaluate("__v2.set(S => { S.maxWorld = 3; })"); pw.evaluate("__v2.world.go(3, true)"); pw.wait_for_timeout(2500); pw.wait_for_load_state('networkidle'); pw.wait_for_function("!!window.__v2 && __v2.party()", timeout=8000)
    pw.locator('#party').click(); s3 = pw.evaluate("__v2.S()")
    pw.evaluate("__v2.shop.free(true); __v2.mg.open(); __v2.mg.start(true)"); pw.wait_for_timeout(200); pw.evaluate("__v2.mg.clear()"); cart = pw.evaluate("__v2.mg.cart(200)")
    pw.evaluate(f"__v2.mg.clear(); __v2.mg.put(190, {cart['y'] - 140}, undefined, 400); __v2.mg.put(215, {cart['y'] - 140}, undefined, 400); __v2.mg.put(40, {cart['y'] - 140}, undefined, 400)")
    pw.wait_for_timeout(900); m1 = pw.evaluate("__v2.mg.state()")
    pw.evaluate(f"__v2.mg.cart(200); __v2.mg.put(200, {cart['y'] - 140}, 'wasp', 400)"); pw.wait_for_timeout(700); m2 = pw.evaluate("__v2.mg.state()")
    pw.evaluate(f"__v2.mg.cart(200); __v2.mg.put(200, {cart['y'] - 140}, 'shears', 400)"); pw.wait_for_timeout(700); m3 = pw.evaluate("__v2.mg.state()")
    pw.mouse.move(300, cart['y']); pw.mouse.down(); pw.mouse.move(80, cart['y'], steps=5); pw.wait_for_timeout(300); cx = pw.evaluate("__v2.mg.cart().cx"); pw.mouse.up()
    pw.evaluate("__v2.mg.end()"); pw.locator('[data-mg="take"]').wait_for(state='visible', timeout=6000); card3 = pw.locator('#mgCard').inner_text(); pw.locator('[data-mg="take"]').click()
    dq = pw.evaluate("__v2.daily.force(['mg', 'fruit']); __v2.daily.state().tasks.map(t => __v2.daily.state() && t.id)"); pw.evaluate("__v2.tab('quest')"); pw.wait_for_timeout(200); qt = pw.locator('#quest').inner_text()
    check(s3['world'] == 3 and all(x < 0 or x >= RW or x // 12 == 1 for x in s3['grid']) and m1['cut'] == 2 and m1['n'] == 3 and m2['n'] == 0 and m2['hits'] == 1 and m3['hits'] == 2 and abs(cx - 80) < 70 and 'mattoni' in card3
          and '«Acchiappa i mattoni»' in qt and 'Prendi 20 mattoni' in qt and not werr,
          f'Villaggio: «Acchiappa i mattoni», la carriola segue il dito, 2 mattoni presi insieme = 3 ⚡ (quello lontano no), mattone rovente −5, vaso −2; i compiti del giorno parlano del minigioco del mondo ({m1}, {m2}, {m3}, {cx:.0f}) {werr[:2]}')
    # muro del Villaggio (2/12, seconda versione dei disegni dell'utente: mattoni grigio-azzurri a file sfalsate): trama ripetuta a quadrati
    # di 2 caselle, così ogni casella è larga 2 mattoni e alta 4 file e i bordi cadono sulla malta; casella crepata = muro con un buco al
    # centro, da cui si vede il pezzo (più piccolo); si rompe in polvere e cocci (niente foglie né gocce)
    A3 = pw.evaluate("""(async () => { const A = window.ART[3], C = A.crust, sc = A.garden.scene, K = n => [...Array(n).keys()].map(k => k + 1);
      const M = A.minigame, urls = [C.slab, ...K(8).map(C.crack), ...K(12).map(C.frag), A.background.url, sc.prima, sc.dopo, ...sc.masks,
        ...M.items.map(x => x.whole), M.bad1, M.bad2, M.cart, M.prize, M.dust, M.shards, M.bg];     /* anche il minigioco (3/12) */
      const ok = await Promise.all(urls.concat(['art/ui/mondo3.webp']).map(u => fetch(u).then(r => r.ok, () => false)));
      return { n: urls.length, bad: urls.filter((u, i) => !ok[i]).concat(ok[urls.length] ? [] : ['art/ui/mondo3.webp']), badge: A.badge, fire: M.fire === true, mondo3: urls.every(u => u.includes('/mondo3/')), size: C.slabSize, clump: 'clump' in C, use: C.fragUse.concat(C.dust).sort((a, b) => a - b).join(','),
        /* ogni costruzione è una missione sola, intera, con un posto da toccare (il mulino due: la casa e la ruota nell'acqua); le 3 di una
           sezione sono staccate (i riquadri si toccano appena, per il bordo morbido delle maschere) */
        staccate: sc.hits.every(h => h.length >= 1 && h.length <= 2) && [...Array(8).keys()].every(z => [[0, 1], [0, 2], [1, 2]].every(([i, j]) => {
          const a = sc.boxes[z * 3 + i], b = sc.boxes[z * 3 + j], w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
          return Math.max(0, w) * Math.max(0, h) < .25 * Math.min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])); })),
        land: sc.land === undefined,
        all: [sc.hits, sc.spots, sc.need, sc.boxes].map(x => x.length), z1: sc.hits.slice(0, 3).flat().length, vuote: sc.hits.filter(h => !h.length).length, wh: [sc.w, sc.h],
        dentro: sc.need.every(([x, y]) => x > 0 && x < sc.w && y > 0 && y < sc.h) && sc.hits.flat().every(([x, y]) => x > 0 && x < sc.w && y > 0 && y < sc.h),
        nomi: [A.levels[0].tasks.map(t => t.t).join(' | '), A.levels[3].tasks.map(t => t.t).join(' | '), A.levels[7].tasks.map(t => t.t).join(' | ')] }; })()""")
    tl3 = [0] * SIZE; tl3[BIN] = 3
    for i in (3, 4, 8, 9, 13, 14): tl3[i] = 2
    for i in (7, 12, 15): tl3[i] = 1
    pw.evaluate("__v2.tab('game')"); setup(pw, board(B1=[15, 16], B2=[7, 12]), tl3, extra='S.unlocked = 0; S.tiles0 = 1;'); pw.wait_for_timeout(900)
    bg3 = pw.evaluate("[getComputedStyle(document.getElementById('bgGame')).backgroundImage, document.getElementById('bgGame').classList.contains('on')]")
    pw.mouse.click(*cell_xy(pw, 7)); pw.wait_for_timeout(250); tg3 = pw.locator('#toast').inner_text()
    pw.screenshot(path=f'{SHOTS}/mondo3_tabellone.png')
    mu = pw.evaluate("""(() => { const cv = document.getElementById('crust'), x = cv.getContext('2d'), W = cv.width, H = cv.height, d = x.getImageData(0, 0, W, H).data;
      const S = __v2.S(), N = 5, R = 6, cw = W / N, ch = H / R, px = (ux, uy) => { const k = (Math.round(uy / 100 * ch) * W + Math.round(ux / 100 * cw)) * 4; return [d[k], d[k + 1], d[k + 2], d[k + 3]]; };
      const mattone = c => c[3] > 250 && c[2] - c[0] >= 18 && c[0] < 135;
      /* la riga di malta è larga meno di un punto a questa misura: si riconosce perché lì (o nel punto accanto) è molto più chiaro dei mattoni della casella */
      const malta = (ux, uy, ref) => Math.max(...[-1, 0, 1].map(k => px(ux, uy + k * 100 / ch)[0])) >= ref + 15;
      let fitte = 0, intere = 0, crepate = 0, crepOk = 0, libere = 0, sporche = 0;
      S.tile.forEach((t, i) => { const c = i % N, r = Math.floor(i / N), X = c * 100, Y = r * 100;
        if (t === 2) { fitte++;                                       /* file 1 e 3: due mattoni interi; file 2 e 4: sfalsate di mezzo mattone (uno intero al centro) */
          let ok = 1; const mm = [[25, 12.5], [75, 12.5], [50, 37.5], [25, 62.5], [75, 62.5], [50, 87.5]].map(([a, b]) => px(X + a, Y + b)), ref = Math.max(...mm.map(c => c[0]));
          if (!mm.every(mattone)) ok = 0;
          for (const b of [25, 50, 75]) if (!malta(X + 37, Y + b, ref)) ok = 0;                /* fra una fila e l'altra c'è la malta */
          if (r > 0 && S.tile[i - N] === 2 && !malta(X + 37, Y, ref)) ok = 0;                  /* il bordo fra due caselle fitte, una sopra l'altra, è malta */
          if (c > 0 && S.tile[i - 1] === 2 && !mattone(px(X, Y + 37.5))) ok = 0;               /* nelle file sfalsate il mattone continua nella casella accanto */
          intere += ok; }
        else if (t === 1) { crepate++; const ang = [[8, 8], [92, 8], [8, 92], [92, 92]].filter(([a, b]) => px(X + a, Y + b)[3] > 200).length;
          if (px(X + 50, Y + 50)[3] < 20 && ang === 4) crepOk++; }
        else if (t === 0) { libere++; if (px(X + 50, Y + 50)[3] > 20) sporche++; } });
      const pcs = [...document.querySelectorAll('#board .cell')].map((el, i) => [S.tile[i], el.querySelector('img.pc')]).filter(([t, im]) => im), sc = im => +new DOMMatrix(getComputedStyle(im).transform).a.toFixed(2);
      return { fitte, intere, crepate, crepOk, libere, sporche, nelBuco: [...new Set(pcs.filter(([t]) => t === 1).map(([t, im]) => sc(im)))], liberi: [...new Set(pcs.filter(([t]) => t === 0).map(([t, im]) => sc(im)))] }; })()""")
    mouse_drag(pw, cell_xy(pw, 16), cell_xy(pw, 15)); dr3 = [0, 0, 0]
    for _ in range(25):
        dr3 = [max(dr3[0], pw.locator('.frag[data-fx="coccio"]').count()), max(dr3[1], pw.locator('.frag[data-fx="polvere"]').count()),
               max(dr3[2], pw.locator('.frag[data-fx="foglia"], .frag[data-fx="fogliolina"], .frag[data-fx="goccia"], .frag[data-fx="gocciolina"]').count())]
        pw.wait_for_timeout(60)
    wait_idle(pw); s3c = pw.evaluate("__v2.S()")
    check(A3['n'] == 61 and not A3['bad'] and A3['badge'] == 'mondo3' and A3['fire'] and A3['mondo3'] and A3['size'] == 200 and not A3['clump'] and A3['use'] == '1,2,3,4,5,6,7,8,9,10,11,12' and 'mondo3/sfondo_gioco' in bg3[0] and bg3[1]
          and mu['fitte'] == 6 and mu['intere'] == 6 and mu['crepate'] == 3 and mu['crepOk'] == 3 and mu['sporche'] == 0 and mu['nelBuco'] == [.7] and mu['liberi'] in ([1], []) and 'nel muro' in tg3 and 'cespuglio' not in tg3,
          f"Villaggio: muro dell'utente ({A3['n']} immagini presenti, sfondo del tabellone, minigioco col fuoco animato, icona tonda del mondo): ogni casella fitta è larga 2 mattoni e alta 4 file sfalsate con la malta sui bordi, la crepata è un muro col buco al centro e il pezzo dentro più piccolo, niente sulle libere ({mu}, {A3['bad']}, {tg3!r})")
    check(s3c['grid'][15] == code('B2') and s3c['tile'][15] == 0 and dr3[0] >= 4 and dr3[1] >= 1 and dr3[2] == 0,
          f'Villaggio: il muro si rompe in una nuvola di polvere e cocci che volano (niente foglie né gocce) ({dr3})')
    # suoni del Villaggio (3/12, l'utente: "il suono del muro che si rompe… anche i suoni del minigioco: mattone che cade, vaso che si rompe, mattone infuocato")
    snd3 = pw.evaluate("""[['cespuglio', 'taglio', 'cesoie', 'vespa'].map(e => __v2.snd.of(e)).join(), ['muro', 'mattone', 'vaso', 'rovente'].map(e => (SUONI.list.find(l => l[0] === e) || [])[2]).join(''),
      ['muro', 'mattone', 'vaso', 'rovente'].map(e => __v2.snd.choice[e]).join('')]""")
    check(snd3 == ['muro,mattone,vaso,rovente', '2222', 'ABCA'],
          f'Villaggio: suoni suoi al posto di cespuglio, taglio, cesoie e vespa (muro, mattone nella carriola, vaso, mattone infuocato), scelti dall’utente muro A, mattone B, vaso C, infuocato A ({snd3})')
    check(A3['nomi'] == ['Il bancale dei mattoni | Il deposito | La fornace', 'Il barbecue | Il capanno degli attrezzi | La casetta', "La lanterna delle stelle | L'osservatorio | Il Cancello delle stelle"],
          f"Villaggio: una costruzione di mattoni per missione, la principale per ultima (zona 1, 4 e 8: {A3['nomi']})")
    # mappa del Villaggio (2/12 sera, rifatta col metodo del Giardino): "dopo" = villaggio con 24 costruzioni staccate, "prima" = lo stesso
    # disegno col prato al loro posto, senza fondamenta; ogni costruzione è una missione sola ("ogni costruzione deve essere fine a se stessa")
    pw.evaluate("__v2.tab('garden')"); pw.wait_for_timeout(900)
    home3 = pw.evaluate("[[...document.querySelectorAll('#garden .scene img.sc')].map(i => i.src.split('/').pop().split('?')[0]), document.querySelectorAll('#garden .hit').length, document.querySelectorAll('#garden .need').length]")
    pw.screenshot(path=f'{SHOTS}/mondo3_home.png')
    pw.evaluate("__v2.set(S => { S.level = 4; S.garden = {}; for (let L = 1; L <= 3; L++) for (let c = 0; c < 3; c++) S.garden[L + '-' + c] = 1; S.garden['4-0'] = 1; S.tprog = {}; })"); pw.evaluate("__v2.tab('game'); __v2.tab('garden')"); pw.wait_for_timeout(900)
    home3b = pw.evaluate("[[...document.querySelectorAll('#garden .scene img.sc')].map(i => i.src.split('/').pop().split('?')[0]), document.querySelectorAll('#garden .need').length, document.getElementById('garden').innerText.includes('La casetta')]")
    pw.screenshot(path=f'{SHOTS}/mondo3_home_zona4.png')
    check(A3['all'] == [24, 24, 24, 24] and A3['vuote'] == 0 and A3['wh'] == [1024, 1536] and A3['dentro'] and home3 == [['villaggio_prima.webp'], A3['z1'], 3] and A3['z1'] == 3
          and 'villaggio_dopo.webp' in home3b[0] and home3b[1] == 2 and home3b[2] and A3['staccate'],
          f"Villaggio: Home col villaggio vuoto e i 3 fumetti della fornace, 24 maschere con i loro posti da toccare; con la zona 4 a metà restano i fumetti di capanno e casetta ({home3}, {home3b}, {A3['all']})")
    # missione fatta nel Villaggio: il nuvolone come negli altri mondi (3/12, l'utente: "non mi piace la caduta dall'alto degli edifici…
    # torna alla stessa animazione degli altri mondi con il nuvolone che copre l'immagine")
    pw.evaluate("__v2.set(S => { S.tprog['4-1'] = 2; })"); pw.evaluate("__v2.tab('game'); __v2.tab('garden')"); pw.wait_for_timeout(700)
    pw.evaluate("() => { __v2.task.do(1); }")                          # senza aspettare la fine della missione
    try: pw.wait_for_function("document.querySelectorAll('[data-fx=\"nuvola\"]').length > 0", timeout=3000); nuv3 = pw.locator('[data-fx="nuvola"]').count()
    except Exception: nuv3 = 0
    an3 = pw.evaluate("""(() => { const im = document.querySelector('#garden .scene img.sc.new'); if (!im) return null;
      const tf = im.getAnimations().map(a => a.effect.getKeyframes().map(k => k.transform || '').join(' ')).join(' | ');
      return { fresh: im.dataset.fresh, mask: (im.style.maskImage || im.style.webkitMaskImage || '').includes('m11.png'), cade: tf.includes('translateY') }; })()""")
    pw.screenshot(path=f'{SHOTS}/mondo3_nuvola.png'); wait_idle(pw); s3g = pw.evaluate("__v2.S().garden")
    check(an3 and an3['fresh'] == '11' and an3['mask'] and not an3['cade'] and nuv3 >= 3 and '4-1' in s3g,
          f"Villaggio: «Vai!» sul capanno: il nuvolone copre il punto e il capanno compare, come negli altri mondi (niente caduta dall'alto) ({an3}, {nuv3} nuvole)")
    # ---------- mondo 4: il Porto di legno (3/12; l'utente: "A mondo 4"; tutti i disegni dell'utente) ----------
    pw.evaluate("__v2.set(S => { S.maxWorld = 4; })"); pw.evaluate("__v2.world.go(4, true)"); pw.wait_for_timeout(2500); pw.wait_for_load_state('networkidle'); pw.wait_for_function("!!window.__v2 && __v2.party()", timeout=8000)
    p4 = pw.locator('#party').inner_text(); pw.locator('#party').click(); s4 = pw.evaluate("__v2.S()")
    A4 = pw.evaluate("""(async () => { const A = window.ART[4], C = A.crust, sc = A.garden.scene, K = n => [...Array(n).keys()].map(k => k + 1);
      const M = A.minigame, urls = [...K(8).map(C.pile), ...K(4).map(C.bubble), ...K(4).map(C.pop), ...K(12).map(C.frag), A.background.url, sc.prima, sc.dopo, ...sc.masks,
        ...M.items.map(x => x.whole), M.bad1, M.bad2, M.prize, M.dust, M.shards, M.ring, M.bg];
      const extra = ['art/ui/mondo4.webp', A.url('D', 1), A.url('D', 12)], ok = await Promise.all(urls.concat(extra).map(u => fetch(u).then(r => r.ok, () => false)));
      return { n: urls.length, bad: urls.concat(extra).filter((u, i) => !ok[i]), badge: A.badge, kind: M.kind, mondo4: urls.every(u => u.includes('/mondo4/')), old: ['slab', 'crack', 'clump'].filter(k => k in C),
        catena: A.chains.find(c => c.id === A.worldChain).items.join(' | '), all: [sc.hits, sc.spots, sc.need, sc.boxes].map(x => x.length), vuote: sc.hits.filter(h => !h.length).length, wh: [sc.w, sc.h],
        z1: sc.hits.slice(0, 3).flat().length, dentro: sc.need.every(([x, y]) => x > 0 && x < sc.w && y > 0 && y < sc.h) && sc.hits.flat().every(([x, y]) => x > 0 && x < sc.w && y > 0 && y < sc.h),
        nomi: [0, 2, 7].map(z => A.levels[z].area + ': ' + A.levels[z].tasks.map(t => t.t).join(' | ')) }; })()""")
    check(s4['world'] == 4 and 'porto di legno' in p4.lower() and all(x < 0 or x >= RW or x // 12 == 3 for x in s4['grid']) and A4['n'] == 68 and not A4['bad'] and A4['mondo4'] and A4['badge'] == 'mondo4'
          and A4['kind'] == 'pesci' and not A4['old'] and A4['catena'].startswith('Rametto | Asse') and A4['catena'].endswith('Veliero | Veliero delle stelle')
          and A4['all'] == [24, 24, 24, 24] and A4['vuote'] == 0 and A4['wh'] == [1024, 1536] and A4['dentro']
          and A4['nomi'] == ['Il pontile: Le cassette del pesce | La piattaforma di assi | Il pontile', 'I pescatori: La barchetta a riva | Lo stendino delle reti | La casetta dei pescatori',
                             'Il porto delle stelle: La campana del molo | La casa del capitano | Il Veliero delle stelle'],
          f"Porto di legno: si entra col benvenuto, sul tabellone solo la catena del legno; {A4['n']} disegni dell'utente tutti presenti (reti, sfondo, porto con 24 maschere, minigioco), icona tonda, missioni del porto ({p4[:40]!r}, {A4['bad']}, {A4['nomi']})")
    # suoni del Porto (3/12, l'utente: "si prepara i suoni"): suoi al posto di cespuglio, taglio, vespa e cesoie, 3 versioni da scegliere
    snd4 = pw.evaluate("""[['cespuglio', 'taglio', 'vespa', 'cesoie'].map(e => __v2.snd.of(e)).join(), ['rete', 'pesce', 'granchio', 'scarpone'].map(e => (SUONI.list.find(l => l[0] === e) || [])[2]).join(''),
      ['rete', 'pesce', 'granchio', 'scarpone'].map(e => __v2.snd.choice[e]).join('')]""")
    check(snd4 == ['rete,pesce,granchio,scarpone', '3333', 'CCBA'],
          f'Porto: suoni suoi al posto di cespuglio, taglio, vespa e cesoie (rete che si strappa, pesce preso, granchio, scarpone), scelti dall’utente rete C, pesce C, granchio B, scarpone A ({snd4})')
    # minigioco «Pesca i pesci» (l'utente: "con il tocco si prendono"): strisciando non si pesca, il tocco sì; granchio −5, scarpone −2
    pw.evaluate("__v2.shop.free(true); __v2.mg.open(); __v2.mg.start(true)"); pw.wait_for_timeout(200); pw.evaluate("__v2.mg.freeze(true); __v2.mg.clear()")
    k4 = pw.evaluate("[__v2.mg.kind, __v2.mg.title]")
    pw.evaluate("__v2.mg.put(120, 400); __v2.mg.put(230, 400)"); mouse_drag(pw, (60, 380), (300, 380)); pw.wait_for_timeout(400); f0 = pw.evaluate("__v2.mg.state()")
    pw.mouse.click(120, 400); pw.mouse.click(230, 400); pw.wait_for_timeout(150); fx4 = pw.evaluate("__v2.mg.fx()"); pw.wait_for_timeout(350); f1 = pw.evaluate("__v2.mg.state()")
    pw.evaluate("__v2.mg.put(200, 600, 'wasp')"); pw.mouse.click(200, 600); pw.wait_for_timeout(300); f2 = pw.evaluate("__v2.mg.state()")
    pw.evaluate("__v2.mg.put(200, 600, 'shears')"); pw.mouse.click(200, 600); pw.wait_for_timeout(300); f3 = pw.evaluate("__v2.mg.state()")
    pw.evaluate("__v2.mg.freeze(false); __v2.mg.clear()"); pw.wait_for_timeout(1600); j1 = pw.evaluate("__v2.mg.objs()"); pw.wait_for_timeout(250); j2 = pw.evaluate("__v2.mg.objs()")
    pw.screenshot(path=f'{SHOTS}/mondo4_minigioco.png')
    pw.evaluate("__v2.mg.end()"); pw.locator('[data-mg="take"]').wait_for(state='visible', timeout=6000); card4 = pw.locator('#mgCard').inner_text(); pw.locator('[data-mg="take"]').click()
    pw.evaluate("__v2.daily.force(['mg', 'fruit'])"); pw.evaluate("__v2.tab('quest')"); pw.wait_for_timeout(200); qt4 = pw.locator('#quest').inner_text()
    salta = bool(j1) and all(o['fish'] for o in j1) and all(0 < o['y'] < 844 for o in j1) and any(o['vy'] < 0 for o in j1 + j2)
    check(k4 == ['pesci', 'Pesca i pesci'] and f0['n'] == 0 and f0['obj'] == 2 and f1['n'] == 3 and f1['cut'] == 2 and f2['n'] == 0 and f2['hits'] == 1 and f3['hits'] == 2 and salta
          and fx4.count('gocce') == 2 and fx4.count('goccia') >= 20 and 'spruzzo' not in fx4
          and 'pesci' in card4 and '«Pesca i pesci»' in qt4 and 'Pesca 20 pesci' in qt4,
          f'Porto: «Pesca i pesci» col tocco (strisciando no), 2 pesci di fila = 3 ⚡ con le goccioline (niente spruzzo a corona: l\'utente «non della caduta in acqua»), granchio −5, scarpone −2; i pesci saltano fuori dall\'acqua dentro lo schermo; i compiti del giorno parlano dei pesci ({f0}, {f1}, {f2}, {f3}, {sorted(set(fx4))}, {j1[:2]})')
    # reti del Porto: come le bolle del Borgo, solo disegni interi (mucchi sulle fitte, rete leggera sulle rade, niente sulle libere);
    # si rompono in corde, nodi, galleggianti e sughero (niente foglie, gocce o cocci); sul tabellone si parla della rete
    tl4 = [0] * SIZE; tl4[BIN] = 3
    for i in (3, 4, 8, 9, 13, 14): tl4[i] = 2
    for i in (7, 12, 15): tl4[i] = 1
    pw.evaluate("__v2.tab('game')"); setup(pw, board(D1=[15, 16], D2=[7, 12]), tl4, extra='S.unlocked = 0; S.tiles0 = 1;'); pw.wait_for_timeout(900)
    bg4 = pw.evaluate("[getComputedStyle(document.getElementById('bgGame')).backgroundImage, document.getElementById('bgGame').classList.contains('on')]")
    pw.mouse.click(*cell_xy(pw, 7)); pw.wait_for_timeout(250); tg4 = pw.locator('#toast').inner_text()
    pw.screenshot(path=f'{SHOTS}/mondo4_tabellone.png')
    re4 = pw.evaluate("""(() => { const cv = document.getElementById('crust'), x = cv.getContext('2d'), W = cv.width, H = cv.height, d = x.getImageData(0, 0, W, H).data;
      const S = __v2.S(), N = 5, cw = W / N, ch = H / 6, al = (px, py) => d[(Math.round(py) * W + Math.round(px)) * 4 + 3];
      let cov = 0, covOk = 0, gl = 0, glOk = 0, free = 0, freeInk = 0;
      S.tile.forEach((t, i) => { const c = i % N, r = Math.floor(i / N);
        if (t === 2) { cov++; let n = 0, k = 0; for (let a = .2; a <= .81; a += .1) for (let b = .2; b <= .81; b += .1) { n++; if (al((c + a) * cw, (r + b) * ch) >= 200) k++; } if (k >= .9 * n) covOk++; }
        else if (t === 1) { gl++; let n = 0, corda = 0, vuoto = 0, pieno = 0; for (let a = .2; a <= .81; a += .05) for (let b = .2; b <= .81; b += .05) { n++; const v = al((c + a) * cw, (r + b) * ch); if (v > 100) corda++; if (v < 40) vuoto++; if (v > 200) pieno++; } if (corda > .1 * n && vuoto > .3 * n && !pieno) glOk++; }
        else if (t === 0) { free++; if (al((c + .5) * cw, (r + .5) * ch) > 20) freeInk++; } });
      return { cov, covOk, gl, glOk, free, freeInk, whole: cv.dataset.whole }; })()""")
    mouse_drag(pw, cell_xy(pw, 16), cell_xy(pw, 15)); dr4 = [0, 0]
    for _ in range(25):
        dr4 = [max(dr4[0], pw.locator('.frag[data-fx="corda"]').count()), max(dr4[1], pw.locator('.frag[data-fx="foglia"], .frag[data-fx="fogliolina"], .frag[data-fx="goccia"], .frag[data-fx="gocciolina"], .frag[data-fx="coccio"]').count())]
        pw.wait_for_timeout(60)
    wait_idle(pw); s4c = pw.evaluate("__v2.S()")
    check(re4['whole'] == '1' and re4['cov'] == re4['covOk'] == 6 and re4['gl'] == 3 and re4['glOk'] == 3 and re4['freeInk'] == 0 and 'mondo4/sfondo_gioco' in bg4[0] and bg4[1]
          and 'nella rete' in tg4 and 'cespuglio' not in tg4 and s4c['grid'][15] == code('D2') and s4c['tile'][15] == 0 and dr4[0] >= 4 and dr4[1] == 0,
          f"Porto: reti dell'utente sul tabellone (mucchi pieni sulle 6 fitte, rete leggera un po' trasparente con le maglie vuote sulle 3 rade, niente sulle libere), sfondo di assi; la rete si rompe in corde e galleggianti ({re4}, {dr4}, {tg4!r})")
    # Home del Porto (mappa finale e «prima» dell'utente, 24 maschere a sagoma) e Collezione col Porto in cima
    pw.evaluate("__v2.tab('garden')"); pw.wait_for_timeout(900)
    home4 = pw.evaluate("[[...document.querySelectorAll('#garden .scene img.sc')].map(i => i.src.split('/').pop().split('?')[0]), document.querySelectorAll('#garden .hit').length, document.querySelectorAll('#garden .need').length, [...document.querySelectorAll('#garden .gw')].map(b => b.textContent.trim())]")
    pw.screenshot(path=f'{SHOTS}/mondo4_home.png')
    pw.evaluate("__v2.tab('coll')"); pw.wait_for_timeout(300); co4 = pw.evaluate("[...document.querySelectorAll('#coll .cw')].map(b => [b.querySelector('.cwn').textContent, b.getAttribute('aria-expanded')])")
    pw.evaluate("__v2.tab('garden')"); pw.wait_for_timeout(300)
    check(home4[0] == ['porto_prima.webp'] and home4[1] == A4['z1'] and home4[2] == 3 and [w.split()[-1] for w in home4[3]] == ['Giardino', 'Borgo', 'Villaggio', 'Porto']
          and co4 == [['Porto', 'true'], ['Villaggio', 'false'], ['Borgo', 'false'], ['Giardino', 'false'], ['Premi', 'true']],
          f"Porto: Home col porto vuoto e i 3 fumetti del pontile, i 4 mondi in alto; nella Collezione il Porto è in cima (aperto) e i Premi in fondo ({home4}, {co4})")
    cw.close()
    # ---------- più oggetti di quelli che servono (1/12 sera, l'utente: "verifica che quando ho sul tabellone più oggetti di quelli che
    # servono per le missioni… prenda solo il numero che serve… una volta mi è sembrato che mi ha preso 4 piante fiorite") ----------
    cq = br.new_context(viewport={'width': 390, 'height': 844}); pq = cq.new_page(); qerr = []
    pq.on('pageerror', lambda e: qerr.append(str(e)))
    pq.goto(URL); pq.wait_for_function("!!window.__v2", timeout=10000); pq.wait_for_timeout(400)
    pq.evaluate("document.getElementById('tutSkip').click()"); pq.evaluate("__v2.tab('game')"); pq.wait_for_timeout(300)
    QCNT = "(g => { const S = __v2.S(), K = __v2.K; let n = 0; for (let i = 0; i < K.SIZE; i++) if (S.tile[i] === K.T_NONE && S.grid[i] === K.SEED + g - 1) n++; return n; })"
    QPUT = "((g, n) => __v2.set(S => { const K = __v2.K; let k = 0; for (let i = 0; i < K.SIZE && k < n; i++) if (S.tile[i] === K.T_NONE && S.grid[i] === K.EMPTY) { S.grid[i] = K.SEED + g - 1; k++; } }))"
    QCARDS = "[...document.querySelectorAll('#goal .tk')].map(b => b.querySelector('.tn').textContent + ' ' + b.querySelector('.tt').textContent)"
    pq.evaluate(QPUT + "(3, 5)"); pq.evaluate("__v2.task.deliver()"); pq.wait_for_timeout(1200)
    q1 = (pq.evaluate("__v2.task.prog(1, 0)"), pq.evaluate(QCNT + "(3)"))
    pq.evaluate(QPUT + "(4, 4)"); pq.evaluate("__v2.task.deliver()"); pq.wait_for_timeout(1200)
    q2 = (pq.evaluate("__v2.task.prog(1, 1)"), pq.evaluate(QCNT + "(4)")); qc1 = pq.evaluate(QCARDS)
    check(q1 == (3, 2) and q2 == (2, 2) and qc1 == ['3/3 Piantina', '2/2 Fiore', '0/1 Pianta fiorita'],
          f"più oggetti di quelli che servono: con 5 Piantine la missione ne prende 3 e 2 restano; con 4 Fiori ne prende 2 e 2 restano; le schede dicono {qc1}")
    pq.evaluate(QPUT + "(5, 4)"); pq.evaluate("__v2.task.deliver()")
    for _ in range(60):
        pq.wait_for_timeout(500); pq.evaluate("__v2.party() && __v2.act.closeParty()")
        if not pq.evaluate("__v2.task.flowing() || __v2.busy()") and pq.evaluate("__v2.S().level") == 2: break
    pq.wait_for_timeout(1500); pq.evaluate("__v2.party() && __v2.act.closeParty()"); pq.wait_for_timeout(400); pq.evaluate("__v2.tab('game')"); pq.wait_for_timeout(300)
    q3 = pq.evaluate("(() => { const S = __v2.S(); return [S.level, __v2.task.area(), S.tprog]; })()"); qc2 = pq.evaluate(QCARDS)
    check(q3[0] == 2 and q3[1] == 2 and q3[2] == {'2-0': 2, '2-1': 2} and pq.evaluate(QCNT + "(5)") == 1 and pq.evaluate(QCNT + "(4)") == 0 and qc2 == ['2/3 Fiore', '2/2 Pianta fiorita', '0/1 Cespuglietto fiorito'] and not qerr,
          f"4 Piante fiorite quando la zona ne chiede 1: una chiude la zona, si passa al tabellone dopo e la zona nuova (che ne chiede 2) prende le sue 2: ne resta 1, e le schede lo dicono giuste ({qc2}) {qerr[:2]}")
    cq.close()
    # ---------- mondo finito (2/12, l'utente su Giulia: "è normale che finito il 1 mondo… come mai non passa al secondo?") ----------
    # a) chi aveva già fatto tutte le 24 missioni quando il mondo dopo non c'era: all'avvio il mondo dopo si apre e ci si va
    cw = br.new_context(viewport={'width': 390, 'height': 844}); pw2 = cw.new_page(); werr = []
    pw2.on('pageerror', lambda e: werr.append(str(e)))
    pw2.goto(URL); pw2.wait_for_function("!!window.__v2", timeout=10000); pw2.wait_for_timeout(300)
    pw2.evaluate("__v2.set(S => { S.tut = -1; for (let L = 1; L <= 8; L++) for (let c = 0; c < 3; c++) S.garden[L + '-' + c] = 1; S.level = 8; S.done = true; S.score = 137840; delete S.maxWorld; })")
    pan0 = pw2.evaluate("(() => { __v2.tab('garden'); return document.getElementById('gpanel').innerText; })()")
    pw2.wait_for_timeout(700); pw2.reload(); pw2.wait_for_function("!!window.__v2 && __v2.party()", timeout=10000); pw2.wait_for_timeout(300)
    pt1 = pw2.locator('#party').inner_text(); sA = pw2.evaluate("__v2.S()")
    pw2.locator('#party').click(); pw2.wait_for_timeout(2500); pw2.wait_for_load_state('networkidle'); pw2.wait_for_function("!!window.__v2", timeout=10000); pw2.wait_for_timeout(400)
    sB = pw2.evaluate("__v2.S()")
    check('Tutte le 24 missioni fatte' in pan0 and 'Vai nel' not in pan0 and 'Giardino completato' in pt1 and 'borgo delle fontane' in pt1.lower() and sA.get('maxWorld') == 2 and sB['world'] == 2 and sB['level'] == 1 and sB['score'] == 137840 and not werr,
          f"Giardino già finito quando il Borgo non c'era (prima: «{pan0.splitlines()[1] if len(pan0.splitlines()) > 1 else pan0}», senza tasto): riaprendo il gioco parte «Giardino completato!» e si va nel Borgo, coi punti ({sB['world']}, {sB['score']}) {werr[:2]}")
    cw.close()
    # b) fine del mondo giocata davvero: l'ultimo oggetto chiude l'ultima zona; chiudendo subito la festa (l'ultimo tabellone si sta ancora chiudendo) si passa lo stesso
    cw = br.new_context(viewport={'width': 390, 'height': 844}); pw2 = cw.new_page(); werr = []
    pw2.on('pageerror', lambda e: werr.append(str(e)))
    pw2.goto(URL); pw2.wait_for_function("!!window.__v2", timeout=10000); pw2.wait_for_timeout(300)
    pw2.evaluate("document.getElementById('tutSkip').click()"); pw2.evaluate("__v2.tab('game')"); pw2.wait_for_timeout(200)
    pw2.evaluate("""__v2.set(S => { const K = __v2.K; for (let L = 1; L <= 7; L++) for (let c = 0; c < 3; c++) S.garden[L + '-' + c] = 1; S.level = 8; S.done = false;
      const put = [10, 10, 10, 11, 11, 12]; let k = 0; for (let i = 0; i < K.SIZE && k < put.length; i++) if (S.tile[i] === K.T_NONE && S.grid[i] === K.EMPTY) S.grid[i] = K.SEED + put[k++] - 1; })""")
    pw2.evaluate("__v2.task.deliver()")
    seen = ''
    for _ in range(80):
        pw2.wait_for_timeout(250)
        try:
            if pw2.evaluate("!!window.__v2 && __v2.party()"):
                tx = pw2.locator('#party').inner_text()
                if 'completato' in tx: seen = tx; pw2.locator('#party').click(); break       # chiusa subito
                pw2.locator('#party').click()
        except Exception: pass
    ok_w = False
    for _ in range(40):
        pw2.wait_for_timeout(300)
        try:
            if pw2.evaluate("!!window.__v2 && __v2.S().world === 2"): ok_w = True; break
        except Exception: pass
    sC = pw2.evaluate("__v2.S()")
    check('Giardino completato' in seen and ok_w and sC['maxWorld'] == 2 and len(sC['wsave']['1']['garden']) == 24 and sC['wsave']['1']['done'] and not werr,
          f"fine del mondo giocata: l'ultimo oggetto chiude l'ultima zona, «Giardino completato!», e anche chiudendo subito la festa si arriva nel Borgo (mondo {sC['world']}) {werr[:2]}")
    cw.close()
    # missioni in ordine (2/12, regola dell'utente): una missione piena non si scopre prima di quelle che la precedono
    co = br.new_context(viewport={'width': 390, 'height': 844}); po = co.new_page(); po.goto(URL + '&noauto=1&fit=0'); po.wait_for_function("!!window.__v2", timeout=10000); po.wait_for_timeout(300)
    setup(po, board(A1=[27]), TB, extra="S.tut = -1; S.level = 1; S.done = false; S.garden = {}; S.tprog = {'1-0': 3, '1-1': 2}; S.score = 0;"); po.evaluate("__v2.tab('game'); __v2.tut.tick()"); po.wait_for_timeout(500)
    po.locator('#goal [data-task="1"]').click(force=True); po.wait_for_timeout(2600); wait_idle(po); so1 = sorted(po.evaluate("__v2.S().garden")); po.evaluate("__v2.tab('game')"); po.wait_for_timeout(300)
    po.locator('#goal [data-task="1"]').click(force=True); po.wait_for_timeout(2600); wait_idle(po); so2 = sorted(po.evaluate("__v2.S().garden"))
    setup(po, board(A1=[27]), TB, extra="S.level = 1; S.done = false; S.garden = {}; S.tprog = {'1-0': 1, '1-1': 2}; S.score = 0;"); po.evaluate("__v2.tab('game')"); po.wait_for_timeout(300)
    po.locator('#goal [data-task="1"]').click(force=True); po.wait_for_timeout(500); to3 = po.locator('#toast').inner_text(); so3 = po.evaluate("[Object.keys(__v2.S().garden).length, __v2.S().tprog]")
    check(so1 == ['1-0'] and so2 == ['1-0', '1-1'] and so3 == [0, {'1-0': 1, '1-1': 2}] and to3.startswith('Prima «'),
          f"missioni in ordine: con la prima e la seconda piene, toccando la seconda si scopre la prima e poi la seconda ({so1} → {so2}); se alla prima mancano pezzi la seconda aspetta ({to3!r})")
    co.close()
    # c) il regalo di bentornato lo decide il cloud (2/12): senza collegamento non si dà, nemmeno a chi ha sul telefono il gioco di prima
    cw = br.new_context(viewport={'width': 390, 'height': 844})
    cw.add_init_script("try { if (!localStorage.getItem('semeStelle.players.v1')) localStorage.setItem('semeStelle.players.v1', JSON.stringify({ list: [{ id: 'p1', name: 'Giulia', icon: '🦊', updated: 5 }], current: 'p1' })); } catch (e) {}")
    pw2 = cw.new_page(); pw2.goto(URL); pw2.wait_for_function("!!window.__v2", timeout=10000); pw2.wait_for_timeout(1500)
    sD = pw2.evaluate("__v2.S()"); pD = pw2.evaluate("__v2.party()")
    pw2.reload(); pw2.wait_for_function("!!window.__v2", timeout=10000); pw2.wait_for_timeout(1000); sD2 = pw2.evaluate("__v2.S()"); pD2 = pw2.evaluate("__v2.party()")
    check(not pD and not pD2 and sD['coins'] == 0 and sD2['coins'] == 0 and sD['energy'] == sD2['energy'] and not sD.get('v1') and not sD2.get('v1') and not sD2.get('nameAgain'),
          f"bentornato della v1 senza collegamento: niente regalo e niente festa, lo decide il cloud (monete {sD['coins']} → {sD2['coins']}, cariche {sD['energy']})")
    cw.close()
    # ---------- fumetti delle missioni in cima alla mappa (1/12): verso il basso, interi, mai sotto il titolo o i pulsanti dei mondi ----------
    cn = br.new_context(viewport={'width': 390, 'height': 844}); pn = cn.new_page(); pn.goto(URL); pn.wait_for_function("!!window.__v2", timeout=10000); pn.wait_for_timeout(400)
    NEEDJS = """(() => { const R = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, sc = R(document.querySelector('#garden .scene'));
      const ob = [...document.querySelectorAll('#garden .ghead, #garden .gworlds')].map(R), nd = [...document.querySelectorAll('#garden .need')];
      const cut = nd.filter(b => { const r = R(b); return r[1] < sc[1] - 1 || r[0] < sc[0] - 1 || r[2] > sc[2] + 1 || ob.some(o => r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]); }).length;
      const dn = nd.filter(b => b.classList.contains('dn')), tip = dn.every(b => { const a = getComputedStyle(b, '::after'); return parseFloat(a.top) < 0 && parseFloat(a.borderBottomWidth) > 0 && parseFloat(a.borderTopWidth) === 0; });
      const cover = dn.some((a, i) => dn.slice(i + 1).some(b => { const p = R(a), q = R(b); return Math.min(p[2], q[2]) - Math.max(p[0], q[0]) > 2 && Math.min(p[3], q[3]) - Math.max(p[1], q[1]) > 8; }));
      return { n: nd.length, cut, dn: dn.length, tip, cover, ob: ob.length }; })()"""
    def needs_of(px, z):
        px.evaluate(f"__v2.set(S => {{ S.tut = -1; S.garden = {{}}; for (let L = 1; L < {z}; L++) for (let c = 0; c < 3; c++) S.garden[L + '-' + c] = 1; }})")
        px.evaluate("__v2.tab('garden')"); px.wait_for_timeout(500); return px.evaluate(NEEDJS)
    n1 = [needs_of(pn, z) for z in (1, 7, 8)]; pn.screenshot(path=f'{SHOTS}/45_fumetti_giardino.png')
    pn.evaluate("__v2.set(S => { S.maxWorld = 2; })"); pn.evaluate("__v2.world.go(2, true)"); pn.wait_for_timeout(2500); pn.wait_for_load_state('networkidle'); pn.wait_for_function("!!window.__v2", timeout=8000); pn.wait_for_timeout(400)
    pn.evaluate("__v2.act.closeParty()"); n2 = [needs_of(pn, z) for z in (1, 7, 8)]; pn.screenshot(path=f'{SHOTS}/46_fumetti_borgo.png')
    pn.set_viewport_size({'width': 360, 'height': 640}); pn.wait_for_timeout(300); pn.evaluate("document.getElementById('gscroll').scrollTop = 0"); n3 = pn.evaluate(NEEDJS)
    # dall'1/12 sera la mappa sta tutta fra il titolo e il pannello: vanno in giù solo i fumetti che uscirebbero dal bordo alto della mappa
    check(all(x['n'] == 3 and x['cut'] == 0 and x['tip'] and not x['cover'] for x in n1 + n2 + [n3]) and n1[0]['dn'] == 0 and n2[0]['dn'] == 0 and n1[2]['dn'] >= 1 and n2[2]['dn'] >= 1
          and n2[2]['ob'] == 2 and n3['dn'] >= 1,
          f"missioni in cima alla mappa: i fumetti che uscirebbero dal bordo vanno sotto l'oggetto con la punta in su, tutti interi, mai sotto il titolo né sotto i pulsanti dei mondi, anche su uno schermo piccolo (in giù: Giardino {[x['dn'] for x in n1]}, Borgo {[x['dn'] for x in n2]}, 360×640 {n3['dn']})")
    cn.close()

    # ---------- telefono ----------
    pg.goto(URL + '&noauto=1&shopfree=1&fit=0'); pg.wait_for_load_state('networkidle'); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(100)
    check(not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), 'niente scorrimento orizzontale sul telefono')
    check(not pg.locator('#dev').is_visible(), 'barra dev nascosta sul telefono')
    bb = pg.locator('#board').bounding_box(); eb = pg.locator('#energy').bounding_box(); gl = pg.locator('#goal').bounding_box()
    cw = pg.locator('[data-cell="0"]').bounding_box()
    check(abs((bb['width'] - 12) / (bb['height'] - 12) - 5 / 6) < .01 and abs(cw['width'] - cw['height']) < 1 and cw['width'] >= 55 and eb['y'] + eb['height'] <= 844 - 56 and gl['y'] + gl['height'] <= bb['y'],
          f"tabellone 5 × 6 con caselle quadrate da {cw['width']:.0f} px, barra e missioni sopra, cesta e timer visibili sopra le schede ({bb['width']:.0f} × {bb['height']:.0f})")
    pg.locator('#gear').click(); pg.locator('.setTabs [data-set="info"]').click(); pg.wait_for_timeout(100)
    import re as _re
    check(bool(_re.match(r'Versione del \d\d/\d\d/\d{4}, \d\d:\d\d UTC', pg.locator('#ver').inner_text())), 'versione in Info e guida: ' + pg.locator('#ver').inner_text())
    pg.locator('#setX').click(); pg.evaluate("__v2.tab('game')")
    pg.screenshot(path=os.path.join(SHOTS, 'fase1_telefono.png'))
    check(not errs, 'nessun errore nella pagina ' + (str(errs[:3]) if errs else ''))

    # ---------- dev ----------
    pd = br.new_page(viewport={'width': 1280, 'height': 900}); pd.goto(URL.replace('?debug=1', '?dev=1&debug=1')); pd.wait_for_load_state('networkidle')
    pd.evaluate("__v2.set(S => { S.tut = -1; })"); pd.evaluate("__v2.tab('game')"); pd.locator('[data-dev="level"]').click(); drain(pd, 15000); pd.wait_for_timeout(300)
    rd = pd.evaluate("[Object.keys(__v2.S().garden).sort(), __v2.S().level]")
    check(pd.locator('#dev').is_visible() and pd.locator('#pal img').count() == 12 and rd == [['1-0', '1-1', '1-2'], 2], f'barra dev con ?dev=1: 12 piante per il pennello; "Pezzi delle missioni" mette i pezzi che mancano, che volano nelle missioni: zona finita e tabellone dopo ({rd})')
    # «Resetta mondo corrente» (2/12, l'utente: "nel debug mi metti «resetta mondo corrente»?"): nel Borgo, col Giardino messo da parte
    pd.evaluate("__v2.set(S => { S.maxWorld = 2; })"); pd.evaluate("__v2.world.go(2, true)"); pd.wait_for_timeout(2000); pd.wait_for_load_state('networkidle'); pd.wait_for_function("!!window.__v2 && __v2.party()", timeout=8000)
    pd.locator('#party').click(); pd.wait_for_timeout(300); wr0 = pd.evaluate("__v2.S()")
    pd.evaluate("__v2.tab('game')"); pd.locator('[data-dev="level"]').click(); drain(pd, 15000); pd.wait_for_timeout(300); wr1 = pd.evaluate("__v2.S()")
    pd.locator('[data-dev="wreset"]').click(); pd.wait_for_timeout(1500); pd.wait_for_load_state('networkidle'); pd.wait_for_function("!!window.__v2", timeout=8000); pd.wait_for_timeout(700)
    wr2 = pd.evaluate("__v2.S()"); wrt = pd.locator('#toast').inner_text(); wrf = pd.evaluate("[document.getElementById('fVal').textContent, __v2.party(), document.getElementById('garden').classList.contains('on')]")
    same = lambda k: wr2.get(k) == wr1.get(k)
    check(pd.locator('[data-dev="wreset"]').inner_text() == 'Resetta mondo corrente' and sorted(wr1['garden']) == ['1-0', '1-1', '1-2'] and wr1['level'] == 2 and any(k[0] == 'C' for k in wr1['found'])
          and wr2['world'] == 2 and wr2['level'] == 1 and wr2['garden'] == {} and wr2['tprog'] == {} and not wr2['done'] and not wr2['unlocked'] and not wr2['queue']
          and sorted(wr2['found']) == sorted(wr0['found']) and not any(k[0] == 'C' for k in wr2['found'])
          and len(wr2['grid']) == 30 and sum(1 for q in wr2['grid'] if q >= 0) == sum(1 for q in wr0['grid'] if q >= 0) and sum(1 for q in wr2['tile'] if q) == sum(1 for q in wr0['tile'] if q)
          and all(same(k) for k in ('score', 'coins', 'energy', 'gems', 'powers', 'maxWorld', 'wsave', 'name', 'mg'))
          and wrf == ['1/12', False, True] and 'Borgo' in wrt and 'ricominciato' in wrt,
          f"barra dev, «Resetta mondo corrente»: il Borgo torna al primo tabellone senza missioni fatte e coi suoi pezzi da scoprire; punti, monete, cariche, poteri e il Giardino messo da parte restano ({wr2['level']}, {sorted(wr2['garden'])}, {sorted(wr2['found'])}, {wr2['score']}, {wrf}, {wrt!r})")
    # «Apri tutti i mondi» (3/12, per provare il Porto senza finire gli altri): si aprono tutti i mondi, si cambiano dalla Home
    pd.locator('[data-dev="mondi"]').click(); pd.wait_for_timeout(300); dm = [pd.evaluate("__v2.S().maxWorld"), pd.locator('#toast').inner_text()]
    pd.evaluate("__v2.tab('garden')"); pd.wait_for_timeout(500); dm.append(pd.evaluate("document.querySelectorAll('#garden .gw').length"))
    check(dm[0] == 4 and 'mondi aperti' in dm[1] and dm[2] == 4, f'barra dev, «Apri tutti i mondi»: si aprono tutti e 4, dalla Home si cambia mondo ({dm})')
    pd.close()

    # ---------- gioco pubblicato al posto della v1 (1/12 sera): indirizzo principale, service worker nuovo, aggiornamento da solo ----------
    c2 = br.new_context(viewport={'width': 390, 'height': 844}); p2 = c2.new_page(); e2 = []
    p2.on('pageerror', lambda e: e2.append(str(e)))
    p2.goto(f'http://127.0.0.1:{port}/mergetest/?debug=1'); p2.wait_for_function("!!window.__v2", timeout=10000)
    at2 = p2.evaluate("location.pathname + location.search"); head2 = p2.evaluate("[document.title, !!document.querySelector('link[rel=manifest]'), !!document.querySelector('link[rel=\"apple-touch-icon\"]')]")
    man2 = p2.evaluate("fetch('../manifest.webmanifest').then(r => r.json()).then(m => [m.start_url, m.scope, m.icons.length + m.icons.filter(i => i.purpose === 'maskable').length, /giardino/.test(m.description)])")   # 2 icone, nessuna "maskable" (il disegno arriva ai bordi: su Android verrebbe tagliato)
    root_src = open(os.path.join(REPO, 'index.html')).read()
    check(at2 == '/mergetest/v2/?debug=1' and head2 == ['Dal seme alle stelle', True, True] and man2 == ['./', './', 2, True] and len(root_src) < 2000 and 'semeStelle' not in root_src,
          f"l'indirizzo principale porta subito al gioco nuovo, tenendo quello che c'è dopo il ?; il gioco di prima non è più sul sito ({at2}, {head2})")
    # telefono che aveva il gioco di prima: la sua cache c'è ancora; con il service worker nuovo sparisce, e il gioco nuovo si apre anche offline
    p2.evaluate("caches.open('seme-stelle-v4').then(c => c.put('./vecchio', new Response('v1')))")
    scope = p2.evaluate("() => Promise.race([navigator.serviceWorker.register('../sw.js', {updateViaCache: 'none'}).then(() => navigator.serviceWorker.ready).then(r => r.scope), new Promise(r => setTimeout(() => r(null), 20000))])")
    p2.reload(); p2.wait_for_load_state('networkidle'); p2.reload(); p2.wait_for_load_state('networkidle')
    keys2 = p2.evaluate("caches.keys()")
    ok2 = p2.evaluate(f"!!navigator.serviceWorker.controller && !!window.__v2 && __v2.S().tile.filter(x => x === 1 || x === 2).length == {C1}")
    check(bool(scope) and scope.endswith('/mergetest/') and ok2 and keys2 == ['seme-stelle-v2a'] and not e2,
          f"service worker nuovo (../sw.js, su tutto il sito): il gioco si apre e funziona, la cache del gioco di prima è stata cancellata ({keys2})")
    c2.set_offline(True)
    try:
        p2.reload(); p2.wait_for_function("!!window.__v2", timeout=10000); p2.wait_for_timeout(700)
        off2 = p2.evaluate("(() => { const im = [...document.querySelectorAll('#garden img')].filter(i => i.offsetParent); return [!!window.__v2, im.length > 0, im.every(i => i.complete && i.naturalWidth > 0), !!window.ART]; })()")
    except Exception as ex: off2 = [str(ex)[:80]]
    c2.set_offline(False)
    check(off2 == [True, True, True, True], f"offline: il gioco si riapre lo stesso, con i suoi disegni ({off2})")
    c2.close()
    # aggiornamento da solo: version.json dice che c'è una versione più nuova → la pagina si ricarica, una volta sola
    c3 = br.new_context(viewport={'width': 390, 'height': 844})
    c3.add_init_script("try { sessionStorage.setItem('__loads', String(+(sessionStorage.getItem('__loads') || 0) + 1)); } catch (e) {}")
    c3.route('**/version.json*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"v": "99991231-2359"}'))
    p3 = c3.new_page(); p3.goto(URL); p3.wait_for_function("!!window.__v2", timeout=10000)
    p3.wait_for_timeout(6500); p3.wait_for_function("!!window.__v2", timeout=10000); l3a = p3.evaluate("+sessionStorage.getItem('__loads')")
    p3.wait_for_timeout(5500); l3b = p3.evaluate("[+sessionStorage.getItem('__loads'), sessionStorage.getItem('semeV2.upd'), !!window.__v2]")
    vj = json.load(open(os.path.join(REPO, 'version.json')))
    check(l3a == 2 and l3b == [2, '99991231-2359', True] and 'version.json' in open(os.path.join(REPO, 'v2/tools/versione.py')).read() and isinstance(vj.get('v'), str),
          f"aggiornamento da solo: con una versione più nuova in version.json la pagina si ricarica da sola, una volta sola ({l3a}, {l3b})")
    c3.close()

    # ---------- online (Fase 5) con un accesso e un database finti ----------
    import re as _re2
    from urllib.parse import urlparse, parse_qs, unquote
    DBHOST = 'https://mergetest-65a4e-default-rtdb.europe-west1.firebasedatabase.app'
    v1users = {'g-mamma': {'pA': {'name': 'Vecchio', 'icon': '🐸', 'updated': 3}, 'pB': {'name': 'Mamma', 'icon': '🦉', 'updated': 9}}}   # giocatori della v1 salvati negli account Google
    store = {'names': {'anna': 'u-anna', 'zed': 'u-zed'}, 'saves': {}, 'gifts': {},
             'players': {'u-anna': {'name': 'Anna', 'icon': '🐼', 'world': 1, 'score': 9000, 'rank': 1e10 + 9000, 'top': 6, 'updated': 1},
                         'u-zed': {'name': 'Zed', 'icon': '🦄', 'world': 2, 'score': 10, 'rank': 2e10 + 10, 'top': 9, 'updated': 1}}}
    calls = []; deny = {'saves': False, 'names': False, 'get_saves': False, 'gifts': False}   # gifts: True = le regole rifiutano, 'net' = nessuna risposta, 'lost' = la scrittura arriva ma la risposta si perde
    HDR = {'access-control-allow-origin': '*', 'access-control-allow-methods': 'GET,PUT,DELETE,PATCH,OPTIONS', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
    def fake_db(route, request):
        """Realtime Database finto con le regole della v2 (names: chi lo prende per primo; players e saves: solo il proprio uid)"""
        if request.method == 'OPTIONS': return route.fulfill(status=204, headers=HDR)
        u = urlparse(request.url); q = parse_qs(u.query); m = request.method
        path = [unquote(x) for x in u.path.strip('/').removesuffix('.json').split('/') if x]
        calls.append((m, '/'.join(path)))
        uid = q.get('auth', [''])[0].removeprefix('tok-') or None
        body = json.loads(request.post_data) if request.post_data else None
        no = lambda: route.fulfill(status=401, headers=HDR, body=json.dumps({'error': 'Permission denied'}))
        ok = lambda v: route.fulfill(status=200, headers=HDR, body=json.dumps(v))
        if path[:1] == ['users'] and len(path) == 3 and path[2] == 'players':          # dati della v1: i giocatori salvati nell'account, solo lettura e solo i propri
            return ok(v1users.get(path[1])) if m == 'GET' and uid == path[1] else no()
        if len(path) < 2 or path[0] != 'v2' or path[1] not in store: return no()
        col, key = store[path[1]], (path[2] if len(path) > 2 else None)
        if path[1] == 'gifts':                                         # regali: li legge solo il loro account, si scrivono una volta sola (un numero), non si cambiano e non si tolgono
            g = deny['gifts']
            if g == 'net': return route.abort()
            if g is True or not key or key != uid: return no()
            if m == 'GET':
                v = col.get(key)
                for sub in path[3:]: v = v.get(sub) if isinstance(v, dict) else None
                return ok(v)
            if m == 'PUT' and len(path) == 4 and isinstance(body, (int, float)) and not isinstance(body, bool) and path[3] not in col.get(key, {}):
                col.setdefault(key, {})[path[3]] = body
                return route.abort() if g == 'lost' else ok(body)
            return no()
        if m == 'GET':
            if path[1] == 'saves' and (not key or key != uid or deny['get_saves']): return no()
            if key:
                v = col.get(key)
                for sub in path[3:]: v = v.get(sub) if isinstance(v, dict) else None
                return ok(v)
            if path[1] != 'players': return no()
            rows = sorted(col.items(), key=lambda kv: kv[1].get('rank', 0)); n = int(q.get('limitToLast', ['1000'])[0])
            return ok(dict(rows[-n:]))
        if not uid or not key: return no()
        if path[1] == 'names':
            if deny['names']: return no()
            cur = col.get(key)
            if m == 'PUT' and body == uid and cur in (None, uid): col[key] = uid; return ok(uid)
            if m == 'DELETE' and cur == uid: col.pop(key); return ok(None)
            return no()
        if key != uid or (path[1] == 'saves' and deny['saves']) or len(path) > 3: return no()
        if m == 'PUT': col[key] = body; return ok(body)
        if m == 'DELETE': col.pop(key, None); return ok(None)
        return no()
    FAKE_AUTH = """(() => {
      const K = 'fakeAuth', load = () => { try { return JSON.parse(localStorage.getItem(K)) || window.__fakeSeed || null; } catch (e) { return null; } };
      const mk = d => d && { uid: d.uid, isAnonymous: !!d.anon, email: d.email || null, displayName: null, getIdToken: async () => 'tok-' + d.uid };
      const auth = { currentUser: mk(load()) }, cbs = [];
      const set = d => { localStorage.setItem(K, JSON.stringify(d)); auth.currentUser = mk(d); cbs.forEach(cb => cb(auth.currentUser)); };
      const A = {
        onAuthStateChanged: (a, cb) => { cbs.push(cb); setTimeout(() => cb(auth.currentUser), window.__fakeAuthDelay || 30); },
        signInAnonymously: async () => set({ uid: window.__fakeNextUid || 'anon-x', anon: true }),
        GoogleAuthProvider: class { static credentialFromError(e) { return e.cred || null; } },
        linkWithPopup: async u => { if (window.__fakeGoogleUid) { const e = new Error('in uso'); e.code = 'auth/credential-already-in-use'; e.cred = { uid: window.__fakeGoogleUid }; throw e; }
          u.isAnonymous = false; u.email = 'prova@gmail.com'; localStorage.setItem(K, JSON.stringify({ uid: u.uid, anon: false, email: u.email })); },
        signInWithCredential: async (a, c) => set({ uid: c.uid, anon: false, email: 'prova@gmail.com' }),
        signInWithPopup: async () => set({ uid: window.__fakeGoogleUid || 'g-1', anon: false, email: 'prova@gmail.com' })
      };
      window.semeAuth = { auth, A };
    })();"""
    oerr = []
    def online_page(seed=None, next_uid=None, v1=None, init=None):
        c = br.new_context(viewport={'width': 390, 'height': 844})
        if v1 is not None: c.add_init_script(f"try {{ localStorage.setItem('semeStelle.players.v1', {json.dumps(json.dumps(v1))}); }} catch (e) {{}}")   # il telefono ha i dati del gioco di prima
        if init: c.add_init_script(init)
        c.add_init_script(f"window.__fakeSeed = {json.dumps(seed)}; window.__fakeNextUid = {json.dumps(next_uid)};"); c.add_init_script(FAKE_AUTH)
        c.route(_re2.compile(_re2.escape(DBHOST) + '.*'), fake_db)
        px = c.new_page(); px.on('pageerror', lambda e: oerr.append(str(e))); px.goto(URL); px.wait_for_load_state('networkidle')
        return c, px
    def settle_load(px, ms=6000):
        t_end = time.time() + ms / 1000
        while time.time() < t_end:
            try:
                px.wait_for_load_state('load')
                if px.evaluate("!!window.__v2 && __v2.online.state().cloudOk"): return True
            except Exception: pass
            px.wait_for_timeout(150)
        return False
    def prof_save(px, name, icon=None):
        px.evaluate("__v2.sett.open('prof')"); px.wait_for_timeout(80)
        if icon: px.locator(f'#profBox [data-ic="{icon}"]').click(); px.wait_for_timeout(50)
        px.locator('#pfName').fill(name); px.locator('#pfSave').click(); px.wait_for_timeout(400); t_ = px.locator('#toast').inner_text()
        px.evaluate("__v2.sett.close()"); return t_
    c1, o1 = online_page(next_uid='u1'); ok1 = settle_load(o1)
    st1 = o1.evaluate("__v2.online.state()")
    o1.evaluate("__v2.set(S => { S.score = 500; S.tut = -1; })"); o1.evaluate("__v2.online.push()")
    check(ok1 and st1['uid'] == 'u1' and st1['anon'] and store['saves'].get('u1', {}).get('score') == 500 and 'u1' not in store['players'],
          f"online: accesso anonimo automatico, il salvataggio va nel cloud (v2/saves/uid); senza nome niente classifica ({st1})")
    t_taken = prof_save(o1, 'Anna'); t_ok = prof_save(o1, 'Marco', '🐼'); s1 = o1.evaluate("__v2.S()")
    check('già usato' in t_taken and store['names'].get('marco') == 'u1' and store['players'].get('u1', {}).get('name') == 'Marco' and store['players']['u1']['icon'] == '🐼'
          and store['players']['u1']['score'] == 500 and store['players']['u1']['world'] == 1 and s1.get('name') == 'Marco' and 'Ciao Marco' in t_ok,
          f'profilo: nome unico («Anna» già usato), icona; col nome si entra in classifica ({t_taken!r}, {t_ok!r})')
    prof_save(o1, 'Marco2')
    check(store['names'].get('marco2') == 'u1' and 'marco' not in store['names'] and store['players']['u1']['name'] == 'Marco2', 'cambiando nome il vecchio si libera')
    o1.locator('.tabs [data-tab="rank"]').click(); o1.wait_for_function("document.querySelectorAll('#rank .rk').length >= 3", timeout=5000)
    rk = o1.evaluate("[...document.querySelectorAll('#rank .rk')].map(r => [r.querySelector('.nm').textContent, r.querySelector('.wd').textContent, r.classList.contains('me'), !!r.querySelector('.wd .wb')])")
    check([r[0] for r in rk] == ['Zed', 'Anna', 'Marco2'] and rk[1][1].endswith('Giardino') and 'Mondo 1' not in str(rk) and all(r[3] for r in rk) and o1.evaluate("[...document.querySelectorAll('#rank .rk')].slice(1).every(r => { const i = r.querySelector('img.wb'); return i && i.complete && i.naturalWidth > 0 && i.src.includes('mondo1'); })") and rk[2][2] and not rk[0][2]
          and rk[0][1] == 'Borgo' and o1.evaluate("(() => { const i = document.querySelector('#rank .rk img.wb'); return !!i && i.complete && i.naturalWidth > 0 && i.src.includes('mondo2'); })()"),
          f'classifica generale: prima il mondo, poi i punti; il mondo col suo nome e la sua icona («Giardino»); la propria riga evidenziata ({rk})')
    o1.evaluate("__v2.sett.open('prof')"); o1.locator('#pfGoogle').click(); o1.wait_for_timeout(300); pt = o1.locator('#profBox').inner_text(); o1.evaluate("__v2.sett.close()")
    check('Progressi salvati con Google' in pt and o1.locator('#pfGoogle').count() == 0 and not o1.evaluate("__v2.online.state().anon"), 'Collega Google: stesso giocatore, ora salvato con Google')
    # un altro telefono con lo stesso account Google: partita nuova → prende il salvataggio del cloud (più punti)
    c2_, o2 = online_page(seed={'uid': 'u1', 'anon': False, 'email': 'prova@gmail.com'}); ok2 = settle_load(o2); o2.wait_for_timeout(700)
    s2 = o2.evaluate("__v2.S()"); t2 = o2.locator('#toast').inner_text()
    check(ok2 and s2['score'] == 500 and s2.get('name') == 'Marco2' and 'cloud' in t2, f'altro telefono con lo stesso account: riprende il salvataggio del cloud ({s2["score"]}, {t2!r})')
    o2.evaluate("__v2.set(S => { S.score = 800; })"); o2.evaluate("__v2.online.push()")
    check(store['saves']['u1']['score'] == 800 and store['players']['u1']['score'] == 800, 'i progressi del secondo telefono vanno nel cloud e in classifica')
    try: o1.evaluate("__v2.online.pull()")
    except Exception: pass
    settle_load(o1); s1b = o1.evaluate("__v2.S()")
    check(s1b['score'] == 800, f'tornando sul primo telefono vince il salvataggio con più punti ({s1b["score"]})')
    deny['saves'] = True; o2.evaluate("__v2.set(S => { S.coins = 777; })"); o2.evaluate("__v2.online.push()"); st_d = o2.evaluate("__v2.online.state()")
    o2.evaluate("__v2.sett.open('prof')"); line_d = o2.locator('#profLine').inner_text(); o2.evaluate("__v2.sett.close()"); deny['saves'] = False
    check('regole' in st_d['netErr'] and 'regole' in line_d, f'se il database rifiuta (regole mancanti) lo dice nel profilo ({line_d!r})')
    o2.evaluate("__v2.sett.open('prof')"); o2.locator('#reset').click(); o2.locator('#reset').click(); o2.wait_for_timeout(600); settle_load(o2); s2r = o2.evaluate("__v2.S()")
    ep_r = store['saves'].get('u1', {}).get('epoch', 0)
    check(s2r['score'] == 0 and s2r.get('name') == 'Marco2' and store['saves']['u1']['score'] == 0 and ep_r > 0 and s2r.get('epoch') == ep_r and s2r.get('cuid') == 'u1',
          f'"Ricomincia da capo": partita nuova anche nel cloud, con la data del reset; il nome resta ({s2r["score"]}, {s2r.get("name")}, {ep_r})')
    # reset forzato (1/12): il primo telefono ha ancora la partita vecchia (800 punti) e la rimanda nel cloud: non deve più vincere
    o1.evaluate("__v2.set(S => { S.coins = (S.coins || 0) + 1; })"); o1.evaluate("__v2.online.push()"); back = store['saves']['u1'].get('score')
    o2.evaluate("__v2.online.pull()"); o2.wait_for_timeout(300); o2.evaluate("__v2.online.push()"); s2k = o2.evaluate("__v2.S()")
    check(back == 800 and s2k['score'] == 0 and store['saves']['u1']['score'] == 0 and store['saves']['u1'].get('epoch') == ep_r,
          f"reset forzato: se un altro telefono rimette nel cloud la partita vecchia ({back} punti), chi ha ricominciato non la riprende e la ricopre ({s2k['score']}, cloud {store['saves']['u1']['score']})")
    o1.evaluate("__v2.online.check()"); o1.evaluate("__v2.set(S => { S.coins = (S.coins || 0) + 1; })")
    try: o1.evaluate("__v2.online.push()")
    except Exception: pass
    o1.wait_for_timeout(500); settle_load(o1); o1.wait_for_timeout(700); s1r = o1.evaluate("__v2.S()"); t1r = o1.locator('#toast').inner_text()
    check(s1r['score'] == 0 and s1r.get('epoch') == ep_r and s1r.get('name') == 'Marco2' and store['saves']['u1']['score'] == 0 and ('saves/u1/epoch' in str(calls)),
          f"reset forzato: il telefono con la partita vecchia, prima di salvare, vede il reset e passa alla partita nuova ({s1r['score']} punti, {t1r!r})")
    # il database rifiuta proprio mentre si ricomincia: il reset vale lo stesso, anche se nel cloud c'è una partita con più punti
    o1.evaluate("__v2.set(S => { S.score = 300; })"); o1.evaluate("__v2.online.push()"); cl300 = store['saves']['u1']['score']
    deny['saves'] = True
    o1.evaluate("__v2.sett.open('prof')"); o1.locator('#reset').click(); o1.locator('#reset').click(); o1.wait_for_timeout(600); settle_load(o1); o1.wait_for_timeout(400)
    s1d = o1.evaluate("__v2.S()"); still = store['saves']['u1']['score']; deny['saves'] = False
    o1.evaluate("__v2.online.push()"); ep_d = store['saves']['u1'].get('epoch', 0)
    check(cl300 == 300 and still == 300 and s1d['score'] == 0 and s1d.get('epoch', 0) > ep_r and store['saves']['u1']['score'] == 0 and ep_d == s1d.get('epoch'),
          f"reset forzato: anche se il cloud non si lascia scrivere e tiene la partita con più punti ({still}), il telefono resta sulla partita nuova e poi la ricopre ({s1d['score']}, cloud {store['saves']['u1']['score']})")
    # un telefono che ha ricominciato ma non ha ancora salvato la partita nuova lascia nel cloud solo la data: l'altro ricomincia anche lui
    o2.evaluate("__v2.set(S => { S.score = 40; })"); store['saves']['u1'] = {'data': '{}', 'score': 0, 'updated': ep_d + 5000, 'epoch': ep_d + 5000}
    try: o2.evaluate("__v2.online.pull()")
    except Exception: pass
    o2.wait_for_timeout(500); settle_load(o2); o2.wait_for_timeout(700); s2f = o2.evaluate("__v2.S()"); t2f = o2.locator('#toast').inner_text()
    check(s2f['score'] == 0 and s2f.get('epoch') == ep_d + 5000 and s2f.get('name') == 'Marco2' and 'altro dispositivo' in t2f and store['saves']['u1'].get('epoch') == ep_d + 5000,
          f"reset forzato: con nel cloud solo la data del reset, l'altro telefono ricomincia anche lui, col suo nome ({s2f['score']}, {t2f!r})")
    c1.close(); c2_.close()
    # «Resetta tutto» della barra dev (1/12 sera, l'utente: "no, esce ancora"): cancellava solo il telefono e il cloud rimetteva la partita
    DEVRESET = "document.querySelector('[data-dev=\"reset\"]').click()"
    c7, o7 = online_page(next_uid='u7'); settle_load(o7)
    o7.evaluate("__v2.set(S => { S.score = 900; S.tut = -1; })"); o7.evaluate("__v2.online.push()"); old7 = dict(store['saves']['u7'])
    o7.goto(URL + '&dev=1'); o7.wait_for_load_state('networkidle'); settle_load(o7)
    o7.evaluate(DEVRESET); o7.wait_for_timeout(600); settle_load(o7); o7.wait_for_timeout(500); s7 = o7.evaluate("__v2.S()"); t7 = o7.locator('#toast').inner_text()
    check(old7['score'] == 900 and s7['score'] == 0 and s7.get('epoch', 0) > 0 and 'cloud' not in t7 and store['saves']['u7']['score'] == 0 and store['saves']['u7'].get('epoch') == s7['epoch'],
          f"«Resetta tutto» della barra dev: reset forzato come «Ricomincia da capo», il cloud (900 punti) non rimette la partita ({s7['score']}, cloud {store['saves']['u7']['score']}, {t7!r})")
    c7.close()
    # «Resetta mondo corrente» con il cloud: i punti restano gli stessi, quindi vince il telefono (più nuovo) e il cloud prende il mondo ricominciato
    c7w, o7w = online_page(next_uid='u7w'); settle_load(o7w)
    o7w.evaluate("__v2.set(S => { S.score = 900; S.tut = -1; S.garden = { '1-0': 5, '1-1': 6 }; S.found.A6 = 1; })"); o7w.evaluate("__v2.online.push()"); old7w = json.loads(store['saves']['u7w']['data'])
    o7w.goto(URL + '&dev=1'); o7w.wait_for_load_state('networkidle'); settle_load(o7w); o7w.wait_for_timeout(1200)
    o7w.evaluate("document.querySelector('[data-dev=\"wreset\"]').click()"); o7w.wait_for_timeout(800); settle_load(o7w); o7w.wait_for_timeout(1500); s7w = o7w.evaluate("__v2.S()"); t7w = o7w.locator('#toast').inner_text()
    o7w.evaluate("__v2.online.push()"); o7w.wait_for_timeout(300); new7w = json.loads(store['saves']['u7w']['data'])
    o7w.reload(); o7w.wait_for_load_state('networkidle'); settle_load(o7w); o7w.wait_for_timeout(800); s7x = o7w.evaluate("__v2.S()"); t7x = o7w.locator('#toast').inner_text()
    check(sorted(old7w['garden']) == ['1-0', '1-1'] and s7w['garden'] == {} and s7w['score'] == 900 and 'A6' not in s7w['found'] and 'cloud' not in t7w
          and new7w['garden'] == {} and new7w['score'] == 900 and s7x['garden'] == {} and 'cloud' not in t7x,
          f"«Resetta mondo corrente» col cloud: il cloud (stessi punti, più vecchio) non rimette le missioni, e riceve il mondo ricominciato ({sorted(s7w['garden'])}, cloud {sorted(new7w['garden'])}, {t7w!r}, {t7x!r})")
    c7w.close()
    def late_page(uid, delay):                 # un dispositivo già entrato con Google, dove l'accesso arriva dopo `delay` ms dall'apertura
        c = br.new_context(viewport={'width': 390, 'height': 844})
        c.add_init_script(f"window.__fakeSeed = {json.dumps({'uid': uid, 'anon': False, 'email': 'prova@gmail.com'})}; window.__fakeAuthDelay = {delay};"); c.add_init_script(FAKE_AUTH)
        c.route(_re2.compile(_re2.escape(DBHOST) + '.*'), fake_db)
        px = c.new_page(); px.on('pageerror', lambda e: oerr.append(str(e))); px.goto(URL + '&dev=1', wait_until='domcontentloaded'); px.wait_for_function("!!window.__v2", timeout=10000)
        return c, px
    # tasto premuto appena aperta la pagina, prima che l'accesso sia pronto: si aspetta l'accesso, poi il reset vale anche nel cloud
    store['saves']['u8'] = dict(old7); c8, o8 = late_page('u8', 2500)
    o8.evaluate(DEVRESET); o8.wait_for_timeout(3500); settle_load(o8, 9000); o8.wait_for_timeout(500); s8 = o8.evaluate("__v2.S()"); t8r = o8.locator('#toast').inner_text()
    check(s8['score'] == 0 and s8.get('cuid') == 'u8' and 'cloud' not in t8r and store['saves']['u8']['score'] == 0 and store['saves']['u8'].get('epoch') == s8.get('epoch', -1),
          f"reset premuto prima che l'accesso sia pronto: aspetta l'accesso e il cloud (900 punti) non rimette la partita ({s8['score']}, cloud {store['saves']['u8']['score']}, {t8r!r})")
    c8.close()
    # l'accesso non arriva in tempo: il reset resta in sospeso e vale appena il dispositivo entra
    store['saves']['u9'] = dict(old7); c9, o9 = late_page('u9', 7000)
    o9.evaluate(DEVRESET); o9.wait_for_timeout(5200); o9.wait_for_function("!!window.__v2", timeout=8000); mid9 = o9.evaluate("__v2.S()")
    settle_load(o9, 12000); o9.wait_for_timeout(500); s9 = o9.evaluate("__v2.S()"); t9 = o9.locator('#toast').inner_text()
    check(mid9.get('rst') == 1 and not mid9.get('cuid') and mid9.get('epoch', 0) > 0 and s9['score'] == 0 and s9.get('cuid') == 'u9' and not s9.get('rst') and 'cloud' not in t9
          and store['saves']['u9']['score'] == 0 and store['saves']['u9'].get('epoch') == s9.get('epoch', -1),
          f"reset senza accesso (4 s di attesa, poi in sospeso): quando l'accesso arriva il cloud (900 punti) non rimette la partita ({s9['score']}, cloud {store['saves']['u9']['score']}, {t9!r})")
    c9.close()
    # ---------- giocatori della v1 (lancio dell'1/12): da zero, con nome e icona di prima e 100 monete + 10 cariche, una volta sola ----------
    V1P = {'list': [{'id': 'p1', 'name': 'Giulia', 'icon': '🐼', 'updated': 5}, {'id': 'p2', 'name': 'Bimbo', 'icon': '🦊', 'updated': 9}], 'current': 'p1'}
    cg, og = online_page(next_uid='u-giu', v1=V1P)
    og.wait_for_function("__v2.party()", timeout=6000); pg1 = og.locator('#party').inner_text().replace('\n', ' ')
    og.locator('#party').click(); settle_load(og); og.wait_for_timeout(700); sg1 = og.evaluate("__v2.S()")
    check('Che bello rivederti, Giulia!' in pg1 and 'Bentornato' not in pg1 and 'si riparte da capo' in pg1 and '+100' in pg1 and '+10' in pg1 and sg1['coins'] == 100 and sg1['energy'] == 110 and sg1['score'] == 0 and sg1['level'] == 1
          and sg1.get('icon') == '🐼' and sg1.get('name') == 'Giulia' and store['names'].get('giulia') == 'u-giu' and sg1['v1']['name'] == 'Giulia'
          and store['gifts'].get('u-giu', {}).get('v1') == sg1['v1']['at'] and sg1['v1'].get('on') == 'u-giu',
          f"giocatore della v1 sul suo telefono (l'ultimo usato fra i due): «Che bello rivederti», partita da zero, nome e icona di prima, +100 monete e +10 cariche ({pg1[:60]!r}, {sg1['coins']}, {sg1['energy']}, {sg1.get('name')})")
    og.reload(); og.wait_for_load_state('networkidle'); settle_load(og); og.wait_for_timeout(500); sg2 = og.evaluate("[__v2.S().coins, __v2.party()]")
    og.evaluate("__v2.set(S => { S.tut = -1; })"); og.evaluate("__v2.sett.open('prof')"); og.locator('#reset').click(); og.locator('#reset').click(); og.wait_for_timeout(600); settle_load(og); og.wait_for_timeout(500)
    sg3 = og.evaluate("__v2.S()"); pt3 = og.evaluate("__v2.party()")
    check(sg2 == [100, False] and sg3['coins'] == 0 and sg3['energy'] == 100 and not pt3 and sg3.get('name') == 'Giulia' and sg3.get('v1', {}).get('name') == 'Giulia',
          f"il regalo si dà una volta sola: non torna riaprendo il gioco né ricominciando da capo ({sg2}, {sg3['coins']}, {sg3['energy']})")
    # il salvataggio perde il segno del regalo (sostituito, ripreso da una copia): nel cloud è scritto, non si dà di nuovo
    mk_g = store['gifts']['u-giu']['v1']
    og.evaluate("__v2.set(S => { delete S.v1; S.tut = -1; })"); og.wait_for_timeout(500); og.reload(); og.wait_for_load_state('networkidle'); settle_load(og); og.wait_for_timeout(900)
    sg4 = og.evaluate("__v2.S()"); pt4 = og.evaluate("__v2.party()")
    check(not pt4 and sg4['coins'] == 0 and sg4['energy'] == 100 and (sg4.get('v1') or {}).get('at') == mk_g and store['gifts']['u-giu']['v1'] == mk_g,
          f"il salvataggio perde il segno del regalo: il cloud dice che è già stato dato, niente secondo regalo ({sg4['coins']}, {sg4['energy']}, segno ripreso dal cloud: {(sg4.get('v1') or {}).get('at') == mk_g})")
    cg.close()
    V1 = lambda name, icon='🐢': {'list': [{'id': 'p1', 'name': name, 'icon': icon, 'updated': 5}], 'current': 'p1'}
    gcalls = lambda u: sum(1 for m_, p_ in calls if p_.startswith('v2/gifts/' + u))
    # nessuna risposta dal cloud: il regalo non si dà; quando il collegamento torna, al giro dopo arriva
    deny['gifts'] = 'net'
    cn1, on1 = online_page(next_uid='u-g2', v1=V1('Carla')); settle_load(on1); on1.wait_for_timeout(1200)
    sn1 = on1.evaluate("__v2.S()"); pn1 = on1.evaluate("__v2.party()")
    on1.evaluate("__v2.online.tick()"); on1.wait_for_timeout(800); sn2 = on1.evaluate("__v2.S()"); pn2 = on1.evaluate("__v2.party()")
    check(not pn1 and not pn2 and sn1['coins'] == 0 and sn2['coins'] == 0 and sn2['energy'] == 100 and not sn2.get('v1') and 'u-g2' not in store['gifts'] and gcalls('u-g2') >= 2,
          f"regalo della v1 senza risposta dal cloud: non si dà, né all'avvio né al controllo dopo ({sn2['coins']}, {sn2['energy']}, richieste {gcalls('u-g2')})")
    deny['gifts'] = False
    on1.evaluate("__v2.online.tick()"); on1.wait_for_function("__v2.party()", timeout=6000); tn3 = on1.locator('#party').inner_text().replace('\n', ' ')
    on1.locator('#party').click(); on1.wait_for_timeout(900); sn3 = on1.evaluate("__v2.S()")
    on1.evaluate("__v2.online.tick()"); on1.wait_for_timeout(700); sn4 = on1.evaluate("__v2.S()")
    check('Che bello rivederti, Carla!' in tn3 and sn3['coins'] == 100 and sn3['energy'] == 110 and store['gifts'].get('u-g2', {}).get('v1') == sn3['v1']['at'] and sn4['coins'] == 100 and sn4.get('name') == 'Carla' and not on1.evaluate("__v2.party()"),
          f"quando il cloud risponde il regalo arriva, una volta, ed è scritto online ({sn3['coins']}, {sn3['energy']}, {sn4.get('name')})")
    cn1.close()
    # il database rifiuta (regole non ancora pubblicate): niente regalo e non si insiste finché il gioco resta aperto; alla riapertura, con le regole, arriva
    deny['gifts'] = True
    cr3, or3 = online_page(next_uid='u-g3', v1=V1('Dino')); settle_load(or3); or3.wait_for_timeout(1200); n3a = gcalls('u-g3')
    or3.evaluate("__v2.online.tick()"); or3.wait_for_timeout(700); n3b = gcalls('u-g3'); sr3 = or3.evaluate("__v2.S()"); pr3 = or3.evaluate("__v2.party()")
    deny['gifts'] = False
    or3.reload(); or3.wait_for_load_state('networkidle'); or3.wait_for_function("__v2.party()", timeout=8000); or3.locator('#party').click(); or3.wait_for_timeout(800); sr3b = or3.evaluate("__v2.S()")
    check(n3a == 1 and n3b == 1 and not pr3 and sr3['coins'] == 0 and not sr3.get('v1') and sr3b['coins'] == 100 and sr3b['energy'] == 110 and store['gifts'].get('u-g3', {}).get('v1') == sr3b['v1']['at'],
          f"il database rifiuta il regalo (regole): non si dà e si chiede una volta sola ({n3a}, {n3b}); riaprendo con le regole a posto arriva ({sr3b['coins']})")
    cr3.close()
    # la scrittura arriva al cloud ma la risposta si perde: non si dà subito; al giro dopo il cloud ha proprio quella richiesta e il regalo arriva, una volta
    deny['gifts'] = 'lost'
    cl4, ol4 = online_page(next_uid='u-g4', v1=V1('Elsa')); settle_load(ol4); ol4.wait_for_timeout(1200)
    sl1 = ol4.evaluate("__v2.S()"); pl1 = ol4.evaluate("__v2.party()"); mk4 = store['gifts'].get('u-g4', {}).get('v1')
    deny['gifts'] = False
    ol4.evaluate("__v2.online.tick()"); ol4.wait_for_function("__v2.party()", timeout=6000); ol4.locator('#party').click(); ol4.wait_for_timeout(800); sl2 = ol4.evaluate("__v2.S()")
    ol4.evaluate("__v2.online.tick()"); ol4.wait_for_timeout(700); sl3 = ol4.evaluate("__v2.S()")
    check(not pl1 and sl1['coins'] == 0 and not sl1.get('v1') and mk4 and sl2['coins'] == 100 and sl2['energy'] == 110 and sl2['v1']['at'] == mk4 and sl3['coins'] == 100 and store['gifts']['u-g4']['v1'] == mk4 and not ol4.evaluate("__v2.party()"),
          f"scrittura arrivata e risposta persa: niente regalo subito ({sl1['coins']}), poi il cloud conferma quella richiesta e arriva una volta sola ({sl2['coins']} → {sl3['coins']})")
    cl4.close()
    # nel cloud il regalo risulta già dato a questo account (da un altro telefono): niente regalo, restano nome e icona di prima
    store['gifts']['u-g5'] = {'v1': 12345}
    c5g, o5g = online_page(next_uid='u-g5', v1=V1('Furio', '🦉')); settle_load(o5g); o5g.wait_for_timeout(1500); s5g = o5g.evaluate("__v2.S()"); p5g = o5g.evaluate("__v2.party()")
    check(not p5g and s5g['coins'] == 0 and s5g['energy'] == 100 and (s5g.get('v1') or {}).get('at') == 12345 and s5g.get('name') == 'Furio' and s5g.get('icon') == '🦉' and store['gifts']['u-g5']['v1'] == 12345,
          f"regalo già scritto nel cloud per questo account: non si dà di nuovo, il nome e l'icona di prima sì ({s5g['coins']}, {s5g.get('name')}, {s5g.get('icon')})")
    c5g.close()
    # chi l'ha avuto prima del 2/12 (lo decideva il telefono): alla prima occasione viene scritto nel cloud, senza altro regalo
    c6g, o6g = online_page(next_uid='u-g6'); settle_load(o6g); o6g.evaluate("__v2.set(S => { S.v1 = { at: 777, name: 'Gina' }; S.coins = 100; S.tut = -1; })"); o6g.wait_for_timeout(400)
    o6g.reload(); o6g.wait_for_load_state('networkidle'); settle_load(o6g); o6g.wait_for_timeout(1000); s6g = o6g.evaluate("__v2.S()"); p6g = o6g.evaluate("__v2.party()")
    check(not p6g and s6g['coins'] == 100 and store['gifts'].get('u-g6', {}).get('v1') == 777 and s6g['v1'].get('on') == 'u-g6',
          f"regalo avuto prima del 2/12: scritto nel cloud alla prima apertura, senza altro regalo ({s6g['coins']}, cloud {store['gifts'].get('u-g6')})")
    c6g.close()
    c7g, o7g = online_page(next_uid='u-g7', v1=V1('Ida'), init="try { if (!localStorage.getItem('semeV2.save.v1')) localStorage.setItem('semeV2.save.v1', JSON.stringify({ at: 888, name: 'Ida' })); } catch (e) {}")
    settle_load(o7g); o7g.wait_for_timeout(1500); s7g = o7g.evaluate("__v2.S()"); p7g = o7g.evaluate("__v2.party()")
    check(not p7g and s7g['coins'] == 0 and store['gifts'].get('u-g7', {}).get('v1') == 888 and (s7g.get('v1') or {}).get('at') == 888,
          f"segno lasciato sul telefono dalla versione del 2/12 mattina: vale come regalo già avuto e finisce nel cloud ({s7g['coins']}, cloud {store['gifts'].get('u-g7')})")
    c7g.close()
    cm, om = online_page(seed={'uid': 'g-mamma', 'anon': False, 'email': 'mamma@gmail.com'})
    om.wait_for_function("__v2.party()", timeout=8000); pm1 = om.locator('#party').inner_text().replace('\n', ' ')
    om.locator('#party').click(); settle_load(om); om.wait_for_timeout(700); sm = om.evaluate("__v2.S()")
    check('Che bello rivederti, Mamma!' in pm1 and sm['coins'] == 100 and sm['energy'] == 110 and sm.get('icon') == '🦉' and sm.get('name') == 'Mamma' and store['names'].get('mamma') == 'g-mamma',
          f"telefono nuovo, accesso con Google: il giocatore della v1 si ritrova dal suo account (il più recente), con nome, icona e regalo ({pm1[:40]!r}, {sm.get('name')}, {sm['coins']})")
    cm.close()
    ca, oa = online_page(next_uid='u-anna2', v1={'list': [{'id': 'q1', 'name': 'Anna', 'icon': '🦋', 'updated': 1}, {'id': 'q2', 'name': 'Giocatore', 'icon': '🐢', 'provisional': True, 'updated': 2}], 'current': 'q1'})
    oa.wait_for_function("__v2.party()", timeout=6000); oa.locator('#party').click(); settle_load(oa); oa.wait_for_timeout(700); sa = oa.evaluate("__v2.S()")
    check(sa['coins'] == 100 and sa['energy'] == 110 and sa.get('icon') == '🦋' and not sa.get('name') and sa.get('nameAgain') == 'Anna' and store['names'].get('anna') == 'u-anna',
          f"nome della v1 già preso da un altro nella v2: regalo e icona sì, il nome resta da scegliere ({sa.get('name')!r}, {sa.get('nameAgain')!r})")
    ca.close()
    # anonimo con nome che collega un account Google già esistente: il nome passa al nuovo account
    c3, o3 = online_page(next_uid='u3'); settle_load(o3); o3.evaluate("__v2.set(S => { S.score = 50; S.tut = -1; })"); prof_save(o3, 'Luca')
    o3.evaluate("window.__fakeGoogleUid = 'g-new'"); o3.evaluate("__v2.sett.open('prof')"); o3.locator('#pfGoogle').click(); o3.wait_for_timeout(1500)
    s3 = o3.evaluate("__v2.S()")
    check(store['names'].get('luca') == 'g-new' and 'u3' not in store['players'] and store['players'].get('g-new', {}).get('name') == 'Luca' and s3.get('name') == 'Luca'
          and store['saves'].get('g-new', {}).get('score') == 50, f"Google già usato altrove: si entra in quell'account, nome e progressi passano ({s3.get('name')})")
    c3.close()
    # ---------- la riga della classifica non dipende dal salvataggio (1/12 sera, l'utente: "nella classifica non vedo giulia, mentre lei
    # vede me": nel database c'era il suo nome ma non la sua riga) ----------
    deny['get_saves'] = True                                           # il cloud non si riesce a leggere: niente salvataggio online…
    c5, o5 = online_page(next_uid='u5'); o5.wait_for_function("!!window.__v2", timeout=10000); o5.wait_for_timeout(600)
    o5.evaluate("__v2.set(S => { S.score = 70; S.tut = -1; })"); t5 = prof_save(o5, 'Rita', '🦉'); o5.wait_for_timeout(300)
    st5 = o5.evaluate("__v2.online.state()")
    check(not st5['cloudOk'] and 'u5' not in store['saves'] and store['names'].get('rita') == 'u5' and store['players'].get('u5', {}).get('name') == 'Rita' and store['players']['u5']['score'] == 70 and 'Ciao Rita' in t5,
          f"…ma chi sceglie il nome entra lo stesso in classifica: la riga parte per conto suo (cloud letto: {st5['cloudOk']}, riga: {store['players'].get('u5')})")
    o5.evaluate("__v2.set(S => { S.score = 90; })"); o5.evaluate("__v2.online.tick()"); o5.wait_for_timeout(400)
    check(store['players']['u5']['score'] == 90 and 'u5' not in store['saves'], "e la riga si aggiorna anche dopo, col controllo di ogni mezzo minuto")
    deny['get_saves'] = False
    store['players'].pop('u5')                                         # sul server la riga non c'è (come è successo a Giulia), ma il telefono crede di averla mandata
    o5.locator('.tabs [data-tab="rank"]').click(); o5.wait_for_timeout(900)
    rk5 = o5.evaluate("[...document.querySelectorAll('#rank .rk')].map(r => r.querySelector('.nm').textContent)")
    check(store['players'].get('u5', {}).get('name') == 'Rita' and 'Rita' in rk5, f"aprendo la classifica il gioco si accorge che la propria riga sul server manca e la rimanda ({rk5})")
    c5.close()
    c6, o6 = online_page(next_uid='u6'); settle_load(o6); o6.wait_for_timeout(300)
    rk6 = o6.evaluate("(async () => { __v2.tab('rank'); await new Promise(r => setTimeout(r, 700)); return [...document.querySelectorAll('#rank .rk')].map(r => r.querySelector('.nm').textContent); })()")
    check('Rita' in rk6, f"e un altro telefono adesso la vede ({rk6})")
    c6.close()
    # giocatore della v1 senza rete per i nomi all'avvio: il nome di prima si riprova da solo, senza riaprire il gioco
    deny['names'] = True
    c7, o7 = online_page(next_uid='u7', v1={'list': [{'id': 'p1', 'name': 'Nonna', 'icon': '🐢', 'updated': 5}], 'current': 'p1'}); settle_load(o7); o7.wait_for_timeout(500)
    o7.wait_for_function("__v2.party()", timeout=8000); o7.evaluate("__v2.act.closeParty()"); s7a = o7.evaluate("__v2.S()")
    deny['names'] = False
    for _ in range(12):                                               # il controllo di ogni mezzo minuto, finché il primo tentativo è finito e il nome è preso
        o7.evaluate("__v2.online.tick()"); o7.wait_for_timeout(400)
        if o7.evaluate("__v2.S().name"): break
    o7.wait_for_timeout(300); s7b = o7.evaluate("__v2.S()")
    check(not s7a.get('name') and s7a.get('nameAgain') == 'Nonna' and s7b.get('name') == 'Nonna' and store['names'].get('nonna') == 'u7' and store['players'].get('u7', {}).get('name') == 'Nonna',
          f"nome della v1 non preso all'avvio (database che rifiuta): si riprova da solo e poi nome e riga ci sono ({s7a.get('name')!r} → {s7b.get('name')!r})")
    c7.close()
    # il salvataggio ripreso dal cloud non ha il nome (salvato prima di sceglierlo): il nome di questo telefono, registrato all'account, resta
    c8, o8 = online_page(next_uid='u21'); settle_load(o8); o8.evaluate("__v2.set(S => { S.score = 40; S.tut = -1; })"); prof_save(o8, 'Pino'); o8.wait_for_timeout(300)
    d8 = json.loads(store['saves']['u21']['data']); d8.pop('name', None); d8.pop('nameKey', None); d8['score'] = 5000; d8['updated'] = d8.get('updated', 0) + 5000
    store['saves']['u21'] = {'data': json.dumps(d8), 'score': 5000, 'updated': d8['updated'], 'epoch': store['saves']['u21'].get('epoch', 0)}
    try: o8.evaluate("__v2.online.pull()")
    except Exception: pass
    settle_load(o8); o8.wait_for_timeout(400); s8 = o8.evaluate("__v2.S()")
    check(s8['score'] == 5000 and s8.get('name') == 'Pino' and s8.get('nameKey') == 'pino' and store['names'].get('pino') == 'u21' and store['players'].get('u21', {}).get('score') == 5000,
          f"salvataggio ripreso dal cloud senza nome: il nome del telefono resta e la riga in classifica si aggiorna ({s8.get('name')}, {s8['score']})")
    c8.close()
    v1calls = [(m_, p_) for m_, p_ in calls if not p_.startswith('v2/')]
    check(all(m_ == 'GET' and p_.startswith('users/') and p_.endswith('/players') for m_, p_ in v1calls) and len(calls) > 10 and not oerr,
          f"online: si scrive solo sotto v2/; dei dati della v1 si leggono soltanto i giocatori del proprio account ({len(v1calls)} letture su {len(calls)} richieste), nessun errore {oerr[:2]}")
    br.close()

# dall'1/12/2026 il gioco pubblicato è la v2: nella radice del sito restano solo i file dell'indirizzo principale (niente più gioco di prima)
root_files = sorted(f for f in os.listdir(REPO) if not f.startswith('.') and f not in ('v2', 'v3'))   # v3: la prova del tabellone «a caduta» (3/12, pagina a parte, altra sessione)
check(root_files == sorted(['README.md', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'index.html', 'manifest.webmanifest', 'sw.js', 'version.json'])
      and 'seme-stelle-v2a' in open(os.path.join(REPO, 'sw.js')).read() and "location.replace('v2/'" in open(os.path.join(REPO, 'index.html')).read(),
      f"nella radice del sito solo i file dell'indirizzo principale: la pagina che porta al gioco, il service worker nuovo, manifest, versione e icone ({root_files})")
httpd.shutdown()
print('\nRISULTATO:', 'TUTTO OK' if not fails else f'{len(fails)} problemi')
sys.exit(1 if fails else 0)
