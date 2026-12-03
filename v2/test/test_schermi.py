"""Il gioco a misura di ogni schermo. Uso: python3 v2/test/test_schermi.py [cartella_screenshot]
Apre il gioco su un telefono finto per ogni iPhone e iPad dal 2016 in poi (misure vere della pagina: come app sulla schermata Home,
dentro Safari con le barre, iPad in piedi e sdraiati) e controlla che Home e tabellone si vedano interi: niente tagliato, niente sotto
le schede o sotto il titolo, niente scorrimento, caselle quadrate e abbastanza grandi per il dito. Poi: tocchi veri con la pagina
rimpicciolita, telefono girato, barre di Safari, tastiera, caratteri diversi, browser che non ascolta il tag, computer, e un controllo
che nel codice non ci sia niente che gli iPhone di quegli anni (da iOS 15) non capiscono.
Limite: il motore è Chromium con le misure degli iPhone, non Safari vero."""
import sys, os, re, threading, tempfile, functools, http.server, socketserver
from playwright.sync_api import sync_playwright

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
os.makedirs(SHOTS, exist_ok=True)
fails = []
def check(ok, msg):
    print(('OK   ' if ok else 'FAIL ') + msg)
    if not ok: fails.append(msg)

# nome, larghezza e altezza della pagina (unità del dispositivo), margine di sicurezza sopra e sotto, casella minima (punti veri)
DEV = [
  ('iPhone SE 1 (2016) app',             320, 548, 0, 0, 44),
  ('iPhone SE 1 (2016) Safari',          320, 460, 0, 0, 30),      # 4 pollici con le barre del browser: l'unico dove le caselle scendono sotto i 44
  ('iPhone 6s/7/8/SE2/SE3 app',          375, 647, 0, 0, 44),
  ('iPhone 6s/7/8/SE2/SE3 Safari',       375, 553, 0, 0, 44),
  ('iPhone 7/8 Plus app',                414, 716, 0, 0, 44),
  ('iPhone 7/8 Plus Safari',             414, 622, 0, 0, 44),
  ('iPhone X/XS/11 Pro app',             375, 768, 0, 34, 44),
  ('iPhone X/XS/11 Pro Safari',          375, 635, 0, 0, 44),
  ('iPhone XR/11/XS Max app',            414, 848, 0, 34, 44),
  ('iPhone XR/11 Safari',                414, 719, 0, 0, 44),
  ('iPhone 12/13 mini app',              375, 762, 0, 34, 44),
  ('iPhone 12/13 mini Safari',           375, 629, 0, 0, 44),
  ('iPhone 12/13/14/16e app',            390, 797, 0, 34, 44),
  ('iPhone 12/13/14 Safari',             390, 664, 0, 0, 44),
  ('iPhone 12/13 Pro Max, 14 Plus app',  428, 879, 0, 34, 44),
  ('iPhone 14 Plus Safari',              428, 746, 0, 0, 44),
  ('iPhone 14 Pro/15/16 app',            393, 798, 0, 34, 44),
  ('iPhone 15/16 Safari',                393, 659, 0, 0, 44),
  ('iPhone 15 Plus/16 Plus app',         430, 878, 0, 34, 44),
  ('iPhone 16 Plus Safari',              430, 739, 0, 0, 44),
  ('iPhone 16 Pro/17 app',               402, 812, 0, 34, 44),
  ('iPhone 16 Pro/17 app (ora a 54)',    402, 820, 0, 34, 44),
  ('iPhone 16 Pro/17 Safari',            402, 680, 0, 0, 44),
  ('iPhone 16/17 Pro Max app',           440, 894, 0, 34, 44),
  ('iPhone 17 Pro Max Safari',           440, 762, 0, 0, 44),
  ('iPhone Air app',                     420, 844, 0, 34, 44),
  ('iPhone con zoom dello schermo app',  320, 646, 0, 34, 44),
  ('iPhone 14 a tutto schermo (sotto la tacca)', 390, 844, 47, 34, 44),
  ('iPad 9,7"/mini 4-5 app',             768, 1004, 0, 0, 44),
  ('iPad 9,7" Safari',                   768, 954, 0, 0, 44),
  ('iPad 9,7" sdraiato Safari',          1024, 698, 0, 0, 44),
  ('iPad 10,2" Safari',                  810, 1010, 0, 0, 44),
  ('iPad 10,2" sdraiato app',            1080, 790, 0, 0, 44),
  ('iPad mini 6/7 Safari',               744, 1059, 0, 20, 44),
  ('iPad mini 6/7 sdraiato Safari',      1133, 670, 0, 20, 44),
  ('iPad Air/Pro 11" app',               834, 1170, 0, 20, 44),
  ('iPad Air 10,9" Safari',              820, 1106, 0, 20, 44),
  ('iPad Pro 11" sdraiato Safari',       1194, 760, 0, 20, 44),
  ('iPad Pro 12,9" Safari',              1024, 1292, 0, 20, 44),
  ('iPad Pro 12,9" sdraiato app',        1366, 1000, 0, 20, 44),
  ('iPad Pro 13" (M4) app',              1032, 1352, 0, 20, 44),
  ('iPad in finestra stretta (metà schermo)', 507, 1000, 0, 20, 44),
]
MONDI2 = {'iPhone 6s/7/8/SE2/SE3 Safari', 'iPhone 16 Pro/17 app', 'iPad 9,7" sdraiato Safari', 'iPhone SE 1 (2016) app'}      # qui anche con 2 mondi aperti (pulsanti dei mondi sopra la mappa)
TOCCHI = {'iPhone SE 1 (2016) app', 'iPhone 6s/7/8/SE2/SE3 Safari', 'iPhone 16 Pro/17 app', 'iPad Pro 13" (M4) app', 'iPad 9,7" sdraiato Safari'}
FOTO = {'iPhone SE 1 (2016) app', 'iPhone 6s/7/8/SE2/SE3 app', 'iPhone 16 Pro/17 app', 'iPhone 16 Pro/17 Safari', 'iPad 9,7" Safari', 'iPad 9,7" sdraiato Safari', 'iPad Pro 13" (M4) app'}

