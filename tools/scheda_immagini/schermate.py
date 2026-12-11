# Schermate grezze del gioco per la scheda degli store (telefono e iPad), con Playwright. Uso: python3 tools/scheda_immagini/schermate.py de fr ...
# Escono in /tmp/scheda/raw_<lingua>_<phone|ipad>_<scena>.png; poi componi.py aggiunge titolo e cornice.
import sys, time, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = '/tmp/scheda'; os.makedirs(OUT, exist_ok=True)
from playwright.sync_api import sync_playwright
import http.server, threading
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8768), Q); threading.Thread(target=srv.serve_forever, daemon=True).start()
DEV = {'phone': dict(viewport={'width': 414, 'height': 828}, device_scale_factor=3, is_mobile=True, has_touch=True),
       'ipad': dict(viewport={'width': 1024, 'height': 1366}, device_scale_factor=2, is_mobile=True, has_touch=True)}
only = sys.argv[1:] or ['de', 'fr', 'es', 'pt', 'ja']
LOCALE = {'it': 'it-IT', 'en': 'en-US', 'de': 'de-DE', 'fr': 'fr-FR', 'es': 'es-ES', 'pt': 'pt-BR', 'ja': 'ja-JP'}
NAME = {'it': 'Davide', 'en': 'Davide', 'de': 'Lukas', 'fr': 'Camille', 'es': 'Lucía', 'pt': 'Gabriel', 'ja': 'ゆうき'}
with sync_playwright() as p:
    br = p.chromium.launch()
    for lang in only:
        for dev, opt in DEV.items():
            ctx = br.new_context(locale=LOCALE[lang], **opt); pg = ctx.new_page()
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(f'http://127.0.0.1:8768/v3/index.html?fast=1&seed=11&lang={lang}'); pg.wait_for_timeout(1500)
            shot = lambda n: (pg.wait_for_timeout(700), pg.screenshot(path=f'{OUT}/raw_{lang}_{dev}_{n}.png'))
            pg.evaluate("""(() => { const P = __v3.P(); P.name = """ + json.dumps(NAME[lang]) + """; P.lvl = 20; P.sk = 9; P.stars = 3; P.st = 61; P.pass = null; P.coins = 2480; P.lives = 5; P.ch = 10;
              P.hints = Object.assign(P.hints || {}, { passInfo: 1 }); P.pw = { hammer: 3, broom: 2, cesoie: 2, jolly: 1 }; P.pwOn = { hammer: true, broom: true, cesoie: true, jolly: true };
              __v3.save(); __v3.home(); })()""")
            pg.wait_for_timeout(500)
            pg.evaluate("(() => { const P = __v3.P(); P.pass.pts = 330; P.pass.got = [0, 1, 2, 3, 4, 5]; P.pass.seen = 6; __v3.home(); })()")
            # 1. puzzle a metà nella Home
            pg.evaluate('__v3.pz.fill(9)'); pg.evaluate('__v3.home()'); shot('puzzle')
            # 2. livello in corso (tabellone pieno, con cespugli e vasi)
            pg.evaluate("""__v3.custom({ moves: 14, spawn: [0, 8, 4, 2], goals: [{ make: 7, n: 2 }, { bush: true }, { vase: true }],
              map: ['. . . 3 .', '. 2 . 4 1', '2 5 4 3 1', 'b 6 5 v 2', 'B 3 6 2 b'] })""")
            pg.wait_for_timeout(600); pg.evaluate("document.getElementById('ov').classList.remove('on')"); shot('livello')
            # 3. le novità: farfalle, ragnatele, lanterne
            pg.evaluate("""__v3.custom({ moves: 16, spawn: [0, 0, 8, 4, 2], goals: [{ farfalla: true }, { ragnatela: true }, { lanterna: true }],
              map: ['. 3y . . .', 'w2 . 4 l w', '3 w3 5y 2 1', 'l 4 b 6 3y', 'v 2 5 w4 l'] })""")
            pg.wait_for_timeout(600); pg.evaluate("document.getElementById('ov').classList.remove('on')"); shot('novita')
            # 4. Scalata
            pg.evaluate("(() => { const P = __v3.P(); P.pass = null; __v3.home(); P.pass.pts = 330; P.pass.got = [0, 1, 2, 3, 4, 5]; __v3.home(); })()"); pg.wait_for_timeout(300)
            pg.evaluate("document.getElementById('passBtn').click()"); shot('scalata')
            # 5. livello vinto (si gioca davvero il livello 1)
            pg.evaluate('__v3.home()'); pg.wait_for_timeout(300)
            pg.evaluate("__v3.custom({ moves: 40, spawn: [8, 4], goals: [{ make: 3, n: 2 }], map: ['1 2 . 2 1'] })"); pg.wait_for_timeout(800)
            pg.evaluate("document.getElementById('ov').classList.remove('on')")
            GREEDY = """(() => { const s = __v3.state(), V = window.V3; let best = -1, bv = -1e9;
              for (let c = 0; c < s.C; c++) { if (!V.canDrop(s, c)) continue; const t = V.clone(s); const r = V.act(t, c, s.cur);
                let v = r.steps.filter(x => x.t === 'merge').length * 10 + t.goals.reduce((a, g) => a + g.got, 0) * 100 - (s.R - V.landRow(t, c)) + Math.random();
                if (v > bv) { bv = v; best = c; } } return best; })()"""
            for k in range(60):
                if pg.evaluate('!!__v3.state().done'): break
                pg.evaluate(f'__v3.drop({pg.evaluate(GREEDY)})')
                for _ in range(40):
                    if not pg.evaluate('__v3.busy()'): break
                    b2 = pg.locator('#ov.on #okBtn[data-sp]')
                    if b2.count(): b2.click()
                    pg.wait_for_timeout(100)
            pg.wait_for_timeout(1500); shot('vinto')
            print(lang, dev, errs[:2])
            ctx.close()
    br.close()
srv.shutdown()
