"""Test della Fase 0 (prova di stile). Uso: python3 v2/test/test_fase0.py [cartella_screenshot]
Serve il repo come GitHub Pages (/mergetest/...), apre la v2 su un telefono finto e controlla:
pagina senza errori, 6 icone 3D caricate, tabellone, catene approvate, versione negli indirizzi,
e che con il gioco di oggi già aperto (service worker v1 attivo) le immagini della v2 arrivino comunque."""
import sys, os, threading, tempfile, functools, http.server, socketserver, subprocess
from playwright.sync_api import sync_playwright

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
APPROVED = {
    'A': ['Seme', 'Germoglio', 'Piantina', 'Fiore', 'Mazzolino', 'Vaso di fiori', 'Cespuglio fiorito', 'Alberello', 'Albero', 'Albero in fiore', "Casetta sull'albero", 'Albero delle stelle'],
    'B': ['Sassolino', 'Sasso', 'Mattone', 'Pila di mattoni', 'Muretto', 'Fioriera di mattoni', 'Gradini di pietra', 'Barbecue in muratura', 'Forno a legna', 'Ponticello di pietra', 'Arco di pietra', 'Cancello delle stelle'],
    'C': ['Goccia', "Bicchiere d'acqua", 'Bottiglia', 'Brocca', 'Secchio', 'Annaffiatoio', 'Pozzo', 'Fontanella', 'Vasca per uccelli', 'Fontana', 'Laghetto con ninfee', 'Fontana delle stelle'],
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
V2 = f'http://127.0.0.1:{port}/mergetest/v2/'

def inspect(page):
    return page.evaluate("""() => ({
      cards: [...document.querySelectorAll('#cards img')].map(i => ({k: i.dataset.piece, w: i.naturalWidth, src: i.getAttribute('src')})),
      board: [...document.querySelectorAll('#board .cell')].length,
      boardImgs: [...document.querySelectorAll('#board img')].map(i => i.naturalWidth),
      chains: [...document.querySelectorAll('#chains .chain')].map(c => [...c.querySelectorAll('li')].map(l => l.textContent)),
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
    check([c['k'] for c in r['cards']] == ['A2', 'A12', 'B3', 'B9', 'C1', 'C6'], '6 icone di prova, 2 per catena')
    check(all(c['w'] == 512 for c in r['cards']), 'icone caricate a 512 px')
    check(all('?v=' in c['src'] for c in r['cards']), 'versione negli indirizzi delle immagini')
    check(r['board'] == 21 and len(r['boardImgs']) == 16 and all(w > 0 for w in r['boardImgs']), 'tabellone di prova 7×3 con 16 pezzi')
    check(r['chains'] == [APPROVED['A'], APPROVED['B'], APPROVED['C']], 'catene uguali a quelle approvate')
    check(r['ver'].startswith('Versione del '), 'versione in fondo: ' + r['ver'])
    check(not r['overflow'], 'niente scorrimento orizzontale sul telefono')
    page.screenshot(path=os.path.join(SHOTS, 'fase0_telefono.png'), full_page=True)

    # Telefono che ha già il gioco di oggi: il service worker v1 (scope /mergetest/) è attivo e controlla anche /v2/.
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    p2 = ctx2.new_page()
    p2.goto(f'http://127.0.0.1:{port}/mergetest/')
    # in https la v1 lo registra da sola; qui (http locale) lo registriamo con lo stesso file sw.js della v1
    scope = p2.evaluate("""() => Promise.race([
      navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).then(() => navigator.serviceWorker.ready).then(r => r.scope),
      new Promise(res => setTimeout(() => res(null), 20000))])""")
    check(bool(scope) and scope.endswith('/mergetest/'), f'service worker del gioco di oggi attivo (scope {scope})')
    p2.goto(V2); p2.wait_for_load_state('networkidle')
    p2.reload(); p2.wait_for_load_state('networkidle')  # seconda apertura: immagini già nella cache della v1
    ctrl = p2.evaluate("!!(navigator.serviceWorker && navigator.serviceWorker.controller)")
    r2 = inspect(p2)
    check(ctrl, 'con il gioco di oggi installato la v2 passa dal suo service worker (caso reale)')
    check(all(c['w'] == 512 for c in r2['cards']), 'anche così le icone della v2 si caricano')
    ctx2.close(); b.close()

st = subprocess.run(['git', '-C', REPO, 'status', '--porcelain'], capture_output=True, text=True).stdout.split('\n')
outside = [l for l in st if l.strip() and not l[3:].startswith('v2/')]
check(not outside, 'il gioco di oggi non è toccato (modifiche solo in v2/) ' + (str(outside) if outside else ''))
httpd.shutdown()
print('\nRISULTATO:', 'TUTTO OK' if not fails else f'{len(fails)} problemi')
sys.exit(1 if fails else 0)