root = tempfile.mkdtemp(); os.symlink(REPO, os.path.join(root, 'mergetest'))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.ThreadingTCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=root)); httpd.daemon_threads = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{httpd.server_address[1]}/mergetest/v2/index.html?debug=1"

R = "const q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)], R = e => { if (!e) return null; const b = e.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height }; };"
BASE = "W: innerWidth, H: innerHeight, s: VIEW.s, on: VIEW.on, vw: VIEW.w, n: VIEW.n || 0, F: VIEW.F, ins: VIEW.ins ? VIEW.ins() : [0, 0], sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight, bar: R(q('#bar')), tabs: R(q('.tabs')), tabBtns: qa('.tabs button').map(R), cnts: qa('#bar .cnt, #gear').map(R)"
HOME = "() => { " + R + " const gs = q('#gscroll'); return { " + BASE + """, head: R(q('.ghead')), worlds: R(q('.gworlds')), wbtn: qa('.gworlds .gw').map(R), scene: R(q('#gcol .scene')), gscroll: [gs.scrollHeight, gs.clientHeight],
  panel: R(q('#gpanel')), play: R(q('#gpanel [data-play]')), tks: qa('#gpanel .tk').map(R), needs: qa('#gcol .need').map(R), hits: qa('#gcol .hit').length,
  img: qa('#gcol img.sc').map(i => i.naturalWidth), blur: !!q('.gblur') && getComputedStyle(q('.gblur')).display !== 'none' }; }"""
GAME = "() => { " + R + " return { " + BASE + """, goal: R(q('#goal')), track: R(q('#goal .lvtrack')), gtk: qa('#goal .tk').map(R), board: R(q('#boardWrap')), grid: R(q('#board')), cells: qa('#board .cell').map(R),
  crust: R(q('#crust')), bottom: R(q('#game .bottom')), energy: R(q('#energy')), gen: R(q('#gen')), mg: R(q('#mgBtn')), phase: R(q('#phase')), pws: qa('#bar .pw').map(R),
  bwMax: parseFloat(q('#boardWrap').style.getPropertyValue('--bwMax')) || 0 }; }"""
E = 0.75                                                  # tolleranza (frazioni di unità)

def inside(a, W, H=None):
    return a['l'] >= -E and a['r'] <= W + E and (H is None or (a['t'] >= -E and a['b'] <= H + E))

