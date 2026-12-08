"""Prove dell'online della V3 con un Firebase finto (accesso finto e database in memoria): nome ripreso dalla v2, riga della classifica,
salvataggio nel cloud, classifica (solo le righe nuove), nome già preso, partita ripresa dal cloud.
Uso: python3 v3/test/test_online.py"""
import datetime, functools, http.server, json, os, sys, threading, urllib.parse
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/v3/?fast=1'
HOST = 'https://mergetest-65a4e-default-rtdb.europe-west1.firebasedatabase.app'
N = BAD = 0
def ok(c, msg):
    global N, BAD
    N += 1
    if not c: BAD += 1; print('NO  ', msg)

DBS = {'v2': {'names': {'giulia': 'u1', 'marco': 'u2'},
              'players': {'u2': {'name': 'Marco', 'icon': '🐼', 'world': 1, 'score': 5, 'rank': 1e13 + 5e6 + 5, 'top': 5, 'updated': 1},
                          'u9': {'name': 'Vecchio', 'icon': '🐸', 'world': 4, 'score': 900, 'rank': 4e10 + 900, 'top': 9, 'updated': 1},
                          'u1': {'name': 'Giulia', 'icon': '🐱', 'world': 2, 'score': 300, 'rank': 2e10 + 300, 'top': 7, 'updated': 1}},
              'saves': {'u1': {'data': json.dumps({'v': 6, 'grid': []}), 'score': 300, 'updated': 1}}}}

def get(path):
    d = DBS
    for k in path:
        if not isinstance(d, dict) or k not in d: return None
        d = d[k]
    return d
def put(path, val):
    d = DBS
    for k in path[:-1]: d = d.setdefault(k, {})
    if val is None: d.pop(path[-1], None)
    else: d[path[-1]] = val

def route(r):
    u = urllib.parse.urlparse(r.request.url)
    path = [urllib.parse.unquote(x) for x in u.path[:-5].strip('/').split('/')]   # senza .json
    m = r.request.method
    if m == 'GET': body = get(path)
    elif m == 'PUT': body = json.loads(r.request.post_data); put(path, body)
    elif m == 'DELETE': put(path, None); body = None
    else: body = None
    r.fulfill(status=200, content_type='application/json', body=json.dumps(body), headers={'Access-Control-Allow-Origin': '*'})

