"""Prove della pagina V3 (Playwright): Home col puzzle, livelli, vite, poteri, Scacchiera, pezzo nuovo e blocchi.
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


BADURL = set()
def watch(pg):   # file del gioco che non si caricano (es. disegni con il nome tradotto): 6/12, cuore rotto in inglese
    pg.on('response', lambda r: BADURL.add(r.url.split('?')[0]) if r.status >= 400 and ('127.0.0.1' in r.url or 'localhost' in r.url) else None)
    pg.on('requestfailed', lambda r: BADURL.add(r.url.split('?')[0]) if ('127.0.0.1' in r.url or 'localhost' in r.url) else None)
def ok(c, msg):
    global N, BAD
    N += 1
    if not c:
        BAD += 1
        print('NO  ', msg)


GREEDY = """() => {
  const s = __v3.state(), V = window.V3; let best = -1, bv = -1e9;
  for (let c = 0; c < s.C; c++) { if (!V.canDrop(s, c)) continue; const t = V.clone(s); const r = V.act(t, c, s.cur);
    let v = r.steps.filter(x => x.t === 'merge').length * 10 + t.goals.reduce((a, g) => a + g.got, 0) * 100 - (s.R - V.landRow(t, c)) + Math.random();
    if (v > bv) { bv = v; best = c; } }
  return best; }"""
SOLVE_SERRA = """() => {
  const g = __v3.serra.get(), S = window.SERRA;
  for (let i = 0; i < 30; i++) for (let j = 0; j < 30; j++) if (S.plan(g, i, j) === 'free') { __v3.serra.move(i, j); return 'free'; }
  let best = null;
  for (let i = 0; i < 30; i++) { const x = g.grid[i]; if (!x || !x.g) continue; for (let j = i + 1; j < 30; j++) { const y = g.grid[j]; if (y && y.g === x.g && (!best || x.g > best[2])) best = [i, j, x.g]; } }
  if (best) { __v3.serra.move(best[0], best[1]); return 'merge'; }
  for (let i = 0; i < 30; i++) { const x = g.grid[i]; if (x && x.rw) {   /* 8/12: cuori e cariche si incassano solo a zero: qui si azzera un attimo */
    const P = __v3.P(), keep = [P.ch, P.lives, P.inf]; P.ch = 0; P.lives = 0; P.inf = 0; __v3.serra.cash(i); P.ch += keep[0]; P.lives += keep[1]; P.inf = keep[2]; return 'cash'; } }
  __v3.serra.tap(); return 'tap'; }"""


SB_E = """(() => { const s = __v3.serra.get(); return s.grid.concat(s.queue || []).filter(x => x && x.rw === 'E').reduce((a, x) => a + [1, 2, 5, 12][x.t - 1], 0); })()"""   # cariche in premi sulla Scacchiera

SPIEGATI = []                                                         # spiegazioni degli speciali comparse (la prima volta)


def idle(pg):
    for _ in range(5):
        pg.wait_for_function("() => !__v3.busy() || document.querySelector('#ov.on #okBtn[data-sp]')", timeout=20000)
        b = pg.locator('#ov.on #okBtn[data-sp]')
        if not b.count():
            return
        SPIEGATI.append(pg.evaluate("document.querySelector('#ov.on h2').textContent"))
        b.click()


def close_ov(pg, btn='#okBtn'):
    if pg.locator('#ov.on ' + btn).count():
        pg.locator('#ov.on ' + btn).click()


def P(pg, expr):
    return pg.evaluate('(() => { const P = __v3.P(); return ' + expr + '; })()')


def board_lum(pg):
    """luminosità media del puzzle nella Home (0 se non è disegnato)"""
    return pg.evaluate("""() => { const cv = document.getElementById('board'); if (!cv.width) return 0; const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
      let s = 0; for (let i = 0; i < d.length; i += 16) s += d[i] + d[i + 1] + d[i + 2]; return s / (d.length / 16); }""")


def drag_piece(pg, pid, to_id):
    """trascina il pezzo pid dal vassoio sul posto del pezzo to_id; il pezzo sta sopra il dito"""
    src = pg.evaluate(f"(() => {{ const r = document.querySelector('#pile canvas[data-id=\"{pid}\"]').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()")
    dst = pg.evaluate(f"(() => {{ const b = document.getElementById('board').getBoundingClientRect(), [w, h] = __v3.pz.cell(), r = Math.floor({to_id} / 4), q = {to_id} % 4;"
                      " return [b.left + (q + .5) * w, b.top + (r + .5) * h + h * .55]; })()")
    pg.mouse.move(*src); pg.mouse.down()
    for t in range(1, 9):
        pg.mouse.move(src[0] + (dst[0] - src[0]) * t / 8, src[1] + (dst[1] - src[1]) * t / 8)
    pg.mouse.up()
    pg.wait_for_timeout(250)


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
    ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); watch(pg)
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?fast=1&seed=7')
    pg.wait_for_selector('#home.on')
    pg.wait_for_timeout(600)
    txt = lambda i: pg.locator('#' + i).inner_text()
    ok(txt('livesN') == '5' and txt('coinsN') == '1.000' and txt('starsN') == '0', 'barra: 5 vite, 1.000 monete, 0 stelle')
    ok(pg.locator('#cCh').is_visible() and pg.locator('#cLives').is_visible() and pg.locator('#cCoins').is_visible() and pg.locator('#cStars').is_visible(), 'barra con vite, monete e cariche; stelle nel pannello')
    # senza l'ora del server (qui non c'è Firebase): niente missioni del giorno né minigioco; poi si fa finta di averla
    pg.wait_for_function("document.getElementById('mgSt').textContent === 'offline'", timeout=10000)
    pg.evaluate("__v3.tab('questScr')")
    ok('Serve internet' in pg.locator('#questBody').inner_text() and pg.locator('#questBody .qt').count() == 0, 'offline: missioni del giorno «Serve internet»')
    ok(not pg.evaluate("document.getElementById('serraDot').classList.contains('on')"), 'offline: niente pallino del minigioco')
    pg.evaluate("__v3.home()")
    pg.evaluate("__v3.srv(0)")
    pg.wait_for_timeout(200)
    ok(pg.evaluate('__v3.playBtn()').startswith('Livello 1'), 'pulsante «Livello 1»')
    pg.wait_for_function("document.getElementById('board').width > 0")
    ok(board_lum(pg) > 100, 'il puzzle è disegnato nella Home (immagine sbiadita)')
    ok(pg.locator('#packWrap').is_visible() and txt('packTag') == '⭐ 0/10', 'pacchetto appeso: ⭐ 0/10')
    ok(pg.evaluate("document.getElementById('tray').classList.contains('empty')") and 'Supera i livelli' in txt('trayHint') and txt('pzCnt') == '0/24' and pg.locator('#pzCnt img[src*=pezzo]').count() == 1, 'vassoio vuoto, 0/24 con l\'icona del pezzo')
    ok(pg.locator('#mapWrap').count() == 0 and pg.locator('.mc').count() == 0, 'niente più mappa e missioni della sezione')
    ok(txt('serraSub') == 'Nuovo!', 'Scacchiera mai aperta: «Nuovo!» sul pulsante')
    pg.screenshot(path=f'{SHOTS}/a1_home.png')

    # livello 1 dal pulsante
    pg.locator('#playBtn').click()
    pg.wait_for_selector('#game.on')
    pg.wait_for_selector('#ov.on')
    ok('Tocca una colonna' in pg.evaluate('__v3.ov()'), 'spiegazione del livello 1')
    close_ov(pg)
    pg.screenshot(path=f'{SHOTS}/a2_livello.png')
    ok(pg.locator('.pw.lock').count() == 4, 'poteri ancora chiusi al livello 1')
    ok(pg.locator('#bar').is_visible() and pg.locator('#cCh').is_visible(), 'barra in alto anche nel livello')
    won = play_level(pg, 'livello 1')
    ok(won, 'livello 1 vinto (anche riprovando)')
    pg.wait_for_timeout(300)
    pg.screenshot(path=f'{SHOTS}/a3_vinto.png')
    ok('Livello superato' in pg.evaluate('__v3.ov()'), 'finestra della vittoria')
    pg.locator('#okBtn').click()
    pg.wait_for_selector('#home.on')
    ok(P(pg, 'P.stars') == 1 and P(pg, 'P.lvl') == 1 and P(pg, 'P.coins') >= 1050, 'stella e 50 monete dopo la vittoria (più quelle delle combo): ' + str(P(pg, 'P.coins')))
    ok(pg.evaluate('__v3.playBtn()').startswith('Livello 2'), 'pulsante «Livello 2»')
    pg.wait_for_function("document.getElementById('packTag').textContent === '⭐ 1/10'", timeout=5000)
    ok(True, 'la stella vola nel pacchetto: ⭐ 1/10')

    # livelli 2-12 saltati a mano: 12 stelle, pacchetto pronto; il livello 13 aspetta la Pianta fiorita
    pg.evaluate('(() => { const P = __v3.P(); P.lvl = 12; P.stars = 12; __v3.save(); __v3.home(); })()')
    pg.wait_for_timeout(400)
    ok(pg.evaluate("document.getElementById('packWrap').classList.contains('ready')") and txt('packTag') == 'Apri!', 'con 12 stelle il pacchetto è pronto: «Apri!»')
    ok(pg.evaluate("document.getElementById('playBtn').classList.contains('off') && !!document.querySelector('#playBtn img[src*=lucchetto]')"), 'livello 13 chiuso (lucchetto) finché non si scopre la Pianta fiorita')
    pg.locator('#playBtn').click()
    pg.wait_for_selector('#ov.on #goSerra')
    ok('Serve la Pianta fiorita' in pg.evaluate('__v3.ov()') and 'scoprila sulla Scacchiera' in pg.evaluate('__v3.ov()'), 'livello 13: ' + pg.evaluate('__v3.ov()'))
    close_ov(pg)
    # il pacchetto
    pg.locator('#packWrap').click(force=True)
    pg.wait_for_function('() => !__v3.pz.busy()', timeout=20000)
    pz = P(pg, 'P.pz')
    ok(P(pg, 'P.stars') == 2 and len(pz['pile']) == 2 and len(pz['order']) == 22, 'pacchetto aperto: 10 stelle spese, 2 pezzi nel vassoio')
    ok(pg.locator('#pile canvas').count() == 2 and txt('packTag') == '⭐ 2/10', '2 pezzi disegnati nel vassoio, pacchetto nuovo ⭐ 2/10')
    xs = sorted(pz['spot'][str(i)]['x'] for i in pz['pile'])
    ok(min(b - a for a, b in zip(xs, xs[1:])) >= .1, f'pezzi sparpagliati nel vassoio, distanziati: {xs}')
    ok(not pg.evaluate("document.getElementById('pzDim').classList.contains('on')"), 'lo sfondo torna chiaro')
    pg.wait_for_timeout(700)
    ok(pg.evaluate("['home', 'tray', 'boardWrap', 'pzBar'].every(id => !/pzshake|bump|pop/.test(document.getElementById(id).className))"), 'finite le animazioni, niente classi rimaste (la Home non trema tornandoci)')
    pg.screenshot(path=f'{SHOTS}/a4_pacchetto.png')
    ok(pg.evaluate('[24, 22, 14, 12, 3, 2].map(n => PUZZLE.packSize(n)).join()') == '2,2,2,3,3,2', 'pacchetti: 2 pezzi, gli ultimi quattro da 3 (24 = 6×2 + 4×3)')
    ok(pg.inner_html('#packN') == '×2', 'sul pacchetto: ×2')
    # trascinare: al posto giusto si incastra, altrove torna nel vassoio
    pid = pz['pile'][0]
    wrong = (pid + 5) % 24
    drag_piece(pg, pid, wrong)
    ok(pid in P(pg, 'P.pz.pile') and pid not in P(pg, 'P.pz.placed'), 'pezzo lasciato nel posto sbagliato: torna nel vassoio')
    drag_piece(pg, pid, pid)
    ok(P(pg, 'P.pz.placed') == [pid] and len(P(pg, 'P.pz.pile')) == 1 and txt('pzCnt') == '1/24', 'pezzo al posto giusto: si incastra (1/24)')
    pg.screenshot(path=f'{SHOTS}/a4b_pezzo.png')
    pg.reload()
    pg.wait_for_selector('#home.on'); pg.wait_for_timeout(600)
    ok(P(pg, 'P.pz.placed') == [pid] and len(P(pg, 'P.pz.pile')) == 1 and pg.locator('#pile canvas').count() == 1, 'puzzle salvato: dopo la ricarica pezzi messi e vassoio come prima')
    pg.evaluate("__v3.srv(0)")

    # la Serra
    pg.locator('#serraBtn').click()
    pg.wait_for_selector('#serraScr.on')
    pg.wait_for_timeout(300)
    pg.screenshot(path=f'{SHOTS}/a5_serra.png')
    ok(pg.locator('#sboard .scl').count() == 30, 'Serra: 30 caselle')
    ok(pg.locator('#sboard .scl.fitto').count() + pg.locator('#sboard .scl.rado').count() > 4, 'Serra: c\'è il cespuglio')
    ok(pg.locator('#cCh').is_visible() and txt('chN') == '10' and txt('genN') == '10', 'nella Serra: 10 cariche nella barra e sul pulsante')
    n0 = pg.evaluate('__v3.serra.get().grid.filter(x => x).length')
    k0 = pg.evaluate("[...document.querySelectorAll('#sboard img')].map(e => (e._old = 1)).length")
    pg.locator('#genBtn').click()
    ok(pg.evaluate("[...document.querySelectorAll('#sboard img')].filter(e => e._old).length") == k0, 'Serra: col fulmine le immagini già sulla tavola restano (su iPhone rifarle lampeggia)')
    ok(pg.evaluate('__v3.serra.get().grid.filter(x => x).length') == n0 + 1 and P(pg, 'P.ch') == 9 and txt('genN') == '9', 'il pulsante costa 1 carica e mette un oggetto')
    ok(txt('chT').startswith('+1'), 'barra: tempo della prossima carica ' + txt('chT'))
    pg.evaluate('(() => { const P = __v3.P(); P.ch = 0; __v3.time(0); })()')
    pg.locator('#genBtn').click()
    pg.wait_for_selector('#ov.on #mgGo')
    ok('Cariche finite' in pg.evaluate('__v3.ov()'), 'senza cariche: finestra con il minigioco')
    pg.screenshot(path=f'{SHOTS}/a5b_cariche_finite.png')
    pg.locator('#okBtn').click()
    pg.evaluate('__v3.time(12 * 60e3 + 1000)')
    ok(P(pg, 'P.ch') == 1, 'una carica torna dopo 12 minuti')
    pg.evaluate("(() => { const g = __v3.serra.get(); g.grid.forEach((x, i) => { if (x && !x.bush && i > 14) g.grid[i] = null; }); })()")
    # premi da incassare (messi a mano): 2 cuori, 5 cariche
    lives0, ch0 = P(pg, 'P.lives'), P(pg, 'P.ch')
    pg.evaluate("(() => { const g = __v3.serra.get(); const i = g.grid.findIndex(x => !x); g.grid[i] = { id: 999, rw: 'C', t: 2 }; __v3.serra.cash(i); })()")
    pg.evaluate("(() => { const g = __v3.serra.get(); const i = g.grid.findIndex(x => !x); g.grid[i] = { id: 998, rw: 'E', t: 3 }; __v3.serra.cash(i); })()")
    # 8/12, l'utente: "le vite e i cuori si possono prendere solo quando sei a zero … idem con le energie"
    ok(P(pg, 'P.lives') == lives0 and P(pg, 'P.ch') == ch0 and pg.evaluate('__v3.serra.get().grid.filter(x => x && (x.id === 999 || x.id === 998)).length') == 2,
       'con vite e cariche i cuori e le cariche restano sulla Scacchiera')
    pg.evaluate('(() => { const P = __v3.P(); P.lives = 0; P.livesAt = __v3.now(); P.ch = 0; P.chAt = __v3.now(); P.inf = __v3.now() + 600e3; })()')
    pg.evaluate("(() => { const g = __v3.serra.get(), i = g.grid.findIndex(x => x && x.id === 999); __v3.serra.cash(i); })()")
    ok(P(pg, 'P.lives') == 0 and pg.evaluate('__v3.serra.get().grid.some(x => x && x.id === 999)'), 'con le vite infinite i cuori restano sulla Scacchiera')
    pg.evaluate('(() => { const P = __v3.P(); P.inf = 0; })()')
    pg.evaluate("(() => { const g = __v3.serra.get(); [999, 998].forEach(id => { const i = g.grid.findIndex(x => x && x.id === id); if (i >= 0) __v3.serra.cash(i); }); })()")
    ok(P(pg, 'P.lives') == 2 and P(pg, 'P.ch') == 5, 'a zero: incassati 2 cuori (+2 vite) e 5 cariche')
    pg.evaluate(f'(() => {{ const P = __v3.P(); P.lives = {lives0}; P.ch = {ch0}; P.livesAt = P.chAt = __v3.now(); __v3.time(0); }})()')
    pg.evaluate("(() => { const g = __v3.serra.get(); const e = g.grid.map((x, i) => x ? -1 : i).filter(i => i >= 0); g.grid[e[0]] = { id: 997, rw: 'E', t: 4 }; g.grid[e[1]] = { id: 996, rw: 'C', t: 3 }; __v3.serra.open(); })()")
    ok(pg.locator('#sboard img.p.rw.max').count() == 1, 'premio all\'ultimo gradino: pulsa (uno solo, quello al massimo)')
    pg.evaluate("(() => { const g = __v3.serra.get(); g.grid.forEach((x, i) => { if (x && (x.id === 997 || x.id === 996)) g.grid[i] = null; }); __v3.serra.open(); })()")
    # 8/12, l'utente: "tagliofrutta solo se energie finite": con le cariche il minigioco resta chiuso
    ok(txt('mgSt') == 'a 0 ⚡' and pg.evaluate("document.getElementById('mgBtn').classList.contains('lock')") and not pg.evaluate("document.getElementById('serraDot').classList.contains('on')"), 'minigioco: con le cariche non si gioca ' + txt('mgSt'))
    pg.locator('#mgBtn').click(force=True); pg.wait_for_timeout(300)
    ok(not pg.locator('#mg.on').count(), 'minigioco: toccandolo con le cariche non si apre')
    pg.evaluate('(() => { const P = __v3.P(); P.ch = 0; P.chAt = __v3.now(); __v3.time(0); })()')
    # il minigioco «Taglia la frutta»: 52 punti = 5 cariche, poi 2 ore di attesa
    ok(txt('mgSt') == 'GRATIS', 'minigioco gratis (cariche finite)')
    pg.locator('#mgBtn').click(force=True)
    pg.wait_for_selector('#mg.on [data-mg="play"]')
    pg.screenshot(path=f'{SHOTS}/a5c_minigioco.png')
    pg.locator('[data-mg="play"]').click()
    pg.wait_for_timeout(700)
    ok(pg.evaluate('__v3.mg.playing()') and P(pg, 'P.mgAt') > pg.evaluate('__v3.now()') + 7100e3, 'minigioco partito; il prossimo gratis tra 2 ore')
    pg.screenshot(path=f'{SHOTS}/a5d_minigioco_gioco.png')
    ch0 = P(pg, 'P.ch')
    pg.evaluate('__v3.mg.score(52)')
    pg.wait_for_selector('[data-mg="take"]', timeout=8000)
    ok('+5' in pg.locator('#mgCard').inner_text(), 'fine del giro: 52 punti = +5 cariche')
    pg.screenshot(path=f'{SHOTS}/a5e_minigioco_fine.png')
    pg.locator('[data-mg="take"]').click()
    ok(not pg.locator('#mg').is_visible() and P(pg, 'P.ch') == ch0 + 5, 'cariche prese, minigioco chiuso')
    ok(txt('mgSt') == 'a 0 ⚡', 'minigioco: con le cariche appena prese si aspetta di finirle')
    pg.evaluate('(() => { const P = __v3.P(); P.ch = 0; P.chAt = __v3.now(); __v3.time(0); })()')
    ok(':' in txt('mgSt') and txt('mgSt') != 'GRATIS', 'minigioco: tempo di attesa ' + txt('mgSt'))
    ok(not pg.evaluate("document.getElementById('serraDot').classList.contains('on')"), 'niente pallino sulla Serra mentre il minigioco aspetta')
    pg.evaluate('(() => { const P = __v3.P(); P.ch = 0; P.chAt = __v3.now(); __v3.time(0); })()')
    pg.locator('#mgBtn').click(force=True)
    ok('⏱' in pg.locator('#mgCard').inner_text() and pg.locator('[data-mg="play"]').count() == 0, 'prima delle 2 ore non si gioca gratis')
    pg.locator('[data-mg="close"]').click()
    pg.evaluate('(() => { const P = __v3.P(); __v3.time(2 * 3600e3); P.ch = 0; P.chAt = __v3.now(); __v3.time(0); })()')
    ok(txt('mgSt') == 'GRATIS', 'dopo 2 ore il minigioco è di nuovo gratis')
    ok(pg.evaluate("document.getElementById('serraDot').classList.contains('on') && document.getElementById('serraDot').textContent === ''"), 'pallino rosso (senza numero) sulla Serra quando il minigioco è gratis')
    pg.evaluate('(() => { const P = __v3.P(); P.ch = 99; __v3.time(0); })()')
    steps = 0
    while not pg.locator('#ov.on').count() and steps < 300:
        pg.evaluate(SOLVE_SERRA)
        steps += 1
    pg.wait_for_selector('#ov.on')
    pg.wait_for_timeout(300)
    ok('Hai scoperto la Pianta fiorita' in pg.evaluate('__v3.ov()'), 'Serra: obiettivo fatto: ' + pg.evaluate('__v3.ov()'))
    ok(pg.evaluate('__v3.serra.get().grid.filter(x => x && x.g === 5).length') == 0, 'la prima Pianta fiorita non resta sul tabellone')
    ok(pg.locator('#ov.on .bt').count() == 1 and pg.locator('#ov.on .gifts').count() == 0, 'oggetto scoperto: solo il pulsante OK, senza «= cuore / moneta»')
    pg.screenshot(path=f'{SHOTS}/a6_serra_fatta.png')
    pg.locator('#okBtn').click()
    pg.wait_for_selector('#home.on')
    ok(True, 'OK porta alla Home')
    ok(P(pg, 'P.sk') == 1 and pg.evaluate('__v3.playBtn()').startswith('Livello 13') and not pg.evaluate("document.getElementById('playBtn').classList.contains('off')"), 'Pianta fiorita scoperta: livello 13 aperto')
    ok(pg.evaluate("document.getElementById('serraIc').src.endsWith('A5.webp')") and txt('serraSub') == '✓', 'sul pulsante della Scacchiera la Pianta fiorita ✓')
    pg.locator('#serraBtn').click()
    pg.wait_for_selector('#serraScr.on')
    pg.wait_for_timeout(300)
    # rifatta la Pianta fiorita: diventa 1 cuore o 1 moneta (8/12, l'utente: "solo rifacendo l'obiettivo esce cuore o moneta")
    pg.evaluate("(() => { const g = __v3.serra.get(); g.grid.forEach((x, i) => { if (x && !x.bush && x.g !== 5) g.grid[i] = null; }); g.grid[29] = { id: 980, g: 4 }; g.grid[28] = { id: 981, g: 4 }; __v3.serra.move(29, 28); })()")
    ok("Creane un'altra per ottenere un premio" in txt('sGoal') and 'livello 101' in txt('sGoal'), 'tavola finita: «Creane un\'altra per ottenere un premio» e il prossimo obiettivo: ' + txt('sGoal'))
    bonus = pg.evaluate('(() => { const x = __v3.serra.get().grid[28]; return x && x.rw ? x.rw + x.t : String(x && x.g); })()')
    ok(bonus in ('C1', 'M1') and pg.evaluate('__v3.serra.get().grid.filter(x => x && x.g === 5).length') == 0, 'Pianta fiorita rifatta: diventa un cuore o una moneta ' + bonus)
    pg.wait_for_timeout(300)
    pg.screenshot(path=f'{SHOTS}/a6b_serra_premio.png')
    pg.locator('#sBack').click()
    pg.wait_for_selector('#home.on')
    pg.wait_for_timeout(300)
    # la Scacchiera resta la stessa finché non si arriva al blocco dopo (livello 101)
    ok(pg.evaluate('__v3.serra.get().k') == 0, 'la tavola resta quella della Pianta fiorita fino al livello 101')
    # puzzle finito: restano 3 pezzi da mettere
    coins0 = P(pg, 'P.coins')
    pg.evaluate('__v3.pz.fill(3)')
    for pid in P(pg, 'P.pz.pile'):
        pg.evaluate(f'__v3.pz.place({pid})')
    pg.wait_for_selector('#ov.on #okBtn', timeout=20000)
    ok('Puzzle completato' in pg.evaluate('__v3.ov()') and P(pg, 'P.coins') == coins0 + 500, 'puzzle completato: ' + pg.evaluate('__v3.ov()'))
    ok(txt('livesN') == '∞', 'vite infinite dopo il puzzle')
    pg.screenshot(path=f'{SHOTS}/a7_puzzle_finito.png')
    pg.locator('#okBtn').click()
    pg.wait_for_timeout(400)
    ok(P(pg, 'P.pz.k') == 1 and P(pg, 'P.pz.placed') == [], 'si passa al puzzle 2')
    ok(pg.locator('#packWrap').is_visible() and txt('pzCnt') == '0/24', 'puzzle 2 (l\'orto): pacchetto e 0/24')
    pg.screenshot(path=f'{SHOTS}/a8_puzzle2.png')
    pg.evaluate("__v3.tab('collScr')")
    ok(pg.locator('#collBody [data-ct]').count() == 3, 'Collezione: capitoli Oggetti, Speciali, Mondi')
    pg.locator('#collBody [data-ct="mondi"]').click()
    ok(pg.locator('#collBody .pzg div.on:not(.cur)').count() == 1 and pg.locator('#collBody .pzg div.cur').count() == 1 and pg.locator('#collBody .pzg div').count() == 8, 'Mondi: 1 puzzle finito, quello in corso, 8 in tutto')
    pg.screenshot(path=f'{SHOTS}/a8b_collezione.png')
    pg.locator('#collBody .pzg div.on:not(.cur)').click()
    pg.wait_for_timeout(500)
    ok(pg.locator('#home.on.past').count() == 1 and txt('pzPastName') == 'Il giardino incantato' and pg.locator('#trayBack').is_visible(), 'toccando il puzzle finito si va nella Home su quel puzzle')
    pg.screenshot(path=f'{SHOTS}/a8b2_home_puzzle_finito.png')
    pg.locator('#pgNext').click()
    pg.wait_for_timeout(500)
    ok(pg.locator('#home.past').count() == 0 and pg.locator('#pgPrev').is_visible() and pg.locator('#pgNext').is_visible(), 'freccia: si torna al puzzle in corso')
    pg.locator('#pgNext').click()
    pg.wait_for_timeout(600)
    ok(pg.locator('#home.past').count() == 1 and 'Si apre' in txt('pzPastSub') and txt('pzPastName') == 'Il roseto' and pg.locator('.pzPage.lockd .lkO img').is_visible()
       and not pg.locator('#pgNext').is_visible(), 'dopo quello in corso: il prossimo puzzle sfocato col lucchetto, e basta')
    pg.screenshot(path=f'{SHOTS}/a8b3_prossimo_puzzle.png')
    pg.locator('#trayBack').click()
    pg.wait_for_timeout(500)
    pg.locator('#pgPrev').click()
    pg.wait_for_timeout(500)
    pg.locator('#trayBack').click()
    pg.wait_for_timeout(500)
    ok(pg.locator('#home.past').count() == 0 and txt('pzCnt') == '0/24', '«Torna al puzzle in corso»')
    # dopo l'ultimo puzzle disegnato (l'8, fine del mondo): «Nuovo puzzle in arrivo!», niente pacchetto, si vede il puzzle finito
    pg.evaluate("(() => { const P = __v3.P(); P.pz = PUZZLE.fresh(8); __v3.save(); __v3.home(); __v3.pz.layout(); })()")
    pg.wait_for_timeout(600)
    ok(not pg.locator('#packWrap').is_visible() and 'Nuovo puzzle in arrivo' in txt('trayHint'), 'dopo l\'ottavo puzzle: «Nuovo puzzle in arrivo!», niente pacchetto')
    ok(board_lum(pg) > 50, 'nella Home resta il puzzle finito')
    pg.screenshot(path=f'{SHOTS}/a8c_in_arrivo.png')
    pg.evaluate("(() => { const P = __v3.P(); P.pz = PUZZLE.fresh(1); __v3.save(); __v3.home(); __v3.pz.layout(); })()")

    # Cesoie (6/12): dal livello 4; il pezzo scende di un gradino, l'altra metà in mano e lasciarla non costa mosse
    # 8/12, l'utente: "dobbiamo caricare tutti gli oggetti che servono al livello quando parte!", poi "fino a che tutto non è caricato il livello
    # non deve partire": finché i disegni non sono pronti la scacchiera è vuota e non si gioca, poi i pezzi entrano uno alla volta
    pg.evaluate("window.__flyDec = []; new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.classList && n.classList.contains('fly')) __flyDec.push(n.decoding); }))).observe(document.body, { childList: true })")
    w0 = pg.evaluate("(() => { __v3.start(3); return [document.getElementById('stage').classList.contains('lvwait'), __v3.busy()]; })()")
    ok(w0 == [True, True], f'livello che parte: scacchiera vuota e niente mosse finché i disegni non sono pronti {w0}')
    pg.wait_for_function('() => !__v3.busy()', timeout=10000)
    lv = pg.evaluate("""(() => { const st = document.getElementById('stage'), im = [...st.querySelectorAll('img')], k = __v3.lvKeep(), s = __v3.state();
      let top = 2; [s.cur, s.next].concat(s.grid.map(x => x && (x.g || x.hide)), s.goals.map(g => g.g)).forEach(g => { if (typeof g === 'number' && g > top) top = g; });
      const nm = k.map(i => i.src.split('/').pop());
      return [!st.classList.contains('lvwait') && !st.classList.contains('lvmsg'), im.length > 0 && im.every(i => i.complete && i.naturalWidth > 0), im.every(i => i.decoding === 'sync'),
        k.length > 0 && k.every(i => i.complete && i.naturalWidth > 0), nm.includes('A' + Math.min(12, top + 2) + '.webp') && nm.includes('ape.webp'), nm.length]; })()""")
    ok(lv[:5] == [True] * 5, f'livello pronto: disegni caricati e preparati, pezzi fino a due gradini oltre il più alto ({lv})')
    pg.wait_for_selector('#ov.on')
    ok('Cesoie' in pg.evaluate('__v3.ov()'), 'nuovo potere al livello 4: Cesoie')
    close_ov(pg); close_ov(pg)
    ok(P(pg, 'P.pw.cesoie') == 2 and pg.locator('#pws .pw').count() == 4, '2 Cesoie in regalo, 4 poteri in basso')
    pg.evaluate("""(() => { const s = __v3.state(); s.grid.fill(null); s.grid[6 * s.C + 2] = { id: s.nid++, g: 5 };
      s.goals = [{ type: 'make', g: 4, n: 5, got: 0 }]; s.cur = 2; s.next = 3; __v3.redraw(); })()""")
    m0 = pg.evaluate('__v3.state().moves')
    pg.evaluate("__v3.power.pick('cesoie')")
    pg.evaluate('__v3.power.at(6, 2)')
    idle(pg)
    ok(pg.evaluate('__v3.state().goals[0].got') == 1 and pg.evaluate('__v3.state().cur') == 4 and pg.evaluate("document.querySelector('.piece.aim').classList.contains('free')"), 'Cesoie: il pezzo scende e va all\'obiettivo, l\'altra metà in mano con «Gratis!»')
    pg.screenshot(path=f'{SHOTS}/a9a_cesoie.png')
    pg.evaluate('__v3.drop(0)')
    idle(pg)
    ok(pg.evaluate('__v3.state().moves') == m0 and pg.evaluate('__v3.state().goals[0].got') == 2 and pg.evaluate('__v3.state().cur') == 2 and pg.evaluate('__v3.check()') == [], 'la metà lasciata non costa mosse, poi torna il pezzo di prima')
    ok(P(pg, 'P.pw.cesoie') == 1, 'una Cesoia usata')
    ok(pg.evaluate("__flyDec.length > 0 && __flyDec.every(d => d === 'sync')"), f'i pezzi che volano agli obiettivi si disegnano subito ({pg.evaluate("__flyDec")})')
    # disegni lenti (preparazione rallentata apposta): dopo un attimo «Creazione livello…», e non si gioca finché non sono pronti
    pg.evaluate("(() => { window.__dec0 = HTMLImageElement.prototype.decode; HTMLImageElement.prototype.decode = function () { return new Promise(r => setTimeout(r, 3000)).then(() => __dec0.call(this)); }; __v3.lvIn(); })()")
    pg.wait_for_timeout(120)
    ok(pg.evaluate("document.getElementById('stage').classList.contains('lvmsg') && __v3.busy()") and 'Creazione livello' in pg.locator('#lvMsg').inner_text(), 'disegni lenti: «Creazione livello…» e niente mosse')
    pg.screenshot(path=f'{SHOTS}/a9b_creazione_livello.png')
    pg.evaluate('(() => { HTMLImageElement.prototype.decode = __dec0; })()')
    pg.wait_for_function('() => !__v3.busy()', timeout=10000)
    ok(not pg.evaluate("document.getElementById('stage').classList.contains('lvmsg')"), 'poi la scritta sparisce e si gioca')

    # poteri
    pg.evaluate('__v3.start(7)')
    pg.wait_for_selector('#ov.on')
    ok('Martello' in pg.evaluate('__v3.ov()') and '3×3' in pg.evaluate('__v3.ov()'), 'nuovo potere al livello 8: Martello 3×3')
    pg.screenshot(path=f'{SHOTS}/a9_potere.png')
    close_ov(pg)
    ok(P(pg, 'P.pw.hammer') == 2, '2 Martelli in regalo')
    cell = [6, 1]                                                     # livello 8: «b 2 b 2 b» in basso, il 3×3 sul 2 prende due cespugli
    pg.evaluate("__v3.power.pick('hammer')")
    ok(pg.locator('.pw.on').count() == 1 and pg.locator('#pwHint').is_visible(), 'Martello pronto, con la scritta')
    pg.screenshot(path=f'{SHOTS}/a10_martello.png')
    pg.evaluate(f'__v3.power.at({cell[0]}, {cell[1]})')
    idle(pg)
    ok(pg.evaluate(f'(() => {{ const s = __v3.state(); const x = s.grid[{cell[0]} * s.C + {cell[1]}]; return !x || !x.bush; }})()'), 'il Martello toglie il cespuglio')
    ok(pg.evaluate("__v3.state().goals[0].got") >= 2, 'il Martello rompe più cespugli (3×3)')
    ok(P(pg, 'P.pw.hammer') == 1 and pg.evaluate('__v3.check()') == [], 'Martello usato, disegno a posto')
    # comprare un potere
    pg.evaluate('__v3.P().pw.hammer = 0')
    pg.evaluate("__v3.power.pick('hammer')")
    pg.wait_for_selector('#ov.on #buyBtn')
    c0 = P(pg, 'P.coins')
    pg.locator('#buyBtn').click()
    ok(P(pg, 'P.coins') == c0 - 900 and P(pg, 'P.pw.hammer') == 3, '3 Martelli comprati per 900 monete')
    pg.evaluate('__v3.start(15)')
    pg.wait_for_selector('#ov.on')
    ok('Scopa' in pg.evaluate('__v3.ov()'), 'nuovo potere al livello 16: Scopa')
    close_ov(pg)
    close_ov(pg)
    pg.evaluate("__v3.power.pick('broom')")
    pg.evaluate('__v3.power.at(6, 0)')
    idle(pg)
    ok(P(pg, 'P.pw.broom') == 1 and pg.evaluate('__v3.check()') == [], 'Scopa usata sulle 2 righe in basso')
    ok(pg.evaluate("(() => { const s = __v3.state(); return [5, 6].every(r => { for (let c = 0; c < s.C; c++) { const x = s.grid[r * s.C + c]; if (x && x.bush === 2) return false; } return true; }); })()"), 'la Scopa colpisce 2 volte: niente cespugli fitti nelle 2 righe')
    pg.evaluate('__v3.start(23)')
    pg.wait_for_selector('#ov.on')
    ok('Jolly' in pg.evaluate('__v3.ov()'), 'nuovo potere al livello 24: Jolly')
    close_ov(pg)
    close_ov(pg)
    pg.evaluate("__v3.power.pick('jolly')")
    ok(pg.evaluate('__v3.state().jolly') and 'jolly' in pg.evaluate("document.querySelector('.piece.aim img').src"), 'Jolly in mano')
    pg.screenshot(path=f'{SHOTS}/a11_jolly.png')
    pg.evaluate('__v3.drop(0)')
    idle(pg)
    ok(not pg.evaluate('__v3.state().jolly') and pg.evaluate('__v3.check()') == [], 'Jolly lasciato')
    ok('Difficile' in pg.evaluate("document.getElementById('lvName').textContent"), 'livello 24 difficile: «Difficile» accanto al nome')

    # livello difficile: bottone rosso con «Difficile» (come Royal Match)
    pg.evaluate('(() => { const P = __v3.P(); P.lvl = 8; __v3.save(); __v3.home(); })()')
    pg.wait_for_timeout(300)
    ok(pg.evaluate("document.getElementById('playBtn').classList.contains('hard')") and 'Difficile' in pg.evaluate('__v3.playBtn()'), 'livello 9: bottone rosso «Livello 9 Difficile»')
    pg.screenshot(path=f'{SHOTS}/a11b_difficile.png')
    pg.evaluate('(() => { const P = __v3.P(); P.lvl = 9; __v3.save(); __v3.home(); })()')
    ok(not pg.evaluate("document.getElementById('playBtn').classList.contains('hard')"), 'livello 10: bottone verde')

    # oggetti speciali: 3 pezzi uguali insieme → l'Ape parte da sola e toglie l'ostacolo più duro (6/12)
    pg.evaluate('__v3.start(19)')
    close_ov(pg)
    pg.evaluate("""(() => { const s = __v3.state(); const b = s.grid.find(x => x && x.bush === 1); s.grid.fill(null); s.grid[6 * s.C + 4] = b;
      s.grid[6 * s.C] = { id: s.nid++, g: 2 }; s.grid[6 * s.C + 2] = { id: s.nid++, g: 2 }; s.cur = 2; __v3.redraw(); })()""")
    m0 = pg.evaluate('__v3.state().moves')
    pg.evaluate('__v3.drop(1)')
    idle(pg)
    ok(pg.evaluate('__v3.state().grid.every(x => !x || !x.bush)') and pg.evaluate('__v3.state().moves') == m0 - 1, '3 pezzi insieme: l\'Ape parte da sola e toglie il cespuglio (1 mossa sola)')
    ok('L\'Ape!' in SPIEGATI, 'la prima Ape ha la sua spiegazione: ' + str(SPIEGATI))
    ok(pg.evaluate('__v3.state().grid[6 * 5 + 1].g') == 3, '3 pezzi insieme: un gradino solo')
    ok(not pg.evaluate('__v3.isSp()') and pg.evaluate('__v3.check()') == [], 'dopo l\'Ape: in mano un pezzo normale, disegno a posto')
    # 8/12, l'utente: "quando faccio un'unione di quattro pezzi, le due api devono essere generate insieme e andare insieme ai propri obiettivi"
    pg.evaluate('__v3.start(19)')
    close_ov(pg)
    pg.evaluate("""(() => { const s = __v3.state(); const b = s.grid.find(x => x && x.bush === 1) || { bush: 1 }; s.grid.fill(null); const C = s.C, put = (r, c, x) => { s.grid[r * C + c] = x; };
      put(6, 4, Object.assign({}, b, { id: s.nid++, bush: 1 })); put(5, 4, Object.assign({}, b, { id: s.nid++, bush: 1 }));
      put(6, 0, { id: s.nid++, g: 5 }); put(6, 1, { id: s.nid++, g: 2 }); put(6, 2, { id: s.nid++, g: 6 }); put(5, 0, { id: s.nid++, g: 2 }); put(5, 2, { id: s.nid++, g: 2 });
      s.cur = 2; __v3.redraw();
      window.__apiMax = 0; window.__apiObs = new MutationObserver(() => { window.__apiMax = Math.max(window.__apiMax, document.querySelectorAll('.spfly').length); });
      window.__apiObs.observe(document.body, { childList: true, subtree: true }); })()""")
    pg.evaluate('__v3.drop(1)')
    idle(pg)
    ok(pg.evaluate('window.__apiMax') == 2, f"4 pezzi insieme: le 2 Api nascono e volano insieme (al massimo {pg.evaluate('window.__apiMax')} in volo insieme)")
    ok(pg.evaluate('__v3.state().grid.every(x => !x || !x.bush)') and pg.evaluate('document.querySelectorAll(".spfly").length') == 0 and pg.evaluate('__v3.check()') == [], '2 Api: tolti tutti e due i cespugli, nessuna Ape rimasta, disegno a posto')
    pg.evaluate('window.__apiObs.disconnect()')
    # 6/12: ogni combo (catena di fusioni) dà 1 moneta che vola alla barra in alto
    pg.evaluate("""(() => { const s = __v3.state(); s.grid.fill(null);
      s.grid[6 * s.C] = { id: s.nid++, g: 3 }; s.grid[5 * s.C] = { id: s.nid++, g: 2 }; s.grid[4 * s.C] = { id: s.nid++, g: 1 }; s.cur = 1; __v3.redraw(); })()""")
    c0 = P(pg, 'P.coins')
    pg.evaluate('__v3.drop(0)')
    idle(pg)
    pg.wait_for_timeout(900)
    ok(P(pg, 'P.coins') == c0 + 2, 'catena da 3 fusioni = 2 combo = 2 monete: ' + str(P(pg, 'P.coins') - c0))
    for k, msg in (('ape', 'l\'Ape lasciata a mano (solo prova)'),):
        pg.evaluate(f"(() => {{ const s = __v3.state(); s.cur = '{k}'; __v3.redraw(); }})()")
        pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
        idle(pg)
        ok(pg.evaluate('__v3.check()') == [] and pg.evaluate('__v3.state().cur') != k, msg + ', disegno a posto')

    # ostacoli nuovi (6/12): formiche, rovi, palude, fuoco, insieme in un livello di prova
    pg.evaluate("""__v3.custom({ spawn: [6, 3, 1], sp: 1, goals: [{ ant: true }, { rovo: true }, { palude: true }],
      map: ['. f . . .', '. 2 . . .', 'r3 1 . x6 .', 's2 3 s . s1'] })""")
    pg.wait_for_timeout(500)
    ok(pg.locator('#pcLay .piece.ant').count() == 1 and pg.locator('#bushLay .bush.rovo').count() == 1 and pg.locator('#bushLay .fire').count() == 1 and pg.locator('#cells div.sw').count() == 3, 'ostacoli nuovi disegnati: formica, rovo, fuoco, 3 caselle di palude')
    ok(pg.locator('#goals .gl').count() == 3 and pg.evaluate('__v3.check()') == [], 'obiettivi formiche, rovi, palude; disegno a posto: ' + str(pg.evaluate('__v3.check()')))
    pg.screenshot(path=f'{SHOTS}/a11e_ostacoli.png')
    k0 = pg.evaluate("[...document.querySelectorAll('#pws img, #goals img')].map(e => (e._old = 1)).length")
    pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
    idle(pg)
    ok(pg.evaluate("[...document.querySelectorAll('#pws img, #goals img')].every(e => e._old)"), 'dopo una mossa poteri e obiettivi non si rifanno (su iPhone lampeggiavano)')
    for _ in range(8):
        if pg.evaluate('__v3.state().done'): break
        pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
        idle(pg)
        ok(pg.evaluate('__v3.check()') == [], 'ostacoli nuovi: disegno a posto dopo una mossa ' + str(pg.evaluate('__v3.check()')))
    close_ov(pg); close_ov(pg, '#giveBtn'); close_ov(pg, '#homeBtn')

    # farfalle, ragnatele, buio con lanterne (6/12): disegno a posto e obiettivi che vanno avanti
    NEW = {
      'farfalle': ("{ spawn: [6, 3, 1], goals: [{ farfalla: true }], map: ['. . . . .', '2 3y 1 . 2', '1 2 3 2y 3'] }", '.piece .bfly', 2),
      'ragnatele': ("{ spawn: [6, 3, 1], goals: [{ ragnatela: true }], map: ['. w . w3 .', '. . . . .', '. . . . .', '2 1 3 . 1'] }", '#webLay .webc', 2),
      'buio': ("{ spawn: [1], goals: [{ lanterna: true }], map: ['. 1 l . .', '2 4 3 4 2'], dark: ['#####', '#####', '#####', '#####', '#####', '.....', '.....'] }", '#lampLay .lamp', 1),
      # 7/12: zolle (dal 50) e massi (dal 75)
      'zolle': ("{ spawn: [6, 3, 1], goals: [{ zolla: true }], map: ['z1 . z2 m z1', '2 3 1 . 3'] }", '#bushLay .bush.zolla', 3),
      'massi': ("{ spawn: [6, 3, 1], goals: [{ zolla: true }], map: ['m z2 . z1 m', '1 3 . 3 2'] }", '#bushLay .rock', 2)}
    for k, (lv, sel, n) in NEW.items():
        pg.evaluate(f'__v3.custom({lv})'); pg.wait_for_timeout(300)
        ok(pg.locator(sel).count() == n and pg.evaluate('__v3.check()') == [], f'{k}: si vedono ({pg.locator(sel).count()}) e il disegno è a posto')
        if k == 'buio': ok(pg.locator('#darkLay .dkc').count() == 25, 'buio: 25 caselle al buio')
        pg.screenshot(path=f'{SHOTS}/a11f_{k}.png')
        for c in ([1, 3, 0, 4] if k == 'buio' else [0, 1, 2, 3, 4, 1, 2, 0]):
            if pg.evaluate('__v3.state().done'): break
            pg.evaluate(f'__v3.drop({c})'); idle(pg); close_ov(pg)
            ok(pg.evaluate('__v3.check()') == [], f'{k}: disegno a posto dopo una mossa ' + str(pg.evaluate('__v3.check()')))
        ok(pg.evaluate('__v3.state().goals[0].got') >= 1, f'{k}: l\'obiettivo va avanti')
        if k == 'massi': ok(pg.locator('#bushLay .rock').count() == 2, 'massi: dopo le mosse sono ancora lì')
        close_ov(pg); close_ov(pg, '#giveBtn'); close_ov(pg, '#homeBtn')

    # 9/12, l'utente: "quando esce stella perché faccio il merge di due alberi stella vorrei che si crei una sorta di onda d'urto che pulisce tutto
    # il tabellone dagli ostacoli (1 solo colpo, non deve toglierlo completamente)": anelli e bagliori, un colpo a ogni ostacolo, disegno a posto
    pg.evaluate("__v3.custom({ spawn: [1], goals: [{ bush: true }], map: ['. . v2 B b', '. B s . v', '. 4y B w b', '. b2 r5 z3 B', '12 1 v m 2'] })"); pg.wait_for_timeout(300)
    pg.evaluate("(() => { __v3.state().cur = 12; __v3.redraw(); })()"); pg.wait_for_timeout(200)
    pg.evaluate("""(() => { window.__wv = 0; window.__keep = [...document.querySelectorAll('#bushLay .bush')].filter(e => !e.classList.contains('rado') && !e.classList.contains('rovo') && !e.classList.contains('zolla'));
      new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.classList && n.classList.contains('swave')) __wv++; }))).observe(document.getElementById('fx'), { childList: true }); })()""")
    pg.evaluate('__v3.drop(0)'); idle(pg)
    wv = pg.evaluate("""(() => { const s = __v3.state(); return [__wv, __keep.length, __keep.every(e => document.contains(e) && e.classList.contains('rado')), s.grid.filter(x => x && x.bush === 2).length,
      document.querySelectorAll('#fx .swave, #fx .sflash, #stage .cglow').length, s.grid.some(x => x && x.g === 12)]; })()""")
    ok(wv[0] >= 1 and wv[1] == 4 and wv[2] and wv[3] == 0 and wv[4] == 0 and not wv[5], f'Stella: onda d\'urto, i cespugli fitti diventano radi (un colpo solo, stessi disegni) {wv}')
    ok(pg.evaluate('__v3.check()') == [], 'Stella: disegno a posto dopo l\'onda ' + str(pg.evaluate('__v3.check()')))
    pg.screenshot(path=f'{SHOTS}/a11g_onda_stella.png')
    close_ov(pg); close_ov(pg, '#giveBtn'); close_ov(pg, '#homeBtn')

    # vasi (livello 25): sulla lastra di pietra, crepe a ogni colpo, obiettivo in alto
    pg.evaluate('__v3.start(24)')
    close_ov(pg)
    ok(pg.locator('#pcLay .piece.vase').count() == 5 and pg.locator('#goals .vaseic').count() == 1, 'livello 25: 5 vasi e l\'obiettivo vasi')
    pg.screenshot(path=f'{SHOTS}/a11d_vasi.png')
    for _ in range(4):
        if pg.evaluate('__v3.state().done'): break
        pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
        idle(pg)
        ok(pg.evaluate('__v3.check()') == [], 'vasi: disegno a posto dopo una mossa')
    if not pg.evaluate('__v3.state().done') and pg.evaluate('__v3.state().grid.some(x => x && x.vase)'):   # a volte le mosse li hanno già rotti tutti
        cell = pg.evaluate("(() => { const s = __v3.state(); const i = s.grid.findIndex(x => x && x.vase); return [Math.floor(i / s.C), i % s.C]; })()")
        v0 = pg.evaluate("__v3.state().goals[0].got")
        pg.evaluate('__v3.P().pw.hammer = 1')
        pg.evaluate("__v3.power.pick('hammer')")
        pg.evaluate(f'__v3.power.at({cell[0]}, {cell[1]})')
        idle(pg)
        ok(pg.evaluate("__v3.state().goals[0].got") > v0 and pg.evaluate('__v3.check()') == [], 'il Martello rompe il vaso')
    close_ov(pg); close_ov(pg, '#giveBtn')

    # +5 mosse a monete, poi si perde una vita (finite le vite infinite)
    pg.evaluate('__v3.time(31 * 60e3)')
    pg.evaluate('__v3.start(12)')
    close_ov(pg)
    pg.evaluate('(() => { __v3.P().coins = 5000; __v3.state().moves = 1; })()')
    pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
    idle(pg)
    pg.wait_for_selector('#ov.on')
    if pg.evaluate('__v3.state().done') == 'moves':
        c0 = P(pg, 'P.coins')
        ok('+5 mosse' in pg.evaluate('__v3.ov()'), '+5 mosse a monete')
        ok(pg.locator('#ov.on #adMoves').count() == 0, 'mosse finite: niente video (7/12, pubblicità spenta)')
        pg.screenshot(path=f'{SHOTS}/a12_perso.png')
        pg.locator('#moreBtn').click()
        ok(P(pg, 'P.coins') == c0 - 900 and pg.evaluate('__v3.state().moves') == 5, '+5 mosse per 900 monete')
        pg.evaluate('__v3.state().moves = 1')
        pg.evaluate('__v3.ads(true)')                                   # 7/12: i video sono spenti; qui si riaccendono per provarli
        pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
        idle(pg)
        pg.wait_for_selector('#ov.on')
    if pg.evaluate('__v3.state().done') == 'moves':
        ok('1.900' in pg.evaluate('__v3.ov()'), 'persa di nuovo: +5 mosse come Royal Match (1.900)')
        # 6/12: un video = +5 mosse, una volta a tentativo
        ok(pg.locator('#ov.on #adMoves').count() == 1, 'mosse finite: anche «Guarda un video · +5 mosse»')
        pg.evaluate("""window.__adCalls = []; window.__adPlug = { requestConsentInfo: async () => ({ canRequestAds: true }), trackingAuthorizationStatus: async () => ({ status: 'authorized' }), initialize: async () => {}, prepareRewardVideoAd: o => { __adCalls.push('prep'); return new Promise(r => setTimeout(r, 700)); }, showRewardVideoAd: async () => { __adCalls.push('show'); return { type: 'Reward', amount: 1 }; } };""")   # 7/12: plugin finto come quello dell'app (il video sta fuori dalla pagina e ci mette 0,7 s a caricarsi)
        pg.locator('#adMoves').click(); pg.wait_for_timeout(350)
        ok(pg.locator('#adMoves.adw .adSpin').count() == 1 and pg.locator('#adMoves').is_disabled(), 'video non ancora pronto: il pulsante dice «Carico il video…» con la rotellina')
        pg.wait_for_timeout(1200)
        ok(pg.evaluate('__v3.state().moves') == 5 and not pg.evaluate("document.getElementById('ov').classList.contains('on')"), 'video guardato: +5 mosse e si torna al gioco (la finestra «Mosse finite» si chiude)')
        pg.evaluate('window.__adPlug = null')
        pg.evaluate('__v3.state().moves = 1')
        pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
        idle(pg)
        pg.wait_for_selector('#ov.on')
    if pg.evaluate('__v3.state().done') == 'moves':
        ok(pg.locator('#ov.on #adMoves').count() == 0, 'il video per le mosse vale una volta a tentativo')
        l0, inf0, inl = P(pg, 'P.lives'), pg.evaluate('__v3.P().inf > __v3.now()'), P(pg, 'P.inLv')
        ok(inf0 or (inl and l0 >= 1), 'durante il livello la vita è solo in gioco, non ancora tolta: ' + str([l0, inl]))
        pg.locator('#giveBtn').click()
        l1 = P(pg, 'P.lives')
        ok(not P(pg, 'P.inLv') and (l1 == l0 if inf0 else l1 == l0 - 1), 'perdere toglie una vita (6/12 notte: come Royal Match, solo se perdi): ' + str([l0, l1]))
        ok(('−1' in pg.evaluate('__v3.ov()')) != inf0, 'Livello perso: −1 vita')
        pg.locator('#homeBtn').click()
        pg.evaluate('__v3.time(30 * 60e3 + 2000)')
        ok(P(pg, 'P.lives') == (l1 if l1 >= 5 else l1 + 1), 'la vita torna dopo 30 minuti (fino a 5): ' + str(P(pg, 'P.lives')))
    # 6/12 notte: iniziare non costa; uscire o chiudere l'app a metà livello sì
    pg.evaluate('(() => { const P = __v3.P(); P.lives = 5; P.inf = 0; P.livesAt = __v3.now(); __v3.save(); __v3.home(); })()'); pg.wait_for_timeout(200)
    pg.locator('#playBtn').click(); pg.wait_for_selector('#game.on'); pg.wait_for_timeout(300); close_ov(pg)
    ok(P(pg, 'P.lives') == 5 and P(pg, 'P.inLv') > 0, 'iniziare un livello non toglie la vita')
    pg.locator('#backBtn').click(); pg.wait_for_timeout(200)
    ok('Perderai una vita' in pg.evaluate('__v3.ov()'), 'uscire: «Perderai una vita»')
    pg.locator('#yBtn').click(); pg.wait_for_selector('#home.on')
    ok(P(pg, 'P.lives') == 4 and not P(pg, 'P.inLv'), 'uscire dal livello toglie una vita')
    pg.evaluate('(() => { const P = __v3.P(); P.lives = 5; P.inLv = 7; __v3.save(); })()')   # chiusa nel livello 7 senza partita salvata (versione vecchia)
    pg2 = pg.context.new_page(); pg2.goto(pg.url); pg2.wait_for_selector('#home.on'); pg2.wait_for_timeout(400)
    ok(P(pg2, 'P.lives') == 4 and not P(pg2, 'P.inLv') and ['lx', 7] in pg2.evaluate('window.__reg || []'), 'app chiusa a metà livello senza partita salvata: la vita scende')
    pg2.close(); pg.evaluate('(() => { const P = __v3.P(); P.inLv = 0; __v3.save(); })()')
    # 6/12 notte, come Royal Match: chiudendo l'app a metà livello si riprende esattamente da lì, senza perdere la vita
    pg.evaluate('(() => { const P = __v3.P(); P.lives = 5; P.inf = 0; P.livesAt = __v3.now(); __v3.save(); __v3.home(); })()'); pg.wait_for_timeout(200)
    pg.locator('#playBtn').click(); pg.wait_for_selector('#game.on'); pg.wait_for_timeout(300); close_ov(pg); close_ov(pg)
    pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})'); idle(pg)
    pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})'); idle(pg)
    GS = "(() => { const s = __v3.state(); return [s.moves, s.cur, s.next, s.grid.map(x => x ? (x.g || Object.keys(x).join('')) : '.').join(' '), s.goals.map(g => g.got).join(',')]; })()"
    st0, lv0 = pg.evaluate(GS), pg.evaluate('__v3.lvI()')
    pg2 = pg.context.new_page(); pg2.goto(pg.url); pg2.wait_for_selector('#game.on'); pg2.wait_for_timeout(500)
    ok(pg2.evaluate(GS) == st0 and pg2.evaluate('__v3.lvI()') == lv0, 'riaprendo si riprende lo stesso livello, uguale: ' + str(pg2.evaluate(GS)[:3]) + ' / ' + str(st0[:3]))
    ok(P(pg2, 'P.lives') == 5 and P(pg2, 'P.inLv') == lv0 + 1 and ['lr', lv0 + 1, st0[0]] in pg2.evaluate('window.__reg || []'), 'partita ripresa: la vita resta in gioco, non scende')
    col = pg2.evaluate(GREEDY); pg2.evaluate(f'__v3.drop({col})'); idle(pg2)
    pg.bring_to_front(); pg.evaluate(f'__v3.drop({col})'); idle(pg); pg2.bring_to_front()
    ok(pg2.evaluate(GS) == pg.evaluate(GS), 'la partita ripresa va avanti con gli stessi pezzi: ' + str(pg2.evaluate(GS)) + ' / ' + str(pg.evaluate(GS)))
    pg2.locator('#backBtn').click(); pg2.wait_for_timeout(200); pg2.locator('#yBtn').click(); pg2.wait_for_selector('#home.on')
    ok(P(pg2, 'P.lives') == 4 and pg2.evaluate("localStorage.getItem('semeV3.lv')") is None, 'uscendo dalla partita ripresa la vita scende e la partita salvata sparisce')
    pg2.close()
    pg.locator('#backBtn').click(); pg.wait_for_timeout(200); pg.locator('#yBtn').click(); pg.wait_for_selector('#home.on')
    # vite finite
    pg.evaluate('(() => { const P = __v3.P(); P.lives = 0; P.livesAt = __v3.now(); __v3.home(); })()')
    pg.evaluate('__v3.time(0)')
    pg.wait_for_timeout(1200)
    ok(pg.evaluate("document.getElementById('playBtn').classList.contains('off') && !!document.querySelector('#playBtn img[src*=vita]')") and ':' in pg.evaluate('__v3.playBtn()'), 'pulsante senza vite: cuore e tempo: ' + pg.evaluate('__v3.playBtn()'))
    pg.evaluate('__v3.ads(false)'); pg.locator('#playBtn').click()
    pg.wait_for_selector('#ov.on #goSerra')
    ok(pg.locator('#ov.on #adLife').count() == 0, 'vite finite: niente video (7/12, pubblicità spenta)')
    close_ov(pg); pg.evaluate('__v3.ads(true)')
    pg.locator('#playBtn').click()
    pg.wait_for_selector('#ov.on #goSerra')
    ok(pg.locator('#ov.on #refBtn').count() == 1 and '900' in pg.locator('#refBtn').inner_text(), 'vite finite: ricarica a 900 monete')
    pg.screenshot(path=f'{SHOTS}/a13_vite_finite.png')
    pg.locator('#adLife').click()                                       # 6/12: un video = +1 vita
    pg.wait_for_selector('#adX:not([disabled])', timeout=5000)
    pg.locator('#adX').click()
    pg.wait_for_timeout(300)
    ok(P(pg, 'P.lives') == 1, 'vite finite: un video = +1 vita')
    # 7/12: nell'app il video sta fuori dalla pagina: dopo il premio la finestra «Vite finite» si deve chiudere
    pg.evaluate("""(() => { const P = __v3.P(); P.lives = 0; P.livesAt = __v3.now(); __v3.home(); window.__adCalls = []; window.__adPlug = { requestConsentInfo: async () => ({ canRequestAds: true }), trackingAuthorizationStatus: async () => ({ status: 'authorized' }), initialize: async () => {}, prepareRewardVideoAd: o => { __adCalls.push('prep'); return new Promise(r => setTimeout(r, 700)); }, showRewardVideoAd: async () => { __adCalls.push('show'); return { type: 'Reward', amount: 1 }; } }; })()"""); pg.wait_for_timeout(300)
    pg.locator('#playBtn').click(); pg.wait_for_selector('#ov.on #adLife')
    pg.locator('#adLife').click(); pg.wait_for_timeout(1300)            # primo video dell'app: consenso, avvio, caricamento
    pg.evaluate('(() => { const P = __v3.P(); P.lives = 0; P.livesAt = __v3.now(); __v3.home(); window.__adCalls = []; })()'); pg.wait_for_timeout(300)
    pg.locator('#playBtn').click(); pg.wait_for_selector('#ov.on #adLife')
    pg.wait_for_timeout(1000)                                           # 7/12: intanto il video della vita si è già caricato
    calls0 = pg.evaluate('__adCalls.slice()')
    pg.locator('#adLife').click(); pg.wait_for_timeout(250)
    ok(P(pg, 'P.lives') == 1 and not pg.evaluate("document.getElementById('ov').classList.contains('on')"), 'video dell\'app per la vita: +1 vita e la finestra si chiude')
    ok(calls0 == ['prep'] and pg.evaluate('__adCalls.slice()') == ['prep', 'show'], 'il video della vita era già caricato: parte subito ' + str(pg.evaluate('__adCalls.slice()')))
    pg.evaluate('window.__adPlug = null')
    pg.evaluate('(() => { const P = __v3.P(); P.lives = 0; P.livesAt = __v3.now(); __v3.home(); })()')
    pg.wait_for_timeout(300)
    pg.locator('#playBtn').click()
    pg.wait_for_selector('#ov.on #goSerra')
    pg.locator('#goSerra').click()
    ok(pg.evaluate('__v3.scr()') == 'serraScr', 'dalle vite finite si va nella Serra')
    pg.screenshot(path=f'{SHOTS}/a14_serra2.png')
    # ---------- gioco completo: schede, missioni del giorno, collezione, shop, classifica, impostazioni ----------
    pg.evaluate('__v3.home()')
    pg.wait_for_timeout(300)
    ok(pg.locator('#tabs').is_visible() and pg.locator('#tabs button').count() == 5, 'schede in basso sulla mappa')
    pg.locator('#tabs [data-tab="questScr"]').click()
    ok(pg.locator('#questBody .qt').count() == 4, 'missioni del giorno: 3 + il forziere del giorno')
    t0 = pg.evaluate('__v3.dailyState().tasks[0]')
    pg.evaluate(f"__v3.daily('{t0['id']}', {t0['n']})")
    ok(pg.evaluate("document.querySelector('#tabs [data-tab=questScr]').classList.contains('badge')"), 'pallino su Missioni quando c\'è un premio')
    pg.evaluate("__v3.tab('questScr')")
    pg.screenshot(path=f'{SHOTS}/b1_missioni.png')
    c0, ch0, e0 = P(pg, 'P.coins'), P(pg, 'P.ch'), pg.evaluate(SB_E)
    pg.locator('#questBody [data-q="0"]').click(force=True)
    ok((P(pg, 'P.coins') > c0 or pg.evaluate(SB_E) > e0) and P(pg, 'P.ch') == ch0 and pg.evaluate('__v3.dailyState().tasks[0].got'), 'premio della missione del giorno preso (le cariche sulla Scacchiera, 8/12)')
    ok(pg.locator('#questBody .qt.bonus img.chest[src*="forziere.webp"]').count() == 1 and pg.locator('#questBody .qt.bonus button[disabled]').count() == 1, 'forziere del giorno chiuso finché mancano missioni')
    for i in (1, 2):
        t = pg.evaluate(f'__v3.dailyState().tasks[{i}]'); pg.evaluate(f"__v3.daily('{t['id']}', {t['n']})")
        pg.evaluate("__v3.tab('questScr')"); pg.locator(f'#questBody [data-q="{i}"]').click(force=True)
    ok(pg.locator('#questBody .qt.bonus.ready [data-q="b"]').count() == 1, 'forziere pronto con le 3 missioni prese')
    pg.screenshot(path=f'{SHOTS}/b1b_forziere.png')
    c0, e0 = P(pg, 'P.coins'), pg.evaluate(SB_E); pg.locator('#questBody [data-q="b"]').click(force=True)
    ok(P(pg, 'P.coins') == c0 + 100 and pg.evaluate(SB_E) == e0 + 5 and pg.evaluate('__v3.dailyState().bonus') and pg.locator('#questBody img.chest[src*="forziere_aperto"]').count() == 1, 'forziere aperto: +100 monete e 5 cariche sulla Scacchiera')
    pg.locator('#tabs [data-tab="collScr"]').click()
    pg.locator('#collBody [data-ct="obj"]').click()
    ok(pg.locator('#collBody .cg div').count() == 12 and pg.locator('#collBody .cg div:not(.no)').count() >= 5, 'collezione, Oggetti: 12 pezzi (scoperti fino alla Pianta fiorita)')
    pg.locator('#collBody [data-ct="sp"]').click()
    ok(pg.locator('#collBody .cg div').count() == 12 and pg.locator('#collBody h3').count() == 3, 'collezione, Speciali: cuori, fulmini e monete (12 premi)')
    # Scalata del mese (6/12): ogni fusione conta, 30 premi base e 30 Pro; il Pro dà 8 vite e 15 cariche
    pg.evaluate("(() => { const P = __v3.P(); P.pass = null; P.ch = 3; __v3.save(); __v3.home(); })()"); pg.wait_for_timeout(300)
    ok(txt('passN') == '1' and pg.locator('#passDot.on').count() == 1, 'Scalata: si parte dal gradino 1 col primo premio da prendere: ' + txt('passN'))
    pg.evaluate("(() => { const P = __v3.P(); P.pass.pts = 100; __v3.home(); })()"); pg.wait_for_timeout(300)
    ok(txt('passN') == '2', 'Scalata: 100 fusioni = gradino 2 (8/12: fusioni raddoppiate, prima gradino 4): ' + txt('passN'))
    pg.evaluate("(() => { const P = __v3.P(); P.pass.pts = 200; __v3.home(); })()"); pg.wait_for_timeout(300)
    ok(txt('passN') == '4' and pg.locator('#passDot.on').count() == 1, 'Scalata: 200 fusioni = gradino 4, pallino rosso: ' + txt('passN'))
    pg.locator('#passBtn').click(); pg.wait_for_timeout(400)
    ok(pg.locator('#psInfo.on .piSt').count() == 3, 'Scalata: la prima volta si apre la spiegazione (tre passi)')
    box = pg.evaluate("(() => { const r = document.querySelector('#psInfo .piIn').getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; })()")
    ok(box[0] >= 0 and box[1] <= box[2], 'Scalata: la spiegazione sta tutta nello schermo')
    pg.screenshot(path=f'{SHOTS}/b2a_scalata_info.png')
    pg.locator('#psInfo').click(); pg.wait_for_timeout(200)
    ok(pg.locator('#psInfo.on').count() == 0, 'Scalata: un tocco chiude la spiegazione')
    # 8/12, l'utente: "come premio metti solo oggetti energia che se reclami vanno nel tabellone, da 1 2 5 10": si prendono sempre
    ok(pg.locator('#passBody .psR').count() == 60 and pg.locator('#passBody .psR.ok').count() == 4 and 'premio_e2' in pg.locator('#passBody .psR[data-k="1"][data-pro="0"] img.ic').get_attribute('src'),
       'Scalata: 60 premi, 4 da prendere; al 2 un oggetto energia da 2')
    ch0, e0 = P(pg, 'P.ch'), pg.evaluate(SB_E); pg.locator('#passBody .psR[data-k="1"][data-pro="0"]').click(force=True); pg.wait_for_timeout(900)
    ok(P(pg, 'P.ch') == ch0 and pg.evaluate(SB_E) == e0 + 2 and 'Scacchiera' in pg.locator('#toast').inner_text(), 'Scalata: l\'oggetto energia da 2 va sulla Scacchiera (le cariche restano)')
    pg.evaluate("document.querySelectorAll('#passHead > *, #passBody .psRow').forEach(e => { e._old = 1; })")
    c0 = P(pg, 'P.coins'); pg.locator('#passBody .psR.ok').first.click(force=True); pg.wait_for_timeout(300)
    ok(P(pg, 'P.coins') == c0 + 50 and pg.locator('#passBody .psR.got').count() == 2, 'Scalata: primo premio, +50 monete')
    kept = pg.evaluate("[document.querySelector('#passHead .psHero')._old === 1, [...document.querySelectorAll('#passBody .psRow')].filter(e => !e._old).length]")
    ok(kept[0] and kept[1] == 1, f'Scalata: dopo un premio si rifà solo la sua riga, la testata resta ({kept}) (7/12: «sbarbellio»)')
    pg.screenshot(path=f'{SHOTS}/b2b_scalata.png')
    pg.locator('#psBuy').click(force=True); pg.wait_for_timeout(300)
    ok(pg.locator('#ov.on #psPay').count() == 1, 'Scalata: Attiva mostra la Pro col prezzo')
    pg.screenshot(path=f'{SHOTS}/b2c_scalata_pro.png')
    pg.locator('#psPay').click(); pg.wait_for_timeout(300); close_ov(pg)
    ok(P(pg, 'P.pass.pro') and P(pg, 'P.lives') == 8 and P(pg, 'P.ch') >= 15 and pg.locator('#passBody .psR.pro.ok').count() == 4, 'Scalata Pro: 8 vite, 15 cariche, premi Pro sbloccati')
    e0 = pg.evaluate(SB_E); pg.locator('#passBody .psR[data-k="3"][data-pro="1"]').click(force=True); pg.wait_for_timeout(900)
    ok(pg.evaluate(SB_E) == e0 + 5, 'Scalata Pro: l\'oggetto energia da 5 va sulla Scacchiera')
    # scrigno dell'ultimo gradino: toccandolo si vede cosa c'è dentro; cassaforte piena a fine mese con la Pro
    pg.evaluate("document.querySelector('#passBody .psR.chest.pro').click()"); pg.wait_for_timeout(300)
    ok('Scrigno Pro' in pg.evaluate('__v3.ov()') and '1.500' in pg.evaluate('__v3.ov()') and 'Mancano' in pg.evaluate('__v3.ov()'), 'Scalata: lo scrigno mostra cosa contiene: ' + pg.evaluate('__v3.ov()'))
    pg.evaluate("document.querySelector('#ov.on #okBtn').click()")
    ok(pg.locator('#psVault').count() == 1 and '0 / 3.000' in txt('psVault'), 'Scalata: cassaforte in fondo, vuota: ' + txt('psVault'))
    c0 = P(pg, 'P.coins')
    pg.evaluate("(() => { const P = __v3.P(); P.pass.pts = 3364 + 176 * 7 + 10; __v3.home(); P.pass.m = '2000-01'; P.pass.pro = true; __v3.home(); })()"); pg.wait_for_timeout(200)
    ok(P(pg, 'P.coins') == c0 + 700 and P(pg, 'P.vaultPay.v') == 700, 'Scalata: a fine mese con la Pro la cassaforte dà 700 monete (7 gradini in più)')
    pg.evaluate("document.getElementById('passBtn').click()"); pg.wait_for_timeout(300)
    ok('+700' in pg.evaluate('__v3.ov()'), 'Scalata: la finestra della cassaforte: ' + pg.evaluate('__v3.ov()'))
    pg.evaluate("document.querySelector('#ov.on #okBtn').click(); __v3.home()")
    pg.evaluate("(() => { const P = __v3.P(); P.pass.m = '2000-01'; P.pass.pro = true; __v3.home(); })()")
    ok(not P(pg, 'P.pass.pro') and P(pg, 'P.pass.pts') == 0, 'Scalata: il mese dopo si riparte e il Pro finisce')
    pg.evaluate("(() => { const P = __v3.P(); P.lives = 5; __v3.save(); })()")
    pg.screenshot(path=f'{SHOTS}/b2_collezione.png')
    pg.locator('#tabs [data-tab="shopScr"]').click()
    heads = pg.evaluate("[...document.querySelectorAll('#shopBody h3')].map(e => e.textContent)")
    ok(pg.locator('#shopBody .si').count() == 13 and 'Ricariche' in heads and 'Vite' not in heads and 'Cariche' not in heads and pg.locator('[data-s="e2"]').count() == 0,
       'shop: 13 offerte, vite e cariche insieme in «Ricariche», niente +30 (8/12) ' + str(heads))
    ok(pg.locator('[data-s="e1"][disabled]').count() == 1 and pg.locator('[data-s="v5"][disabled]').count() == 1, 'Ricariche: con vite e cariche non si comprano')
    pg.screenshot(path=f'{SHOTS}/b3_shop.png')
    c0 = P(pg, 'P.coins'); pg.locator('[data-s="m1"]').click()
    ok(P(pg, 'P.coins') == c0 + 1000, 'shop: 1.000 monete (soldi veri finti, gratis nella prova)')
    pg.evaluate("(() => { const P = __v3.P(); P.ch = 0; P.chAt = __v3.now(); P.lives = 0; P.livesAt = __v3.now(); P.inf = 0; })()")
    pg.locator('#tabs [data-tab="collScr"]').click(); pg.locator('#tabs [data-tab="shopScr"]').click()
    ok('+5' in pg.evaluate("document.querySelector('[data-s=\"v5\"]').closest('.si').innerText") and pg.locator('[data-s="v5"]:not([disabled])').count() == 1, 'Ricariche: a 0 vite la ricarica (+5) si compra')
    c0 = P(pg, 'P.coins'); pg.locator('[data-s="v5"]').click()
    ok(P(pg, 'P.lives') == 5 and P(pg, 'P.coins') < c0 and pg.locator('[data-s="v5"][disabled]').count() == 1, 'Ricariche: +5 vite, poi il pulsante si spegne')
    ch0, c0 = P(pg, 'P.ch'), P(pg, 'P.coins'); pg.locator('[data-s="e1"]').click()
    ok(P(pg, 'P.ch') == ch0 + 10 and P(pg, 'P.coins') == c0 - 300, 'kit energia: a 0 cariche +10 cariche per 300 monete')
    j0 = P(pg, 'P.pw.jolly'); pg.locator('[data-s="b1"]').click()
    ok(P(pg, 'P.pw.jolly') == j0 + 1 and P(pg, 'P.inf') > pg.evaluate('__v3.now()'), 'pacchetto: monete, poteri, vite infinite')
    pg.locator('#tabs [data-tab="rankScr"]').click()
    t = pg.locator('#rankBody').inner_text()
    ok('Settimanale' in t and 'Generale' in t and '⏱' in t and pg.locator('.rkTabs button.on').inner_text() == 'Settimanale', 'classifica: si apre sul torneo della settimana: ' + t[:80])
    ok(P(pg, 'P.wkPts') >= 1 and P(pg, 'P.wk').startswith('w'), 'le stelle prese contano per la settimana: ' + str(P(pg, 'P.wkPts')))
    pg.screenshot(path=f'{SHOTS}/b4_settimana.png')
    pg.locator('.rkTabs [data-rk="all"]').click()
    pg.wait_for_timeout(200)
    ok(pg.locator('.rkTabs button.on').inner_text() == 'Generale', 'classifica: «Generale» = quella di prima')
    pg.screenshot(path=f'{SHOTS}/b4_classifica.png')
    pg.evaluate("(() => { const P = __v3.P(); P.name = ''; delete P.nameAgain; })()"); pg.locator('.rkTabs [data-rk="wk"]').click(); pg.wait_for_timeout(200)
    ok(pg.locator('#rankBody .rkName').count() == 1, 'classifica senza nome: chiede il nome')
    pg.locator('#gear').click()
    ok(pg.locator('#set').is_visible() and pg.locator('#pfName').count() == 1, 'impostazioni: profilo')
    nfr = pg.locator('.pfFrames button').count(); own = pg.evaluate("(() => { const P = __v3.P(); return 3 + (P.frames || []).filter(k => ![0, 1, 3].includes(k)).length; })()")
    ok(nfr == own and pg.locator('.pfFrames .lk').count() == 0, f'profilo: solo le cornici sbloccate ({nfr}, attese {own}), niente lucchetti')
    pg.screenshot(path=f'{SHOTS}/b5_profilo.png')
    pg.locator('.setTabs [data-st="info"]').click()
    ok('versione' in pg.locator('#ver').inner_text(), 'impostazioni: info con la versione')
    pg.evaluate("__v3.P().name = 'Prova'")
    pg.locator('#setX').click(); pg.wait_for_timeout(200)
    ok(pg.locator('#rankBody .rkName').count() == 0, 'nome messo e Impostazioni chiuse: la classifica non lo chiede più, subito')
    pg.evaluate("(() => { const P = __v3.P(); P.name = ''; P.nameAgain = 'Prova'; })()"); pg.locator('.rkTabs [data-rk="all"]').click(); pg.wait_for_timeout(200)
    ok(pg.locator('#rankBody .rkName').count() == 0, 'nome che si sta riprendendo: niente «Il tuo nome?»')
    pg.evaluate("(() => { const P = __v3.P(); delete P.nameAgain; })()")
    # 6/12 notte: «come faccio ad essere sia al 2° che al 4° posto?» → un nome compare una volta sola (l'altra riga è di un vecchio account)
    pg.evaluate("__v3.fakeRank([{uid:'a',name:'Dav',pts:50,at:1},{uid:'b',name:'Lu',pts:40,at:1},{uid:'c',name:'Mia',pts:35,at:1},{uid:'d',name:'dav',pts:30,at:1},{uid:'e',name:'Zed',pts:20,at:1}],"
                " [{uid:'a',name:'Dav',lvl:20,st:20},{uid:'b',name:'Lu',lvl:15,st:15},{uid:'d',name:'dav',lvl:10,st:10}])"); pg.wait_for_timeout(200)
    t = pg.locator('#rankBody').inner_text().lower()
    ok(pg.locator('#rankBody .rk').count() == 2 and t.count('dav') == 1, 'classifica generale: lo stesso nome una volta sola')
    pg.locator('.rkTabs [data-rk="wk"]').click(); pg.wait_for_timeout(200)
    t = pg.locator('#rankBody').inner_text().lower()
    ok(pg.locator('#rankBody .rk').count() == 1 and t.count('dav') == 1 and 'zed' in t, 'torneo: lo stesso nome una volta sola, chi era 5° sale al 4°')
    # 10/12 (Apple, regola 1.2 sui contenuti degli utenti): toccando un altro giocatore si apre la sua scheda con «Segnala nome» e «Blocca»
    pg.locator('#rankBody .rk[data-pl="e"] .nm').click(); pg.wait_for_timeout(250)
    t = pg.evaluate('__v3.ov()')
    ok('Zed' in t and pg.locator('#ov.on #repBtn').count() == 1 and pg.locator('#ov.on #blkBtn').count() == 1, 'tocco su un giocatore: scheda con Segnala e Blocca: ' + t[:60])
    pg.screenshot(path=f'{SHOTS}/b4b_giocatore.png')
    pg.locator('#ov.on #repBtn').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate("(window.__reg || []).some(e => e[0] === 'rep' && e[1] === 'e' && e[2] === 'Zed')") and 'Segnalazione inviata' in pg.locator('#toast').inner_text()
       and not pg.locator('#ov.on').count(), 'Segnala: la segnalazione va nel registro delle partite')
    pg.locator('#rankBody .pd[data-pl="b"] .chest').click(); pg.wait_for_timeout(250)
    ok('Lu' not in pg.evaluate('__v3.ov()') and pg.locator('#ov.on .gifts').count() == 1, 'podio: lo scrigno mostra ancora il premio (non la scheda)')
    pg.locator('#ov.on #okBtn').click(); pg.wait_for_timeout(150)
    pg.locator('#rankBody .pd[data-pl="b"] .avm').click(); pg.wait_for_timeout(250)
    ok('Lu' in pg.evaluate('__v3.ov()'), 'tocco sul podio (avatar): scheda del giocatore')
    pg.locator('#ov.on #blkBtn').click(); pg.wait_for_timeout(200)
    ok('Bloccare Lu?' in pg.evaluate('__v3.ov()'), 'Blocca: chiede conferma')
    pg.screenshot(path=f'{SHOTS}/b4c_blocca.png')
    pg.locator('#ov.on #yBtn').click(); pg.wait_for_timeout(250)
    ok(P(pg, 'P.blk && P.blk.b') == 'Lu' and pg.locator('#rankBody [data-pl="b"]').count() == 0 and pg.locator('#rankBody [data-pl="e"]').count() == 1,
       'bloccato: sparisce dal torneo (gli altri restano)')
    pg.locator('.rkTabs [data-rk="all"]').click(); pg.wait_for_timeout(200)
    ok(pg.locator('#rankBody [data-pl="b"]').count() == 0 and pg.locator('#rankBody [data-pl="a"]').count() == 1, 'bloccato: sparisce anche dalla classifica generale')
    ok(pg.locator('#rankBody .rk.me[data-pl]').count() == 0, 'la propria riga non si tocca')
    pg.locator('#gear').click(); pg.wait_for_timeout(200)
    ok('Lu' in pg.locator('.pfBlk').inner_text(), 'Profilo: «Giocatori bloccati» con Lu')
    pg.screenshot(path=f'{SHOTS}/b4d_bloccati.png')
    pg.locator('.pfBlk [data-unblk="b"]').click(); pg.wait_for_timeout(150)
    ok(not P(pg, 'P.blk.b') and pg.locator('.pfBlk').count() == 0, 'Sblocca: torna come prima')
    # filtro dei nomi: offensivi no (anche scritti coi numeri o allungati), nomi normali sì
    ok(pg.evaluate("['cazzo', 'Str0nz0', 'fuuuck', 'Marco_culo', 'nazi', 'merda99'].every(n => __v3.nameBad(n))"), 'filtro: i nomi offensivi si fermano')
    ok(pg.evaluate("!['Massimo', 'Cassandra', 'Figaro', 'Penelope', 'Yamashita', 'Assunta', 'Scopa', 'Fagotto', 'Davide'].some(n => __v3.nameBad(n))"), 'filtro: i nomi normali passano')
    n0 = P(pg, 'P.name'); pg.fill('#pfName', 'Str0nzo'); pg.locator('#pfSave').click(); pg.wait_for_timeout(150)
    ok(P(pg, 'P.name') == n0 and 'non si può usare' in pg.locator('#toast').inner_text(), 'Profilo: un nome offensivo non si salva')
    pg.locator('#setX').click(); pg.wait_for_timeout(200)
    pg.evaluate("__v3.fakeRank([{uid:'x',name:'Merdaccia',pts:60,at:1}], [{uid:'x',name:'Merdaccia',lvl:30,st:30}])"); pg.wait_for_timeout(200)
    t = pg.locator('#rankBody').inner_text()
    ok('Merdaccia' not in t and 'Giocatore' in t, 'un nome offensivo già in classifica si vede come «Giocatore»')
    pg.locator('#tabs [data-tab="home"]').click()
    ok(pg.evaluate('__v3.scr()') == 'home', 'la scheda Home riporta alla Home')
    # minigioco a monete quando non è gratis
    pg.evaluate("(() => { const P = __v3.P(); P.mgAt = __v3.now() + 3600e3; P.coins = 1000; P.ch = 0; P.chAt = __v3.now(); })()")   # cariche finite (8/12)
    pg.evaluate('__v3.mg.open()')
    pg.wait_for_selector('#mg.on [data-mg="pay"]')
    c0 = P(pg, 'P.coins'); a0 = P(pg, 'P.mgAt')
    pg.locator('[data-mg="pay"]').click()
    pg.wait_for_timeout(300)
    ok(pg.evaluate('__v3.mg.playing()') and P(pg, 'P.coins') == c0 - 900 and P(pg, 'P.mgAt') == a0, 'minigioco rigiocato subito per 900 monete (il giro gratis resta dov\'era)')
    pg.evaluate('__v3.mg.score(0)')
    pg.wait_for_selector('[data-mg="take"]', timeout=8000)
    pg.locator('[data-mg="take"]').click()
    ok(not errs, f'nessun errore: {errs}')
    ctx.close()

    # ---------- salvataggio di prima del puzzle (mappa a sezioni): pezzi scoperti e stelle tornano ----------
    ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); watch(pg)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    ctx.add_init_script("""if (!sessionStorage.getItem('vecchio')) { sessionStorage.setItem('vecchio', '1'); localStorage.setItem('semeV3.gioco', JSON.stringify({ v: 1, g: 'V3', lvl: 20, stars: 3, st: 20, coins: 2000, lives: 5, livesAt: Date.now(), ch: 10, chAt: Date.now(),
        sec: 1, mis: { 0: true, 1: true, 2: true, 3: true }, found0: true, serra: null, pw: { hammer: 1, broom: 1, jolly: 1 }, pwOn: { hammer: 1, broom: 1, jolly: 1 }, hints: {}, top: 5 })); }""")
    pg.goto(BASE + '?fast=1&seed=3')
    pg.wait_for_selector('#home.on'); pg.wait_for_timeout(500)
    ok(P(pg, 'P.sk') == 1 and P(pg, 'P.stars') == 20 and P(pg, 'P.sec') is None and P(pg, 'P.pz.order.length') == 24, 'salvataggio di prima: Pianta fiorita scoperta, 20 stelle per i pacchetti, puzzle nuovo')
    ok(pg.evaluate('__v3.playBtn()').startswith('Livello 21') and txt('packTag') == 'Apri!', 'salvataggio di prima: livello 21 aperto, pacchetto pronto')
    ok(pg.evaluate('__v3.serra.get().k') == 0 and pg.evaluate('__v3.serra.get().done'), 'salvataggio di prima: tavola della Pianta fiorita già fatta')
    # arrivati al livello 101 serve il Cespuglietto fiorito: si apre la tavola dopo, coi pezzi e i premi di quella vecchia (7/12, come la v2)
    pg.evaluate("(() => { const g = __v3.serra.get(); const e = g.grid.map((x, i) => x ? -1 : i).filter(i => i >= 0); g.grid[e[0]] = { id: 990, rw: 'M', t: 2 }; g.grid[e[1]] = { id: 991, g: 4 }; g.grid[e[2]] = { id: 992, g: 3 }; __v3.save(); })()")
    n_old = pg.evaluate('__v3.serra.get().grid.filter(x => x).length')
    c0 = P(pg, 'P.coins')
    pg.evaluate("(() => { const P = __v3.P(); P.lvl = 100; __v3.save(); __v3.home(); })()")
    ok(pg.evaluate('__v3.playBtn()').startswith('Livello 101') and pg.evaluate("document.getElementById('playBtn').classList.contains('off')"), 'livello 101 chiuso finché non si scopre il Cespuglietto fiorito')
    pg.evaluate('(() => { const P = __v3.P(); P.ch = 99; __v3.serra.open(); })()')
    pg.wait_for_timeout(600)
    g1 = pg.evaluate('(() => { const g = __v3.serra.get(); return { k: g.k, m2: g.grid.some(x => x && !x.bush && x.rw === "M" && x.t === 2), g4: g.grid.some(x => x && !x.bush && x.g === 4), n: (g.carried || []).length + g.queue.length, saved: (__v3.P().serra || {}).k }; })()')
    ok(g1['k'] == 1 and g1['saved'] == 1 and P(pg, 'P.coins') == c0, 'Scacchiera: tavola del Cespuglietto fiorito, le monete non si incassano da sole: ' + str(g1))
    ok(g1['m2'] and g1['g4'] and g1['n'] == n_old, f'pezzi e premi della tavola vecchia portati nella nuova ({g1["n"]} di {n_old}, anche quelli sotto il cespuglio)')
    pg.screenshot(path=f'{SHOTS}/c0_tavola_nuova_coi_pezzi.png')
    steps = 0
    while not pg.locator('#ov.on').count() and steps < 300:
        pg.evaluate(SOLVE_SERRA)
        steps += 1
    pg.wait_for_selector('#ov.on')
    ok('Hai scoperto il Cespuglietto fiorito' in pg.evaluate('__v3.ov()') and P(pg, 'P.sk') == 2, 'Scacchiera: ' + pg.evaluate('__v3.ov()'))
    pg.locator('#okBtn').click()
    pg.wait_for_selector('#home.on'); pg.wait_for_timeout(300)
    ok(not pg.evaluate("document.getElementById('playBtn').classList.contains('off')"), 'livello 101 aperto')
    pg.locator('#playBtn').click()
    pg.wait_for_selector('#ov.on')
    if 'Nuovo potere' in pg.evaluate('__v3.ov()'):                       # salvataggio di prima: le Cesoie si sbloccano al primo livello giocato
        pg.locator('#ov.on #okBtn').click(); pg.wait_for_selector('#ov.on')
    ok('Cespuglietto fiorito' in pg.evaluate('__v3.ov()'), 'livello 101: spiegazione del pezzo nuovo: ' + pg.evaluate('__v3.ov()'))
    pg.screenshot(path=f'{SHOTS}/c1_livello101.png')
    ok(not errs, f'salvataggio di prima: nessun errore {errs}')
    ctx.close()

    # ---------- 7/12: tavola nuova con più pezzi di quanti ne stanno: coda sul pulsante, gratis ----------
    ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); watch(pg)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?fast=1&seed=3')
    pg.wait_for_selector('#home.on'); pg.wait_for_timeout(300)
    pg.evaluate("(() => { const P = __v3.P(); P.sk = 1; P.lvl = 30; const g = __v3.serra.get(); for (let i = 0; i < 30; i++) if (!g.grid[i] || !g.grid[i].bush) g.grid[i] = { id: 700 + i, g: 1 + i % 4 }; __v3.save(); })()")
    n_old = pg.evaluate('__v3.serra.get().grid.filter(x => x).length')
    pg.evaluate("(() => { const P = __v3.P(); P.lvl = 100; P.ch = 0; __v3.save(); __v3.serra.open(); })()")
    pg.wait_for_timeout(900)
    q = pg.evaluate('__v3.serra.get().queue.length')
    ok(q > 0 and pg.evaluate('(__v3.serra.get().carried || []).length') + q == n_old, f'in coda {q} pezzi (in tutto {n_old})')
    ok(pg.evaluate("document.getElementById('genBtn').classList.contains('queue')") and txt('genN') == str(q) and 'mondo1/A' in pg.evaluate("document.getElementById('genImg').src"), 'sul pulsante il prossimo pezzo in coda e quanti sono')
    pg.screenshot(path=f'{SHOTS}/c0b_coda_sul_pulsante.png')
    # liberata una casella, il pulsante fa uscire il pezzo in coda senza cariche
    pg.evaluate("(() => { const g = __v3.serra.get(); const i = g.grid.findIndex(x => x && !x.bush && x.g); g.grid[i] = null; __v3.serra.open(); })()")
    pg.wait_for_timeout(300)
    pg.evaluate('__v3.serra.tap()'); pg.wait_for_timeout(300)
    ok(pg.evaluate('__v3.serra.get().queue.length') == q - 1 and P(pg, 'P.ch') == 0 and not pg.locator('#ov.on').count(), 'dalla coda esce gratis, anche con 0 cariche')
    pg.reload(); pg.wait_for_selector('#home.on'); pg.wait_for_timeout(300)
    ok(pg.evaluate('__v3.serra.get().queue.length') == q - 1, 'la coda resta dopo la ricarica')
    ok(not errs, f'coda: nessun errore {errs}')
    ctx.close()

    # ---------- 7/12: livello di prova del Debug, perso e riprovato, resta di prova (Giulia al livello 202 con 1 stella) ----------
    ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); watch(pg)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?fast=1&seed=3')
    pg.wait_for_selector('#home.on'); pg.wait_for_timeout(300)
    pg.evaluate("__v3.set('dbg')")
    pg.locator('#dbgQuick [data-l="201"]').click()
    pg.wait_for_selector('#game.on'); pg.wait_for_timeout(300)
    while pg.locator('#ov.on #okBtn').count():
        close_ov(pg); pg.wait_for_timeout(150)
    pg.evaluate('__v3.state().moves = 1')
    pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})'); idle(pg)
    pg.wait_for_selector('#ov.on')
    if pg.locator('#ov.on #giveBtn').count():
        pg.locator('#giveBtn').click()
    pg.wait_for_selector('#ov.on #againBtn')
    pg.locator('#againBtn').click(); pg.wait_for_timeout(300)
    while pg.locator('#ov.on #okBtn').count():
        close_ov(pg); pg.wait_for_timeout(150)
    ok(pg.evaluate('__v3.lvI()') == 200 and P(pg, 'P.inLv') == 0, 'Riprova: di nuovo il livello 201, sempre di prova (nessuna vita in gioco)')
    pg.evaluate('__v3.state().goals.forEach(g => { g.got = g.n; })')
    pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})'); idle(pg)
    pg.wait_for_selector('#ov.on')
    ok('Livello di prova' in pg.evaluate('__v3.ov()') and P(pg, 'P.lvl') == 0 and P(pg, 'P.st') == 0 and P(pg, 'P.stars') == 0, 'vinto dopo Riprova: niente stella e livello raggiunto fermo: ' + pg.evaluate('__v3.ov()') + ' lvl ' + str(P(pg, 'P.lvl')))
    # «Porta» il livello raggiunto più in basso: epoch nuova, così il salvataggio online più avanti non lo riporta su
    pg.locator('#okBtn').click(); pg.wait_for_selector('#home.on')
    pg.evaluate("(() => { const P = __v3.P(); P.lvl = 201; P.epoch = 5; __v3.save(); })()")
    pg.evaluate("__v3.set('dbg')"); pg.fill('#dbgN', '2'); pg.locator('#dbgSet').click(); pg.wait_for_timeout(200)
    ok(P(pg, 'P.lvl') == 1 and P(pg, 'P.epoch') > 5, 'Porta: livello 2 e epoch nuova')
    ok(not errs, f'livello di prova: nessun errore {errs}')
    ctx.close()

    # ---------- misure di altri schermi ----------
    # iPad in orizzontale: barra in colonna a sinistra, schede in colonna a destra, niente sopra al puzzle né al livello
    for (w, h, name) in [(1180, 820, 'ipad_oriz'), (1024, 768, 'ipad_oriz_piccolo')]:
        ctx = br.new_context(locale='it-IT', viewport={'width': w, 'height': h}, device_scale_factor=1, is_mobile=True, has_touch=True)
        pg = ctx.new_page(); watch(pg)
        pg.goto(BASE + '?fast=1&seed=3')
        pg.wait_for_selector('#home.on')
        pg.wait_for_timeout(500)
        r = pg.evaluate("""(() => { const R = id => document.getElementById(id).getBoundingClientRect(), b = R('bar'), t = R('tabs'), m = R('boardWrap'), p = R('hBtns'),
            c = document.getElementById('coinsN').getBoundingClientRect(), pl = document.querySelector('#cCoins .plus').getBoundingClientRect();
            return [b.right <= 200 && b.height >= innerHeight - 1, t.left >= innerWidth - 130 && t.height >= innerHeight - 1, m.left >= b.right && m.right <= t.left && p.left >= b.right && p.right <= t.left,
              p.bottom <= innerHeight + 1, c.right <= pl.left + 1]; })()""")
        ok(r == [True] * 5, f'{name}: barra a sinistra, schede a destra, puzzle e pulsanti in mezzo, monete leggibili {r}')
        pg.screenshot(path=f'{SHOTS}/{name}_home.png')
        # girato in verticale e di nuovo in orizzontale: il puzzle resta grande (3/12: su iPad tornando in verticale la mappa restava una striscia)
        for (vw, vh, tag) in [(h, w, 'verticale'), (w, h, 'orizzontale')]:
            pg.set_viewport_size({'width': vw, 'height': vh})
            pg.wait_for_timeout(900)
            r = pg.evaluate("""(() => { const a = document.getElementById('boardWrap').getBoundingClientRect(), p = document.getElementById('hBtns').getBoundingClientRect(), h = document.getElementById('pzHead').getBoundingClientRect();
                return [Math.round(a.height), Math.round(p.bottom), innerHeight, Math.round(a.top - h.bottom)]; })()""")
            ok(r[0] >= 400 and r[1] <= r[2] + 1 and r[3] >= 0, f'{name} girato in {tag}: puzzle alto, fascia col pacchetto sopra il puzzle {r}')
        pg.screenshot(path=f'{SHOTS}/{name}_girato.png')
        pg.locator('#playBtn').click()
        close_ov(pg)
        pg.wait_for_timeout(500)
        r = pg.evaluate("""(() => { const b = document.getElementById('bar').getBoundingClientRect(), g = document.getElementById('stage').getBoundingClientRect(), f = document.getElementById('foot').getBoundingClientRect();
            return [g.left >= b.right, g.right <= innerWidth, f.bottom <= innerHeight + 1, !document.getElementById('tabs').offsetWidth]; })()""")
        ok(r == [True] * 4, f'{name}: livello tutto dentro, accanto alla barra, senza schede {r}')
        pg.screenshot(path=f'{SHOTS}/{name}_livello.png')
        ctx.close()
    for (w, h, name) in [(320, 568, 'se1'), (375, 667, 'iphone8'), (430, 932, 'promax'), (768, 1024, 'ipad')]:
        mobile = w < 1000
        ctx = br.new_context(locale='it-IT', viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
        pg = ctx.new_page(); watch(pg)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE + '?fast=1&seed=3')
        pg.wait_for_selector('#home.on')
        pg.wait_for_timeout(500)
        r = pg.evaluate("(() => { const p = document.getElementById('hBtns').getBoundingClientRect(), m = document.getElementById('boardWrap').getBoundingClientRect(), b = document.getElementById('bar').getBoundingClientRect(), t = document.getElementById('tabs').getBoundingClientRect(), y = document.getElementById('tray').getBoundingClientRect(); return [p.bottom, m.height, b.bottom, m.top, t.top, y.top - m.bottom, m.right, innerWidth]; })()")
        ok(r[0] <= r[4] + 1 and r[1] > 240 and r[2] <= r[3] + 2 and r[5] >= 0 and r[6] <= r[7], f'{name}: puzzle, vassoio, pulsanti e barra dentro lo schermo {r}')
        r = pg.evaluate("(() => { const xs = [...document.querySelectorAll('#bar > *')].filter(e => e.offsetWidth).map(e => e.getBoundingClientRect()); return [xs.length, Math.min(...xs.map(b => b.left)), Math.max(...xs.map(b => b.right)), innerWidth]; })()")
        ok(r[0] == 5 and r[1] >= 0 and r[2] <= r[3], f'{name}: barra con vite, monete, cariche, stelle e ingranaggio dentro lo schermo {r}')
        pg.evaluate("(() => { const P = __v3.P(); P.coins = 123456; P.lives = 0; P.ch = 5; P.stars = 25; __v3.save(); __v3.home(); })()"); pg.wait_for_timeout(300)
        r = pg.evaluate("""(() => { const b = document.getElementById('bar'); return [b.scrollWidth <= b.clientWidth, [...b.querySelectorAll('.cnt')].filter(c => { const r = c.getBoundingClientRect(); return [...c.querySelectorAll('b, small')].some(t => { const g = document.createRange(); g.selectNodeContents(t); const q = g.getBoundingClientRect(); return q.width && q.right > r.right - 2; }); }).map(c => c.id)]; })()""")
        ok(r == [True, []], f'{name}: con 123.456 monete e due timer le scritte stanno nei contatori {r}')
        pg.evaluate("(() => { const P = __v3.P(); P.coins = 1000; P.lives = 5; P.ch = 10; P.stars = 0; __v3.save(); __v3.home(); })()"); pg.wait_for_timeout(300)
        r = pg.evaluate("(() => { const b = document.getElementById('serraBtn').getBoundingClientRect(), g = document.createRange(); g.selectNodeContents(document.querySelector('#serraBtn .st').firstChild); const t = g.getBoundingClientRect(), p = document.getElementById('playBtn').getBoundingClientRect(); return [t.right, b.right, p.left]; })()")
        ok(r[0] <= r[1] and r[1] <= r[2], f'{name}: «Scacchiera» dentro il suo pulsante {r}')
        r = pg.evaluate("(() => { const a = document.getElementById('boardWrap').getBoundingClientRect(), h = document.getElementById('pzHead').getBoundingClientRect(), k = document.getElementById('pack').getBoundingClientRect(), b = document.getElementById('bar').getBoundingClientRect(); return [Math.round(h.top - b.bottom), Math.round(a.top - h.bottom), Math.round(k.top - b.bottom), Math.round(k.bottom - a.top)]; })()")
        ok(r[0] >= 0 and r[1] >= 0 and r[2] >= 0 and r[3] <= 0, f'{name}: fascia col pacchetto fra la barra e il puzzle, il pacchetto non copre il disegno {r}')
        # i bordi sicuri dell'iPhone arrivano dopo l'apertura (nell'app, senza «resize»): il puzzle si rifà e non finisce sotto il vassoio
        pg.evaluate("(() => { const d = document.documentElement.style; d.setProperty('--sat', '59px'); d.setProperty('--sab', '34px'); })()"); pg.wait_for_timeout(400)
        r = pg.evaluate("(() => { const a = document.getElementById('boardWrap').getBoundingClientRect(), y = document.getElementById('tray').getBoundingClientRect(), b = document.getElementById('bar').getBoundingClientRect(); return [Math.round(a.bottom), Math.round(y.top), Math.round(a.top), Math.round(b.bottom)]; })()")
        ok(r[0] <= r[1] and r[2] >= r[3] - 2, f'{name}: con i bordi sicuri arrivati dopo, il puzzle sta fra barra e vassoio {r}')
        pg.evaluate("(() => { const d = document.documentElement.style; d.removeProperty('--sat'); d.removeProperty('--sab'); })()"); pg.wait_for_timeout(300)
        pg.screenshot(path=f'{SHOTS}/{name}_home.png')
        pg.locator('#playBtn').click()
        close_ov(pg)
        r = pg.evaluate("(() => { const f = document.getElementById('foot').getBoundingClientRect(), s = document.getElementById('stage').getBoundingClientRect(), h = document.getElementById('hud').getBoundingClientRect(), b = document.getElementById('bar').getBoundingClientRect(); return [f.bottom, f.right, s.left, innerHeight, innerWidth, h.top, b.bottom]; })()")
        ok(r[0] <= r[3] + 1 and r[1] <= r[4] + 1 and r[2] >= 0 and r[5] >= r[6] - 1, f'{name}: barra, tabellone, prossimo e poteri dentro lo schermo {r}')
        pg.screenshot(path=f'{SHOTS}/{name}_livello.png')
        pg.evaluate('__v3.serra.open()')
        r = pg.evaluate("(() => { const f = document.querySelector('.sfoot').getBoundingClientRect(), s = document.getElementById('sboard').getBoundingClientRect(); return [f.bottom, s.right, innerHeight, innerWidth]; })()")
        ok(r[0] <= r[2] + 1 and r[1] <= r[3] + 1, f'{name}: Serra dentro lo schermo {r}')
        r = pg.evaluate("(() => { const xs = [...document.querySelectorAll('#bar > *')].filter(e => e.offsetWidth).map(e => e.getBoundingClientRect()); return [Math.min(...xs.map(b => b.left)), Math.max(...xs.map(b => b.right)), innerWidth]; })()")
        ok(r[0] >= 0 and r[1] <= r[2], f'{name}: barra della Serra dentro lo schermo {r}')
        pg.screenshot(path=f'{SHOTS}/{name}_serra.png')
        ok(not errs, f'{name}: nessun errore {errs}')
        ctx.close()
    # ---------- 7/12: evento speciale (Raccolta), acceso da Firebase ----------
    ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); watch(pg); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?fast=1&seed=7'); pg.wait_for_selector('#home.on'); pg.wait_for_timeout(500)
    # 7/12: acceso da solo nelle sue date (10/12 – 10/1), finito si spegne; Firebase può spegnerlo prima o cambiare le date
    inside = pg.evaluate("(() => { const t = __v3.now(); return t >= Date.UTC(2026, 11, 10) - 36e5 && t < Date.UTC(2027, 0, 11) - 36e5; })()")
    ok(pg.locator('#evBtn').is_visible() == inside, 'evento: acceso da solo solo dal 10 dicembre al 10 gennaio (oggi ' + ('dentro' if inside else 'fuori') + ')')
    # 7/12: notifica alle 9 del primo giorno dell'evento (solo se deve ancora cominciare; spento da Firebase niente notifica)
    r = pg.evaluate("(() => { const n = __v3.notiList().find(x => x.id === 20), w = new Date(2026, 11, 10, 9); return [!!n, n ? n.at === w.getTime() : null, n ? n.title : '', Date.now() < w.getTime()]; })()")
    ok(r[0] == r[3] and (not r[0] or (r[1] and 'Natale' in r[2])), 'notifica alle 9 del 10 dicembre per l\'inizio dell\'evento di Natale ' + str(r))
    pg.evaluate("__v3.evCfg({ natale: { on: false } })")
    ok(not pg.evaluate("__v3.notiList().some(x => x.id === 20)"), 'evento spento da Firebase: niente notifica')
    pg.evaluate("__v3.evCfg({ natale: { from: '2026-12-01', to: '2099-12-31' } })")
    ok(pg.locator('#evBtn').is_visible() and pg.locator('#evLb').inner_text() != '' and pg.locator('#evIc[src*=fiocco]').count() == 1, 'evento acceso senza interruttore: bottone «Natale» sulla Home')
    pg.evaluate("__v3.evCfg({ natale: { on: false, from: '2026-12-01', to: '2099-12-31' } })")
    ok(not pg.locator('#evBtn').is_visible(), 'evento spento da Firebase prima della fine: non si vede')
    pg.evaluate("__v3.evCfg({ natale: { from: '2026-01-01', to: '2026-01-31' } })")
    ok(not pg.locator('#evBtn').is_visible(), 'evento finito: si spegne da solo')
    pg.evaluate("__v3.evCfg({ natale: { on: true, from: '2026-12-01', to: '2099-12-31' } }); __v3.P().ev = { natale: { n: 2 } }")
    pg.locator('#playBtn').click(); pg.wait_for_selector('#game.on'); close_ov(pg)
    won = play_level(pg, 'evento'); pg.wait_for_timeout(300)
    ok(won and pg.locator('#ov.on .gifts img[src*=fiocco]').count() == 1 and P(pg, 'P.ev.natale.n') == 3 and P(pg, 'P.evPend.length') == 1, 'evento: livello vinto = +1 fiocco (nella finestra), traguardo 3 raggiunto')
    pg.evaluate("""new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.classList && n.classList.contains('fly') && /fiocco/.test(n.src) && !window.__evFly) window.__evFly = document.getElementById('evN').textContent; }))).observe(document.body, { childList: true })""")
    c0 = P(pg, 'P.coins'); pg.locator('#okBtn').click(); pg.wait_for_selector('#home.on'); pg.wait_for_timeout(1300)
    n_prima = pg.evaluate('window.__evFly || null')
    ok(n_prima == '2' and pg.locator('#evN').inner_text() == '3', 'evento: tornando alla Home i fiocchi volano nel bottone dell\'evento e il numero sale (2 → 3)')
    pg.wait_for_selector('#ov.on .gifts img[src*=moneta]', timeout=8000)   # «Traguardo raggiunto: 3 fiocchi di neve!»
    pg.locator('#ov.on #okBtn').click(); pg.wait_for_timeout(300)
    ok(P(pg, 'P.coins') == c0 + 100 and not P(pg, 'P.evPend.length'), 'evento: sulla Home il premio del traguardo (100 monete)')
    pg.evaluate("(() => { const P = __v3.P(); P.ev.natale.n = 80; P.evPend = [{ id: 'natale', k: 7 }, { id: 'natale', k: 11 }]; __v3.home(); })()")
    pg.wait_for_selector('#ov.on .unl .av', timeout=8000)              # «Nuova cornice!»
    pg.locator('#ov.on #okBtn').click()
    pg.wait_for_selector('#ov.on .unl img.bigpic', timeout=8000)       # «Nuova mascotte!»
    pg.locator('#ov.on #useBtn').click(); pg.wait_for_timeout(300)
    ok(10 in P(pg, 'P.frames') and 'I' in P(pg, 'P.mascots') and P(pg, 'P.masc') == 'I', 'evento: cornice Inverno e mascotte Orsetto polare sbloccate (e usata)')

    # 7/12: 12 eventi, uno al mese, uno dopo l'altro senza buchi né sovrapposizioni; cornici e mascotte nuove
    evs = pg.evaluate("""(() => { const out = [], cfg = __v3.evCfgGet(); __v3.evCfg({});
      for (const d of ['2026-12-15', '2027-01-10', '2027-01-11', '2027-02-14', '2027-03-28', '2027-05-01', '2027-06-01', '2027-07-01', '2027-08-12', '2027-10-01', '2027-10-31', '2027-11-20', '2027-12-09']) {
        const e = __v3.evNow(Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10), 12)); out.push(e ? e.id : null); }
      __v3.evCfg(cfg); return out; })()""")
    ok(evs == ['natale', 'natale', 'carnevale', 'sanvalentino', 'pasqua', 'primavera', 'fragole', 'mare', 'stelle', 'autunno', 'halloween', 'castagne', 'castagne'], 'eventi del mese nelle loro date: ' + str(evs))
    ok(pg.evaluate("Promise.all([...Array(12).keys()].map(k => new Promise(r => { const i = new Image(); i.onload = () => r(1); i.onerror = () => r(0); i.src = 'art/cornici/' + ['inverno', 'carnevale', 'sanvalentino', 'pasqua', 'primavera', 'fragole', 'mare', 'picnic', 'sanlorenzo', 'autunno', 'halloween', 'castagne'][k] + '.webp'; }))).then(a => a.every(Boolean))"), 'le 12 cornici nuove si caricano')
    pg.locator('#evBtn').click(); pg.wait_for_selector('#evScr.on'); pg.wait_for_timeout(300)
    ok(pg.locator('#ov.on img.bigpic[src*=fiocco]').count() == 1 and ('31' in pg.evaluate('__v3.ov()')), 'evento: la prima volta si spiega da solo (finisce il 31 dicembre)')
    close_ov(pg)
    ok(pg.locator('.evRow').count() == 12 and pg.locator('.evRow.got').count() == 12 and '✔' in pg.locator('.evStrip').inner_text(), 'evento: 12 traguardi, tutti presi con 80 fiocchi')
    pg.screenshot(path=f'{SHOTS}/e1_evento.png')
    pg.locator('#evBack').click(); pg.wait_for_selector('#home.on')
    pg.evaluate("__v3.evCfg({ natale: { on: false } })")
    ok(not pg.locator('#evBtn').is_visible() and P(pg, 'P.ev.natale.n') == 80, 'evento spento da Firebase: il bottone sparisce, i fiocchi restano')
    ok(not errs, f'evento: nessun errore {errs}')
    ctx.close()
    br.close()
srv.shutdown()
ok(not BADURL, 'nessun file mancante: ' + ', '.join(sorted(BADURL)))
# 8/12, l'utente: "nessun evento o scalata, MAI deve dare le stelle, le stelle devono arrivare solo con i livelli!!"
import re
SRC = open(os.path.join(ROOT, 'v3', 'index.html'), encoding='utf-8').read()
tabs = re.search(r'const PASS_FREE = (\[.*?\]\]);\n  const PASS_PRO = (\[.*?\]\]);', SRC, re.S); evs = re.search(r'const evSteps = .*?\]\];', SRC, re.S)
ok(tabs and evs and "'stars'" not in tabs.group(0) + evs.group(0) and "k === 'stars') { P.stars" not in SRC, 'Scalata ed eventi: nessuna stella in premio (solo i livelli)')
print(f'{BAD} su {N} NON vanno' if BAD else f'tutte {N} le prove vanno')
sys.exit(1 if BAD else 0)