def home_checks(tag, h, two):
    W, H = h['W'], h['H']; bad = []
    def c(ok, what):
        if not ok: bad.append(what)
    c(h['sw'] <= W + 1 and h['sh'] <= H + 1, f"la pagina scorre ({h['sw']}×{h['sh']} su {W}×{H})")
    c(h['bar']['t'] >= -E and all(inside(x, W, H) for x in h['cnts']), 'contatori o ingranaggio fuori schermo')
    c(h['head']['t'] >= h['bar']['b'] - E and inside(h['head'], W), 'titolo sotto la barra o fuori schermo')
    top = h['head']['b']
    if two:
        c(h['worlds'] is not None and len(h['wbtn']) == 2, 'mancano i pulsanti dei mondi')
        if h['worlds']: c(h['worlds']['t'] >= top - E and inside(h['worlds'], W), 'pulsanti dei mondi sopra il titolo'); top = h['worlds']['b']
    sc = h['scene']
    c(sc['t'] >= top + 2, f"la mappa finisce sotto il titolo ({sc['t']:.1f} < {top:.1f})")
    c(sc['b'] <= h['panel']['t'] - 2, f"la mappa finisce sotto il pannello ({sc['b']:.1f} > {h['panel']['t']:.1f})")
    c(sc['l'] >= -E and sc['r'] <= W + E, 'la mappa esce ai lati')
    c(h['gscroll'][0] <= h['gscroll'][1] + 1, f"la mappa non sta tutta nello spazio (scorre {h['gscroll']})")
    c(abs(sc['h'] / sc['w'] - 1.5) < 0.02, f"mappa deformata ({sc['w']:.0f}×{sc['h']:.0f})")
    c(sc['w'] >= 239 and sc['w'] * h['s'] >= 150, f"mappa troppo piccola ({sc['w']:.0f} unità, {sc['w'] * h['s']:.0f} punti veri)")
    c(all(n > 0 for n in h['img']) and len(h['img']) >= 1, 'disegno della mappa non caricato')
    c(len(h['needs']) == 3 and all(n['l'] >= sc['l'] - E and n['r'] <= sc['r'] + E and n['t'] >= sc['t'] - E and n['b'] <= sc['b'] + 8 for n in h['needs']), 'fumetti delle missioni fuori dalla mappa')
    c(h['panel']['b'] <= h['tabs']['t'] - 2 and inside(h['panel'], W), 'pannello delle missioni sotto le schede o fuori schermo')
    c(inside(h['play'], W) and h['play']['b'] <= h['panel']['b'] + E and len(h['tks']) == 3 and all(t['l'] >= h['panel']['l'] - E and t['r'] <= h['panel']['r'] + E for t in h['tks']), '«Gioca» o le 3 missioni fuori dal pannello')
    c(abs(h['tabs']['b'] - H) <= 1.5 and len(h['tabBtns']) == 5 and all(inside(x, W) and x['b'] <= H - h['ins'][1] + 1.5 for x in h['tabBtns']), 'schede in basso fuori posto (o sopra la barra di casa)')
    check(not bad, f"{tag} · Home: mappa intera fra titolo e pannello ({sc['w'] * h['s']:.0f}×{sc['h'] * h['s']:.0f} punti veri, {sc['w'] / W * 100:.0f}% della larghezza)" + ('; ' + '; '.join(bad) if bad else ''))

def game_checks(tag, g, mincell, full=True):
    W, H = g['W'], g['H']; bad = []
    def c(ok, what):
        if not ok: bad.append(what)
    c(g['sw'] <= W + 1 and g['sh'] <= H + 1, f"la pagina scorre ({g['sw']}×{g['sh']} su {W}×{H})")
    c(all(inside(x, W, H) for x in g['cnts'] + g['pws']) and len(g['pws']) == 3 and all(x['b'] <= g['bar']['b'] + E for x in g['pws']), 'contatori, poteri o ingranaggio fuori dalla barra')
    c(g['goal']['t'] >= g['bar']['b'] - E, 'missioni sotto la barra in alto')
    c(g['board']['t'] >= g['goal']['b'] - E, 'tabellone sopra le missioni')
    c(g['bottom']['t'] >= g['board']['b'] - E, 'pulsante sopra il tabellone')
    c(g['mg']['t'] >= g['gen']['b'] - 1.5, 'minigioco sopra il pulsante')
    c(max(g['mg']['b'], g['bottom']['b'], g['energy']['b'], g['phase']['b']) <= g['tabs']['t'] - 1, f"la parte bassa finisce sotto le schede ({max(g['mg']['b'], g['bottom']['b']):.1f} > {g['tabs']['t']:.1f})")
    c(all(inside(g[k], W) for k in ['goal', 'board', 'bottom', 'energy', 'gen', 'mg', 'phase']), 'qualcosa esce ai lati')
    c(len(g['gtk']) == 3 and all(t['l'] >= g['goal']['l'] - E and t['r'] <= g['goal']['r'] + E and t['b'] <= g['goal']['b'] + E for t in g['gtk']), 'le 3 missioni escono dalla loro barra')
    cl = g['cells']
    c(len(cl) == 30 and all(abs(x['w'] - x['h']) < 0.8 for x in cl), 'caselle non quadrate')
    c(all(x['l'] >= g['grid']['l'] - E and x['r'] <= g['grid']['r'] + E and x['t'] >= g['grid']['t'] - E and x['b'] <= g['grid']['b'] + E for x in cl), 'caselle fuori dal tabellone')
    pt = cl[0]['w'] * g['s'] if cl else 0
    c(pt >= mincell, f"caselle troppo piccole ({pt:.1f} punti veri, minimo {mincell})")
    c(abs((g['board']['l'] + g['board']['r']) / 2 - W / 2) < 1.5, 'tabellone non al centro')
    c(g['crust'] and abs(g['crust']['w'] - g['grid']['w']) < 3, 'il cespuglio non copre il tabellone')
    if full: c(g['board']['w'] >= (g['goal']['w']) * 5 / 6 - 1.5, f"tabellone più stretto del normale ({g['board']['w']:.0f} su {g['goal']['w'] * 5 / 6:.0f})")
    c(abs(g['tabs']['b'] - H) <= 1.5 and all(inside(x, W) and x['b'] <= H - g['ins'][1] + 1.5 for x in g['tabBtns']), 'schede in basso fuori posto')
    check(not bad, f"{tag} · Gioco: tutto visibile, caselle da {pt:.0f} punti veri, {g['tabs']['t'] - max(g['mg']['b'], g['bottom']['b']):.0f} unità libere sopra le schede" + ('; ' + '; '.join(bad) if bad else ''))
    return pt

