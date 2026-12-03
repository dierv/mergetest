"""Test della Fase 0 (prova di stile). Uso: python3 v2/test/test_fase0.py [cartella_screenshot]
Serve il repo come GitHub Pages (/mergetest/...), apre la v2 su un telefono finto e controlla:
pagina senza errori, 36 icone caricate (3 catene da 12, nomi approvati), tabellone, versione negli indirizzi,
che con il service worker del sito attivo le immagini arrivino comunque, e che l'indirizzo principale porti al gioco."""
import sys, os, threading, tempfile, functools, http.server, socketserver
from playwright.sync_api import sync_playwright

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
APPROVED = {
    'A': ['Seme', 'Germoglio', 'Piantina', 'Fiore', 'Pianta fiorita', 'Cespuglietto fiorito', 'Cespuglio fiorito', 'Alberello in fiore', 'Albero in fiore', 'Grande albero in fiore', "Casetta sull'albero", 'Albero delle stelle'],
    'B': ['Argilla', 'Mattone', 'Due mattoni', 'Pila di mattoni', 'Muretto', 'Muretto con pilastri', 'Arco di mattoni', 'Arco con lanterne', 'Arco con cancelletto di legno', 'Portale con tettoia di tegole', 'Portale con cancello di ferro', 'Cancello delle stelle'],
    'C': ['Goccia', "Bicchiere d'acqua", 'Bottiglia', 'Brocca', 'Secchio', 'Annaffiatoio', 'Fontanella', 'Laghetto con ninfee', 'Pozzo', 'Vasca per uccelli', 'Fontana', 'Fontana delle stelle'],
    'D': ['Rametto', 'Asse', 'Due assi', 'Pila di assi', 'Cassetta', 'Barile', 'Barchetta', 'Barca a remi', 'Barca a vela', 'Peschereccio', 'Veliero', 'Veliero delle stelle'],   # mondo 4 (3/12, l'utente: "A mondo 4")
}
fails = []
def check(ok, msg):
    print(('OK   ' if ok else 'FAIL ') + msg)
    if not ok: fails.append(msg)

root = tempfile.mkdtemp(); os.symlink(REPO, os.path.join(root, 'mergetest'))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=root))
port = httpd.server_address[1]; threading.Thread(target=httpd.serve_forever, daemon=True).start()
V2 = f"http://127.0.0.1:{port}/mergetest/v2/icone.html"

def inspect(page):
    return page.evaluate("""() => ({
      chains: [...document.querySelectorAll('#chains .chain')].map(c => ({
        id: c.dataset.chain,
        names: [...c.querySelectorAll('.card b')].map(b => b.textContent),
        imgs: [...c.querySelectorAll('img')].map(i => ({k: i.dataset.piece, w: i.naturalWidth, src: i.getAttribute('src')}))})),
      board: [...document.querySelectorAll('#board .cell')].length,
      boardImgs: [...document.querySelectorAll('#board img[data-piece]')].map(i => i.naturalWidth),
      tiles: [...document.querySelectorAll('#board img[data-tile]')].map(i => ({t: i.dataset.tile, w: i.naturalWidth, under: !!i.parentElement.querySelector('img[data-piece]')})),
      boardW: Math.round(document.getElementById('board').getBoundingClientRect().width),
      boardH: Math.round(document.getElementById('board').getBoundingClientRect().height),
      gen: (i => i ? {w: i.naturalWidth, src: i.getAttribute('src')} : null)(document.querySelector('#gen img')),
      ver: document.getElementById('ver').textContent,
      overflow: document.documentElement.scrollWidth > window.innerWidth
    })""")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
    page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type == 'error' and errs.append(m.text))
    page.goto(V2); page.wait_for_load_state('networkidle')
    r = inspect(page)
    check(not errs, 'nessun errore nella pagina ' + (str(errs) if errs else ''))
    check([c['id'] for c in r['chains']] == ['A', 'B', 'C', 'D'], 'quattro catene: A, B, C, D (il legno del Porto dal 3/12)')
    for c in r['chains']:
        check(c['names'] == APPROVED[c['id']], f"catena {c['id']}: nomi uguali a quelli approvati")
        check([i['k'] for i in c['imgs']] == [f"{c['id']}{g}" for g in range(1, 13)], f"catena {c['id']}: 12 icone in ordine")
        check(all(i['w'] == 512 for i in c['imgs']), f"catena {c['id']}: icone caricate a 512 px")
        check(all('?v=' in i['src'] for i in c['imgs']), f"catena {c['id']}: versione negli indirizzi")
    check(r['board'] == 64 and len(r['boardImgs']) == 29 and all(w > 0 for w in r['boardImgs']), 'tabellone di prova 8×8 con 29 pezzi')
    pien = [x for x in r['tiles'] if x['t'] == 'piena']; vetr = [x for x in r['tiles'] if x['t'] == 'vetro']
    check(len(pien) == 22 and all(x['w'] == 512 and not x['under'] for x in pien), '22 tessere coprenti, senza pezzo visibile sotto')
    check(len(vetr) == 7 and all(x['w'] == 512 and x['under'] for x in vetr), '7 tessere trasparenti, ognuna con il suo pezzo sotto')
    check(abs(r['boardW'] - r['boardH']) <= 1, f"tabellone quadrato ({r['boardW']}×{r['boardH']})")
    check(bool(r['gen']) and r['gen']['w'] == 512 and '?v=' in r['gen']['src'], 'generatore (Cesta del giardiniere) caricato')
    check(r['ver'].startswith('Versione del '), 'versione in fondo: ' + r['ver'])
    check(not r['overflow'], 'niente scorrimento orizzontale sul telefono')
    page.screenshot(path=os.path.join(SHOTS, 'fase0_telefono.png'), full_page=True)

    # Il service worker del sito (sw.js nella radice, scope /mergetest/) controlla anche /v2/.
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    p2 = ctx2.new_page()
    p2.goto(V2); p2.wait_for_load_state('networkidle')
    # in https il gioco lo registra da solo; qui (http locale) lo registriamo dalla pagina di prova, stesso file
    scope = p2.evaluate("""() => Promise.race([
      navigator.serviceWorker.register('../sw.js', { updateViaCache: 'none' }).then(() => navigator.serviceWorker.ready).then(r => r.scope),
      new Promise(res => setTimeout(() => res(null), 20000))])""")
    check(bool(scope) and scope.endswith('/mergetest/'), f'service worker del sito attivo (scope {scope})')
    p2.reload(); p2.wait_for_load_state('networkidle')
    p2.reload(); p2.wait_for_load_state('networkidle')  # seconda apertura: immagini già nella cache
    ctrl = p2.evaluate("!!(navigator.serviceWorker && navigator.serviceWorker.controller)")
    r2 = inspect(p2)
    check(ctrl, 'la pagina passa dal service worker del sito (caso reale)')
    check(all(i['w'] == 512 for c in r2['chains'] for i in c['imgs']), 'anche così le 36 icone si caricano')
    # l'indirizzo principale porta da solo al gioco nuovo
    p3 = ctx2.new_page(); p3.goto(f'http://127.0.0.1:{port}/mergetest/'); p3.wait_for_url('**/mergetest/v2/**', timeout=15000)
    check('/mergetest/v2/' in p3.url, "l'indirizzo principale porta al gioco nuovo (" + p3.url.split('/mergetest')[1] + ')')
    ctx2.close(); b.close()

httpd.shutdown()
print('\nRISULTATO:', 'TUTTO OK' if not fails else f'{len(fails)} problemi')
sys.exit(1 if fails else 0)
