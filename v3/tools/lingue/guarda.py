"""Schermate del gioco in ogni lingua + testi che escono dai riquadri. Uso: python3 guarda.py [lingue]"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.makedirs('/tmp/lshots', exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/v3/?fast=1'
LANGS = sys.argv[1:] or ['de', 'fr', 'es', 'pt', 'ja']
OVER = """(() => { const out = [];
  for (const e of document.querySelectorAll('button, h2, h3, h4, .tx, .lbl, .t, small, b, span, p, label, .gift, .tm')) {
    const r = e.getBoundingClientRect(); if (!r.width || !r.height || r.bottom < 0 || r.top > innerHeight) continue;
    const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) continue;
    if (e.closest('.nm')) continue;                                    /* nomi dei giocatori: tagliati apposta */
    const t = (e.innerText || '').trim(); if (!t) continue;
    if (e.scrollWidth > e.clientWidth + 2 && (cs.overflow !== 'visible' || cs.textOverflow === 'ellipsis' || cs.whiteSpace === 'nowrap'))
      out.push(t.slice(0, 40) + ' [' + e.tagName.toLowerCase() + (e.className ? '.' + String(e.className).split(' ')[0] : '') + ' ' + e.scrollWidth + '>' + e.clientWidth + ']');
    if (r.right > innerWidth + 1 || r.left < -1) out.push('FUORI DALLO SCHERMO: ' + t.slice(0, 40));
  }
  return [...new Set(out)].slice(0, 12); })()"""
with sync_playwright() as p:
    br = p.chromium.launch()
    for lang in LANGS:
        for vw in ([375, 667], [430, 932]):
            c = br.new_context(viewport={'width': vw[0], 'height': vw[1]}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='en-US')
            pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(BASE + '&lang=' + lang); pg.wait_for_selector('#home.on'); pg.wait_for_timeout(800)
            pg.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
            tag = f'{lang}_{vw[0]}'
            def shot(name):
                pg.wait_for_timeout(250); pg.screenshot(path=f'/tmp/lshots/{tag}_{name}.png')
                o = pg.evaluate(OVER)
                if o: print(f'  {tag} {name}: ' + ' | '.join(o))
            shot('1home')
            for tab in ['questScr', 'collScr', 'rankScr', 'shopScr']:
                pg.locator(f'#tabs [data-tab="{tab}"]').click(); shot('2' + tab)
            pg.locator('#tabs [data-tab="home"]').click(); pg.wait_for_timeout(200)
            pg.locator('#gear').click(); shot('3set_prof')
            for st in ['snd', 'info']:
                pg.locator(f'.setTabs [data-st="{st}"]').click(); shot('3set_' + st)
            pg.locator('#setX').click(); pg.wait_for_timeout(200)
            pg.evaluate('__v3.start(5)'); pg.wait_for_timeout(600)
            pg.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))"); shot('4game')
            pg.evaluate('__v3.home()'); pg.wait_for_timeout(300)
            pg.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
            pg.evaluate('__v3.serra.open()'); shot('5serra')
            miss = pg.evaluate('[...(window.V3_MISS || [])].slice(0, 8)')
            print(f'{tag}: errori {len(errs)} {errs[:2]} | in italiano: {miss}')
            c.close()
    br.close()