def touch(cdp, x, y):
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]}); cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
def touch_drag(cdp, a, b):
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': a[0], 'y': a[1]}]})
    for k in range(1, 7): cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': a[0] + (b[0] - a[0]) * k / 6, 'y': a[1] + (b[1] - a[1]) * k / 6}]})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
CEN = "(sel => { const r = document.querySelector(sel).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })"
FREE = "(() => { const S = __v2.S(), K = __v2.K, o = []; for (let i = 0; i < K.SIZE; i++) if (S.tile[i] === K.T_NONE && S.grid[i] >= 0) o.push([i, S.grid[i]]); return o; })()"

def phone(br, W, H, t=0, b=0, mobile=True, touchy=True, extra_css=None):
    ctx = br.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2, is_mobile=mobile, has_touch=touchy)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: m.type == 'error' and 'net::' not in m.text and 'Failed to load resource' not in m.text and errs.append(m.text))
    cdp = ctx.new_cdp_session(pg)
    if t or b: cdp.send('Emulation.setSafeAreaInsetsOverride', {'insets': {'top': t, 'bottom': b}})
    if extra_css:
        def fix(route):
            r = route.fetch(); route.fulfill(response=r, body=r.text().replace('</style>', extra_css + '\n</style>', 1))
        pg.route(re.compile(r'/v2/index\.html'), fix)
    return ctx, pg, cdp, errs
def start(pg, url=URL, skip=True):
    pg.goto(url); pg.wait_for_function("!!window.__v2", timeout=15000); pg.wait_for_timeout(350)
    if skip: pg.evaluate("document.getElementById('tutSkip').click()"); pg.wait_for_timeout(80)
def fname(n): return re.sub(r'[^A-Za-z0-9]+', '_', n).strip('_')

