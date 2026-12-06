"""Avvio nativo di iPhone e Android (6/12/2026 sera): la stessa schermata d'avvio del gioco (#splash in v3/index.html), ferma e senza
barra, fotografata con Playwright alle misure giuste. Così quando l'app si apre si passa dall'avvio nativo a quello del gioco senza stacchi.
Uso: python3 tools/avvio.py   (dalla cartella del repo; serve playwright)"""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=R))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/v3/?avvio'
RES = 'android/app/src/main/res/'
SHOTS = [('ios/App/App/Assets.xcassets/Splash.imageset/' + f, 1366, 1366, 2) for f in ['splash-2732x2732.png', 'splash-2732x2732-1.png', 'splash-2732x2732-2.png']]
SHOTS.append((RES + 'drawable/splash.png', 480, 320, 1))
for d, (w, h) in {'mdpi': (320, 480), 'hdpi': (480, 800), 'xhdpi': (720, 1280), 'xxhdpi': (960, 1600), 'xxxhdpi': (1280, 1920)}.items():
    SHOTS += [(f'{RES}drawable-port-{d}/splash.png', w, h, 1), (f'{RES}drawable-land-{d}/splash.png', h, w, 1)]
with sync_playwright() as p:
    b = p.chromium.launch()
    for path, w, h, dpr in SHOTS:
        pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
        pg.goto(URL); pg.wait_for_function("document.querySelector('#splash .logo img').complete"); pg.wait_for_timeout(300)
        pg.locator('#splash').screenshot(path=os.path.join(R, path)); pg.close(); print(path, w * dpr, h * dpr)
    b.close()