AUTH = """window.semeAuth = { auth: {}, A: {
  onAuthStateChanged: (a, cb) => setTimeout(() => cb({ uid: 'u1', isAnonymous: true, getIdToken: async () => 'tok',
    getIdTokenResult: async () => (window.NO_NET ? Promise.reject(new Error('net')) : { claims: { iat: Math.floor(Date.now() / 1000) + 3600 } }) }), 50),   /* server un'ora avanti */
  signInAnonymously: async () => {}, GoogleAuthProvider: function () {} } };
localStorage.setItem('semeV2.save', JSON.stringify({ v: 6, name: 'Giulia', icon: '🐱' }));"""

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.add_init_script(AUTH)
    ctx.route(HOST + '/**', route)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_selector('#home.on')
    pg.wait_for_function("__v3.P().name === 'Giulia'", timeout=8000)
    ok(pg.evaluate('__v3.P().icon') == '🐱', 'nome e icona della v2 ripresi (stesso account)')
    # ora del server: missioni del giorno e minigioco solo dopo il controllo online
    pg.wait_for_function("Math.abs(__v3.now() - Date.now() - 3600e3) < 3000", timeout=8000)
    ok(True, 'ora del server presa dal gettone d\'accesso (un\'ora avanti rispetto al telefono)')
    pg.evaluate("__v3.tab('questScr')")
    ok(pg.locator('#questBody .qt').count() == 4, 'online: missioni del giorno e forziere disponibili')
    ok(pg.evaluate("document.getElementById('mgSt').textContent") in ('GRATIS', 'a 0 ⚡'), 'online: minigioco disponibile (8/12: con le cariche aspetta di finirle)')
    pg.evaluate("(() => { window.NO_NET = true; Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); })()")
    pg.evaluate("(() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => false }); document.dispatchEvent(new Event('visibilitychange')); })()")
    pg.wait_for_function("document.getElementById('mgSt').textContent === 'offline'", timeout=8000)
    t0 = pg.evaluate('__v3.now()')
    ok('Serve internet' in pg.locator('#questBody').inner_text() and t0 >= pg.evaluate('Date.now()') + 3590e3, 'senza rete: «Serve internet», minigioco offline, l\'ora non torna indietro')
    pg.screenshot(path='/tmp/v3shots/c0_offline.png')
    pg.evaluate("window.NO_NET = false"); pg.locator('#qRetry').click()
    pg.wait_for_function("document.querySelectorAll('#questBody .qt').length === 4", timeout=8000)
    ok(True, '«Riprova» con la rete: missioni di nuovo disponibili')
    pg.evaluate("__v3.home()")
    pg.wait_for_timeout(500)
    row = get(['v2', 'players', 'u1'])
    ok(row and row['rank'] >= 1e13 and row['score'] == 0, f'riga nuova in classifica: {row}')
    pg.evaluate('(() => { const P = __v3.P(); P.lvl = 3; P.st = 3; __v3.save(); })()')
    pg.wait_for_timeout(4800)
    sv = get(['v2', 'saves', 'u1']); d = json.loads(sv['data'])
    ok(d.get('g') == 'V3' and d['lvl'] == 3, 'salvataggio nel cloud (il vecchio della v2 non è stato ripreso)')
    ok(get(['v2', 'players', 'u1'])['score'] == 3, 'classifica aggiornata: 3 livelli')
    pg.evaluate("__v3.tab('rankScr')"); pg.locator('.rkTabs [data-rk="all"]').click()   # dal 6/12 si apre sul torneo: si passa alla Generale
    pg.wait_for_function("[...document.querySelectorAll('#rankBody .pd .nm, #rankBody .rk .nm')].filter(e => e.textContent !== '—').length >= 2", timeout=8000)
    names = pg.evaluate("[...document.querySelectorAll('#rankBody .pd1 .nm, #rankBody .pd2 .nm, #rankBody .pd3 .nm, #rankBody .rk .nm')].map(e => e.textContent).filter(t => t !== '—')")
    ok(names == ['Marco', 'Giulia'], f'classifica: prima il livello (Marco liv. 6, Giulia liv. 4), niente righe vecchie: {names}')
    pg.screenshot(path='/tmp/v3shots/c1_classifica_online.png')
    # nome già preso
    pg.evaluate("__v3.set('prof')")
    pg.fill('#pfName', 'Marco'); pg.locator('#pfSave').click(); pg.wait_for_timeout(600)
    ok('già in uso' in pg.locator('#toast').inner_text() and pg.evaluate('__v3.P().name') == 'Giulia', 'nome già preso da un altro: rifiutato')
    # partita più avanti nel cloud (altro telefono): si riprende
    cloud = dict(d); cloud.update({'lvl': 10, 'st': 10, 'updated': d['updated'] + 5000})
    put(['v2', 'saves', 'u1'], {'data': json.dumps(cloud), 'score': 10000, 'updated': cloud['updated'], 'epoch': 0})
    pg.reload(); pg.wait_for_selector('#home.on')
    pg.wait_for_function('__v3.P().lvl === 10', timeout=10000)
    ok(True, 'partita più avanti del cloud ripresa')
    NAV = []; pg.on('framenavigated', lambda f: NAV.append(1)); pg.wait_for_timeout(2500)
    ok(len(NAV) == 0, f'dopo la ripresa dal cloud la pagina non si ricarica di continuo ({len(NAV)} ricariche)')
    # salvataggio di prima del puzzle nel cloud (con le missioni della mappa, senza puzzle), uguale a quello del telefono: niente ricariche
    old = dict(cloud); old.update({'mis': {'0': True, '1': True, '2': True, '3': True}, 'sec': 1, 'found0': True}); old.pop('pz', None); old.pop('sk', None)
    put(['v2', 'saves', 'u1'], {'data': json.dumps(old), 'score': 10000, 'updated': old['updated'], 'epoch': 0})
    pg.reload(); pg.wait_for_selector('#home.on')
    NAV = []; pg.wait_for_timeout(6000)
    ok(len(NAV) <= 1, f'salvataggio di prima nel cloud: la pagina non si ricarica di continuo ({len(NAV)} ricariche)')
    ok(not errs, f'nessun errore: {errs}')

    # Firebase vero (finto) caricato dal modulo, come nell'app: getAuth si blocca come su iPhone, initializeAuth no
    FAKE_APP = "export function initializeApp(c) { return { c }; }"
    FAKE_AUTH = """
      let cb = null, user = null;
      const mk = () => ({ uid: 'n1', isAnonymous: true, getIdToken: async () => 'tok', getIdTokenResult: async () => ({ claims: { iat: Math.floor(Date.now() / 1000) + 7200 } }) });
      export const indexedDBLocalPersistence = { type: 'idb' };
      export function getAuth(app) { window.__getAuth = 1; return { hang: true }; }
      export function initializeAuth(app, o) { window.__initAuth = o && o.persistence && o.persistence.type; return { hang: false }; }
      export function onAuthStateChanged(auth, f) { if (auth.hang) return () => {}; cb = f; setTimeout(() => f(user), 30); return () => {}; }
      export async function signInAnonymously(auth) { user = mk(); setTimeout(() => cb && cb(user), 10); return { user }; }
      export class GoogleAuthProvider {}
    """
    def gst(r):
        js = FAKE_AUTH if r.request.url.endswith('firebase-auth.js') else FAKE_APP
        r.fulfill(status=200, headers={'content-type': 'text/javascript', 'access-control-allow-origin': '*'}, body=js)
    for native in (True, False):
        ctx = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        if native: ctx.add_init_script("""window.Capacitor = { isNativePlatform: () => true, nativePromise: (p, m, o) => {
            (window.__noti = window.__noti || []).push([p, m, JSON.parse(JSON.stringify(o))]);
            return Promise.resolve(m === 'requestPermissions' ? { display: 'granted' } : {}); } };""")
        ctx.route('https://www.gstatic.com/firebasejs/**', gst)
        ctx.route(HOST + '/**', route)
        pg = ctx.new_page()
        pg.goto(BASE); pg.wait_for_selector('#home.on')
        if native:
            pg.wait_for_function("Math.abs(__v3.now() - Date.now() - 7200e3) < 3000", timeout=8000)
            pg.evaluate("__v3.tab('questScr')")
            ok(pg.evaluate('window.__initAuth') == 'idb' and not pg.evaluate('window.__getAuth') and pg.locator('#questBody .qt').count() == 4,
               'nell\'app: accesso con initializeAuth (IndexedDB), ora del server presa, missioni disponibili')
            # notifiche: uscendo dall'app vite piene, cariche piene, minigioco gratis (all'ora del telefono, anche se il server è 2 ore avanti)
            pg.evaluate("(() => { const P = __v3.P(), t = __v3.now(); P.lives = 2; P.livesAt = t - 10 * 60e3; P.ch = 5; P.chAt = t - 2 * 60e3; P.mgAt = t + 3600e3; P.notiAsked = false; __v3.save(); window.__noti = []; })()")
            hide = "(v => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => v }); document.dispatchEvent(new Event('visibilitychange')); })"
            pg.evaluate(hide + "(true)"); pg.wait_for_timeout(300)
            calls = pg.evaluate('window.__noti'); sch = [c for c in calls if c[1] == 'schedule']
            d = pg.evaluate('Date.now()')
            iso_ms = lambda x: datetime.datetime.fromisoformat(x.replace('Z', '+00:00')).timestamp() * 1000
            got = {n['id']: iso_ms(n['schedule']['at']) - d for n in sch[0][2]['notifications']} if sch else {}
            want = {1: 80 * 60e3, 2: 58 * 60e3}                       # 3 (minigioco di nuovo gratis) tolta l'8/12: si gioca solo con le cariche finite
            evn = {k: v for k, v in got.items() if k >= 20}; got = {k: v for k, v in got.items() if k < 20}
            ok(sch and set(got) == {1, 2} and all(abs(got[k] - want[k]) < 5000 for k in want), f'uscendo dall\'app: notifiche vite piene (80 min) e cariche piene (58 min) {got}')
            ok(len(evn) <= 12 and all(evn[k] > 0 for k in evn) and list(evn) == sorted(evn, key=lambda k: evn[k]), f'notifiche degli eventi del mese (id 20–31) nel futuro e in ordine: {len(evn)}')
            pg.evaluate(hide + "(false)"); pg.wait_for_timeout(300)
            ok(pg.evaluate("window.__noti.slice(-2).some(c => c[1] === 'cancel')"), 'tornando nell\'app le notifiche si tolgono')
            pg.evaluate("__v3.P().lvl = 1"); pg.evaluate("__v3.home()"); pg.wait_for_timeout(300)
            ok(pg.evaluate("window.__noti.filter(c => c[1] === 'requestPermissions').length") == 1, 'permesso chiesto tornando alla mappa dopo il primo livello vinto')
            pg.evaluate("__v3.home()"); pg.wait_for_timeout(200)
            ok(pg.evaluate("window.__noti.filter(c => c[1] === 'requestPermissions').length") == 1, 'il permesso si chiede una volta sola')
            pg.evaluate("(() => { document.getElementById('gear').click(); document.querySelector('[data-st=\"snd\"]').click(); })()"); pg.wait_for_timeout(200)
            ok(pg.locator('#notiRow').is_visible(), 'impostazioni: riga «Notifiche» nell\'app')
            pg.locator('#notiBtn').click(); pg.wait_for_timeout(200)
            pg.evaluate("window.__noti = []"); pg.evaluate(hide + "(true)"); pg.wait_for_timeout(300)
            ok(pg.evaluate("__v3.P().noti") is False and not [c for c in pg.evaluate('window.__noti') if c[1] == 'schedule'], 'notifiche spente: uscendo non se ne programmano')
            pg.evaluate(hide + "(false)")
        else:
            pg.wait_for_function("document.getElementById('mgSt').textContent === 'offline'", timeout=25000)
            pg.evaluate("__v3.tab('questScr')")
            ok(pg.evaluate('window.__getAuth') == 1 and 'Serve internet' in pg.locator('#questBody').inner_text(),
               'se l\'accesso non arriva mai: dopo un po\' «Serve internet» e «Riprova», non la clessidra per sempre')
        ctx.close()
    br.close()
srv.shutdown()
print(f'{BAD} su {N} NON vanno' if BAD else f'tutte {N} le prove vanno')
sys.exit(1 if BAD else 0)