with sync_playwright() as pw:
    br = pw.chromium.launch()

    # ---------- 1. tutti gli schermi ----------
    scales = {}
    for name, W, H, t, b, mincell in DEV:
        ctx, pg, cdp, errs = phone(br, W, H, t, b)
        start(pg)
        h = pg.evaluate(HOME)
        home_checks(name, h, False)
        if name in FOTO: pg.screenshot(path=os.path.join(SHOTS, f'schermi_{fname(name)}_home.png'))
        pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(350)
        g = pg.evaluate(GAME)
        game_checks(name, g, mincell, full=mincell >= 44)
        if name in FOTO: pg.screenshot(path=os.path.join(SHOTS, f'schermi_{fname(name)}_gioco.png'))
        scales[name] = g['s']
        check(g['on'] and abs(g['W'] - g['vw']) < 1.5 and 0.59 <= g['s'] <= 1.61, f"{name} · pagina larga {g['W']} unità su uno schermo da {W}: tutto al {g['s'] * 100:.0f}%")
        if name in MONDI2:
            pg.evaluate("__v2.set(S => { S.maxWorld = 2; })"); pg.evaluate("__v2.tab('garden')"); pg.wait_for_timeout(250)
            home_checks(name + ' (2 mondi)', pg.evaluate(HOME), True)
            if name in FOTO: pg.screenshot(path=os.path.join(SHOTS, f'schermi_{fname(name)}_home_2mondi.png'))
            pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(200)
        if name in TOCCHI:
            n0 = pg.evaluate("__v2.S().grid.filter(x => x >= 0).length")
            gx, gy = pg.evaluate(CEN + "('#gen')")
            pg.evaluate("__v2.rw.rnd(() => .5)")                      # niente premio del 4% in questi 2 tocchi (a caso faceva fallire la prova)
            touch(cdp, gx, gy); pg.wait_for_timeout(250); touch(cdp, gx, gy); pg.wait_for_timeout(900)
            pg.evaluate("__v2.rw.rnd(null)")
            fr = pg.evaluate(FREE); n1 = pg.evaluate("__v2.S().grid.filter(x => x >= 0).length")
            pair = next(((a, c) for a, ca in fr for c, cc in fr if a != c and ca == cc), None)
            ok = n1 == n0 + 2 and pair is not None
            if ok:
                a = pg.evaluate(CEN + f"('#board [data-cell=\"{pair[0]}\"]')"); c2 = pg.evaluate(CEN + f"('#board [data-cell=\"{pair[1]}\"]')")
                code = dict(fr)[pair[0]]
                touch_drag(cdp, a, c2); pg.wait_for_function("!__v2.busy()", timeout=5000); pg.wait_for_timeout(500)
                S2 = pg.evaluate("(() => { const S = __v2.S(); return [S.grid.filter(x => x >= 0).length, S.grid.slice()]; })()")
                ok = S2[0] == n1 - 1 and S2[1][pair[1]] == code + 1
            check(ok, f"{name} · col dito, a pagina {'rimpicciolita' if g['s'] < 1 else 'ingrandita'}: 2 tocchi sul pulsante = 2 oggetti, trascinato uno sull'altro = fusione")
            pg.evaluate("__v2.act.closeParty()"); pg.wait_for_timeout(150)
            pg.evaluate("__v2.mg.open()"); pg.wait_for_timeout(400)
            m = pg.evaluate("(() => { " + R + " const cv = q('#mgCv'); return { W: innerWidth, H: innerHeight, title: R(q('#mgTitle')), top: R(q('.mgTop')), card: R(q('#mgCard .box')), cv: R(cv), px: cv.width / cv.clientWidth, dpr: devicePixelRatio, s: VIEW.s }; })()")
            check(inside(m['title'], m['W'], m['H']) and m['title']['t'] >= m['top']['b'] - 1 and m['card'] and inside(m['card'], m['W'], m['H']) and abs(m['cv']['w'] - m['W']) < 1.5 and abs(m['cv']['h'] - m['H']) < 1.5,
                  f"{name} · minigioco a tutto schermo: titolo sotto i contatori, scheda di partenza tutta visibile, disegno a {m['px']:.2f} punti per unità")
            pg.evaluate("document.getElementById('mgX').click()"); pg.wait_for_timeout(150)
            pg.evaluate("__v2.sett.open('prof')"); pg.wait_for_timeout(250)
            st = pg.evaluate("(() => { " + R + " const i = q('#pfName'); return { W: innerWidth, H: innerHeight, box: R(q('.setBox')), fs: parseFloat(getComputedStyle(i).fontSize) * VIEW.s }; })()")
            check(inside(st['box'], st['W'], st['H']) and st['fs'] >= 16, f"{name} · impostazioni dentro lo schermo; il campo del nome è scritto a {st['fs']:.1f} punti veri (da 16 in su l'iPhone non ingrandisce la pagina)")
            pg.evaluate("__v2.sett.close()")
        check(not errs, f"{name} · nessun errore " + (str(errs[:2]) if errs else ''))
        ctx.close()
    ph = [s for n, s in scales.items() if n.startswith('iPhone') and ' app' in n and 'SE 1' not in n and 'zoom' not in n]
    check(min(ph) >= 0.70 and max(ph) <= 1.0, f"iPhone come app: tutto fra il {min(ph) * 100:.0f}% e il {max(ph) * 100:.0f}% della misura piena")
    pd = [s for n, s in scales.items() if n.startswith('iPad') and 'sdraiato' not in n]
    check(min(pd) >= 1.0, f"iPad in piedi: tutto ingrandito (dal {min(pd) * 100:.0f}% al {max(pd) * 100:.0f}%)")

    # ---------- 2. caratteri diversi: la misura vera corregge la stima, e la volta dopo si parte già giusti ----------
    css = '#goal { padding-bottom: 26px; } .tabs button { padding-top: 11px; } #energy { padding-top: 14px; }'
    ctx, pg, cdp, errs = phone(br, 402, 812, 0, 34, extra_css=css)
    start(pg); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(350)
    g1 = pg.evaluate(GAME)
    game_checks('Altezze diverse (come con i caratteri di un altro sistema)', g1, 44)
    check(g1['F'] > 440 and g1['n'] == 2, f"la schermata misurata è più alta della stima ({g1['F']} unità invece di 420): la pagina si è corretta una volta all'avvio")
    pg.reload(); pg.wait_for_function("!!window.__v2", timeout=15000); pg.wait_for_timeout(350); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300)
    g2 = pg.evaluate(GAME)
    check(g2['n'] == 1 and abs(g2['vw'] - g1['vw']) <= 1 and pg.evaluate("localStorage.getItem('semeV2.fitF')") == str(g1['F']), f"alla seconda apertura la misura è già quella giusta fin dal primo disegno (larghezza {g2['vw']}, nessuna correzione)")
    game_checks('Altezze diverse, seconda apertura', g2, 44)
    ctx.close()

    # ---------- 3. telefono girato e rimesso dritto ----------
    ctx, pg, cdp, errs = phone(br, 820, 1106, 0, 20)
    start(pg); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300)
    a = pg.evaluate(GAME)
    pg.set_viewport_size({'width': 1180, 'height': 746}); pg.wait_for_timeout(900)
    bq = pg.evaluate(GAME)
    game_checks('iPad girato da in piedi a sdraiato', bq, 44)
    check(abs(bq['vw'] - a['vw']) > 100 and abs(pg.evaluate("VIEW.Wd") - 1180) < 2, f"girando, la pagina si rimisura: da {a['vw']} a {bq['vw']} unità di larghezza")
    pg.evaluate("__v2.tab('garden')"); pg.wait_for_timeout(250); home_checks('iPad sdraiato dopo il giro', pg.evaluate(HOME), False)
    pg.set_viewport_size({'width': 820, 'height': 1106}); pg.wait_for_timeout(900)
    home_checks('iPad rimesso in piedi', pg.evaluate(HOME), False)
    pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300); c3 = pg.evaluate(GAME)
    game_checks('iPad rimesso in piedi', c3, 44)
    check(abs(c3['vw'] - a['vw']) <= 1 and not errs, f"rimesso in piedi torna com'era ({c3['vw']} unità) " + (str(errs[:2]) if errs else ''))
    ctx.close()

    # ---------- 4. Safari sull'iPhone: barre che si ritirano e tornano; tastiera ----------
    ctx, pg, cdp, errs = phone(br, 390, 664)
    start(pg); pg.evaluate("__v2.tab('shop')"); pg.wait_for_timeout(250)
    w0 = pg.evaluate("VIEW.w")
    pg.set_viewport_size({'width': 390, 'height': 750}); pg.wait_for_timeout(600)
    check(pg.evaluate("VIEW.w") == w0 and abs(pg.evaluate("innerWidth") - w0) < 1.5, "Safari: le barre si ritirano scorrendo lo shop (pagina più alta) → la misura non cambia, niente salti")
    pg.set_viewport_size({'width': 390, 'height': 664}); pg.wait_for_timeout(600)
    pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300)
    game_checks('Safari, barre tornate', pg.evaluate(GAME), 44)
    pg.set_viewport_size({'width': 390, 'height': 610}); pg.wait_for_timeout(900)
    g = pg.evaluate(GAME)
    game_checks('Safari, pagina accorciata (barra in più)', g, 44)
    check(g['vw'] > w0, f"se la pagina si accorcia la misura si rifà (da {w0} a {g['vw']} unità)")
    pg.evaluate("__v2.sett.open('prof')"); pg.wait_for_timeout(200); pg.evaluate("document.getElementById('pfName').focus()"); w1 = pg.evaluate("VIEW.w")
    pg.set_viewport_size({'width': 390, 'height': 330}); pg.wait_for_timeout(700)
    check(pg.evaluate("VIEW.w") == w1, "mentre si scrive il nome (tastiera aperta, pagina più bassa) la misura non cambia")
    check(not errs, 'Safari: nessun errore ' + (str(errs[:2]) if errs else ''))
    ctx.close()

    # ---------- 5. dove la pagina non si può rimpicciolire: il tabellone si stringe e ci sta lo stesso ----------
    ctx, pg, cdp, errs = phone(br, 402, 812, 0, 34)
    start(pg, URL + '&fit=0'); h = pg.evaluate(HOME); home_checks('Con ?fit=0 (misura spenta)', h, False)
    pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300); g = pg.evaluate(GAME)
    game_checks('Con ?fit=0 (misura spenta)', g, 44, full=False)
    check(not g['on'] and g['W'] == 402 and g['s'] == 1 and g['board']['w'] < g['goal']['w'] * 5 / 6 - 5, f"?fit=0: pagina a larghezza del telefono, e il tabellone si stringe da solo ({g['board']['w']:.0f} invece di {g['goal']['w'] * 5 / 6:.0f}) per non finire sotto le schede")
    ctx.close()
    ctx, pg, cdp, errs = phone(br, 390, 760, mobile=False)                    # browser col tocco che non ascolta il tag viewport
    start(pg); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(900); g = pg.evaluate(GAME)
    game_checks('Browser che non ascolta il tag', g, 44, full=False)
    check(not g['on'] and g['s'] == 1 and pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--vs').trim()") == '1', "se il browser non ascolta il tag il gioco se ne accorge e resta a misura piena")
    ctx.close()
    for (W, H, dev) in [(1440, 900, True), (1280, 800, True), (1024, 768, False)]:   # computer (mouse): con e senza barra dev
        c = br.new_context(viewport={'width': W, 'height': H}); pg = c.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        start(pg, URL + ('&dev=1' if dev else ''))
        home_checks(f'Computer {W}×{H}', pg.evaluate(HOME), False)
        pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300)
        g = pg.evaluate(GAME)
        game_checks(f'Computer {W}×{H}', g, 44, full=False)
        check(not g['on'] and not errs, f"Computer {W}×{H}: nessun tag, nessun errore " + (str(errs[:2]) if errs else ''))
        if (W, H) == (1280, 800): pg.screenshot(path=os.path.join(SHOTS, 'schermi_computer_1280x800_gioco.png'))
        pg.set_viewport_size({'width': W, 'height': H - 40}); pg.wait_for_timeout(350)
        game_checks(f'Computer {W}×{H - 40} (finestra abbassata)', pg.evaluate(GAME), 43, full=False)
        c.close()
    # finestra bassa: se per starci le caselle dovrebbero scendere sotto le 44 unità il tabellone resta com'è e la pagina scorre
    # (niente resta irraggiungibile); nella Home la mappa resta larga 240 e scorre nel suo spazio, mai sotto il titolo o il pannello
    c = br.new_context(viewport={'width': 1280, 'height': 700}); pg = c.new_page(); start(pg, URL + '&dev=1'); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300); g = pg.evaluate(GAME)
    check(g['bwMax'] == 0 and g['board']['w'] >= g['goal']['w'] * 5 / 6 - 1.5 and g['sh'] > g['H'], f"Computer 1280×700 (finestra bassa): tabellone a misura piena e pagina che scorre, come prima ({g['sh']} su {g['H']})")
    c.close()
    c = br.new_context(viewport={'width': 500, 'height': 480}); pg = c.new_page(); start(pg)
    h = pg.evaluate(HOME); gsr = pg.evaluate("(() => { const b = document.getElementById('gscroll').getBoundingClientRect(); return [b.top, b.bottom]; })()")
    check(abs(h['scene']['w'] - 240) < 1 and h['gscroll'][0] > h['gscroll'][1] and gsr[0] >= h['head']['b'] and gsr[1] <= h['panel']['t'] and h['panel']['b'] <= h['tabs']['t'],
          f"finestra bassissima (500×480), Home: mappa ferma a 240 di larghezza che scorre nel suo spazio fra titolo e pannello")
    pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(300)
    g = pg.evaluate(GAME)
    check(g['board']['w'] >= g['goal']['w'] * 5 / 6 - 1.5 and g['sh'] > g['H'] + 20 and g['bwMax'] == 0, f"finestra bassissima (500×480), Gioco: il tabellone resta grande ({g['cells'][0]['w']:.0f} unità per casella) e la pagina scorre ({g['sh']} su {g['H']})")
    c.close()
    # iPhone sdraiato: il gioco è fatto per stare in piedi; lì la pagina va al 60% e scorre, senza errori
    ctx, pg, cdp, errs = phone(br, 844, 340, 0, 21)
    start(pg); pg.evaluate("__v2.tab('game')"); pg.wait_for_timeout(350); g = pg.evaluate(GAME)
    check(abs(g['s'] - 0.6) < 0.01 and g['sh'] > g['H'] and g['sw'] <= g['W'] + 1 and inside(g['board'], g['W']) and not errs, f"iPhone sdraiato (844×340): pagina al {g['s'] * 100:.0f}%, in colonna al centro, e scorre in su e in giù " + (str(errs[:2]) if errs else ''))
    pg.screenshot(path=os.path.join(SHOTS, 'schermi_iPhone_sdraiato_gioco.png'))
    ctx.close()
    br.close()

# ---------- 6. niente che gli iPhone e gli iPad dal 2016 (aggiornati: iOS 15) non capiscono ----------
src = open(os.path.join(REPO, 'v2', 'index.html'), encoding='utf-8').read()
for fn in ['suoni.js', 'art/mondo1.js', 'art/mondo2.js', 'art/mondo3.js']: src += '\n' + open(os.path.join(REPO, 'v2', fn), encoding='utf-8').read()
src += '\n' + open(os.path.join(REPO, 'sw.js'), encoding='utf-8').read()
code = re.sub(r'/\*.*?\*/', '', src, flags=re.S)                                  # senza i commenti
NUOVO = {                                                                          # cosa → da quale iOS funziona
  r'\b\d+(\.\d+)?(d|s|l)v[hw]\b': 'unità dvh/svh/lvh (iOS 15.4)', r':has\(': ':has() (iOS 15.4)', r'@container\b': '@container (iOS 16)', r'color-mix\(': 'color-mix (iOS 16.2)',
  r'\.at\(\s*-?\d': 'Array.at (iOS 15.4)', r'\bstructuredClone\b': 'structuredClone (iOS 15.4)', r'Object\.hasOwn\b': 'Object.hasOwn (iOS 15.4)', r'\.findLast(Index)?\(': 'findLast (iOS 15.4)',
  r'\.toSorted\(|\.toReversed\(|\.toSpliced\(|\.with\(\s*-?\d': 'toSorted/toReversed (iOS 16)', r'\(\?<[=!]': 'espressioni regolari che guardano indietro (iOS 16.4)', r'\.roundRect\(': 'canvas roundRect (iOS 16)',
  r'\bOffscreenCanvas\b': 'OffscreenCanvas (iOS 16.4)', r'AbortSignal\.timeout': 'AbortSignal.timeout (iOS 16)', r'Object\.groupBy|Map\.groupBy': 'groupBy (iOS 17.4)', r'crypto\.randomUUID': 'randomUUID (iOS 15.4)',
  r'\binert\b\s*=': 'inert (iOS 15.5)', r'<dialog\b|showModal\(': 'dialog (iOS 15.4)', r'text-wrap\s*:': 'text-wrap (iOS 17.4)', r'\bstatic\s*\{': 'blocchi static (iOS 16.4)', r'^\s*&[ .:#\[>+~]': 'CSS annidato (iOS 16.5)',
  r'accent-color\s*:': 'accent-color (iOS 15.4)', r'@layer\b': '@layer (iOS 15.4)', r'navigator\.vibrate\(': 'vibrate senza controllo', r'\.replaceChildren\(': 'replaceChildren (iOS 14, ma si evita)',
}
found = []
for rx, what in NUOVO.items():
    for m in re.finditer(rx, code, flags=re.M):
        line = code.count('\n', 0, m.start()) + 1; ctxl = code[max(0, m.start() - 60):m.end() + 30].replace('\n', ' ')
        before = code[max(0, m.start() - 60):m.start()]
        if what.startswith('vibrate') and re.search(r'if\s*\(\s*navigator\.vibrate\s*\)', before): continue      # usato solo se c'è
        if 'roundRect' in what and re.search(r'if\s*\(\s*c\.roundRect\s*\)', before): continue
        found.append(f'{what}: …{ctxl}…')
check(not found, 'nel codice niente che richieda un iPhone o un iPad più nuovo di iOS 15 (tutti i modelli dal 2016 ci arrivano) ' + (str(found[:4]) if found else ''))
check(len(re.findall(r'env\(safe-area-inset', code)) >= 4 and 'viewport-fit=cover' in src and '-webkit-text-size-adjust: 100%' in src, 'margini di sicurezza (tacca, barra di casa) e testi che il telefono non gonfia')
webp = len(re.findall(r'\.webp', src))
check(webp > 0, f"immagini .webp (servono iOS 14 o più: tutti gli iPhone dal 6s e gli iPad dall'Air 2 ci arrivano)")

httpd.shutdown()
print('\nRISULTATO:', 'TUTTO OK' if not fails else f'{len(fails)} problemi')
sys.exit(1 if fails else 0)
