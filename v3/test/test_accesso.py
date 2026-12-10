"""Prove di «Accedi con Apple» nell'app (10/12 sera, l'utente: "perche con la 32 adesso non riesco piu ad accedere???").
Per Firebase un gettone di Apple vale una volta sola: se l'account Apple ha già una partita (dopo «Scollega», su un telefono nuovo)
il collegamento fallisce e per entrare serve un gettone nuovo. Anche «Elimina account» deve cancellare davvero l'utente: se Firebase
vuole un accesso recente si conferma con Apple. App finta (iPhone, plugin SocialLogin finto) e Firebase finto che ricorda i gettoni usati.
Uso: python3 v3/test/test_accesso.py"""
import functools, http.server, json, os, threading, urllib.parse
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N = BAD = 0
def ok(c, msg):
    global N, BAD
    N += 1
    if not c: BAD += 1; print('NO  ', msg)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/v3/?fast=1'
HOST = 'https://mergetest-65a4e-default-rtdb.europe-west1.firebasedatabase.app'
DBS = {'v2': {}}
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
    path = [urllib.parse.unquote(x) for x in u.path[:-5].strip('/').split('/')]
    m = r.request.method
    if m == 'GET': body = get(path)
    elif m == 'PUT': body = json.loads(r.request.post_data); put(path, body)
    elif m == 'DELETE': put(path, None); body = None
    else: body = None
    r.fulfill(status=200, content_type='application/json', body=json.dumps(body), headers={'Access-Control-Allow-Origin': '*'})

# Firebase finto: lo stato del «server» sta in sessionStorage, così resta dopo i ricaricamenti (Scollega, Elimina account)
FAKE = r"""(() => {
  const S = () => JSON.parse(sessionStorage.getItem('srv') || '{"n":0,"t":0,"apple":null,"used":[],"users":{},"cur":null,"log":[]}');
  const W = s => sessionStorage.setItem('srv', JSON.stringify(s));
  const auth = { currentUser: null }; let cb = null;
  const mk = uid => { const u = S().users[uid]; return { uid, isAnonymous: !u.prov.length, providerData: u.prov.map(p => ({ providerId: p })),
    getIdToken: async () => 'tok', getIdTokenResult: async () => ({ claims: { iat: Math.floor(Date.now() / 1000) } }) }; };
  const setCur = uid => { const s = S(); s.cur = uid; W(s); auth.currentUser = uid ? mk(uid) : null; if (cb) setTimeout(() => cb(auth.currentUser), 10); return auth.currentUser; };
  const err = code => Object.assign(new Error(code), { code });
  const use = (cred, what) => { const s = S(); s.log.push(what + ':' + cred.idToken);
    if (s.used.includes(cred.idToken)) { W(s); throw err('auth/missing-or-invalid-nonce'); }   /* «Duplicate credential received» */
    s.used.push(cred.idToken); W(s); };
  function OAuthProvider(id) { this.providerId = id; }
  OAuthProvider.prototype.credential = function (o) { return { providerId: this.providerId, idToken: o.idToken, rawNonce: o.rawNonce }; };
  OAuthProvider.credentialFromError = () => null;                   /* come l'SDK web con Apple: niente credenziale nell'errore */
  function GoogleAuthProvider() {}
  GoogleAuthProvider.credential = t => ({ providerId: 'google.com', idToken: t });
  GoogleAuthProvider.credentialFromError = () => null;
  window.semeAuth = { auth, A: {
    onAuthStateChanged: (a, f) => { cb = f; const s = S(); auth.currentUser = s.cur && s.users[s.cur] ? mk(s.cur) : null; setTimeout(() => f(auth.currentUser), 50); },
    signInAnonymously: async () => { const s = S(); const uid = 'anon' + (++s.n); s.users[uid] = { prov: [], recent: true }; W(s); return { user: setCur(uid) }; },
    linkWithCredential: async (user, cred) => { use(cred, 'link'); const s = S();
      if (s.apple && s.apple !== user.uid) throw err('auth/credential-already-in-use');
      s.apple = user.uid; s.users[user.uid].prov = ['apple.com']; s.users[user.uid].recent = true; W(s);
      const u = mk(user.uid); auth.currentUser = u; return { user: u }; },
    signInWithCredential: async (a, cred) => { use(cred, 'signin'); const s = S();
      if (!s.apple) { const uid = 'apple' + (++s.n); s.users[uid] = { prov: ['apple.com'], recent: true }; s.apple = uid; }
      s.users[s.apple].recent = true; W(s); return { user: setCur(s.apple) }; },
    reauthenticateWithCredential: async (user, cred) => { use(cred, 'reauth'); const s = S();
      if (s.apple !== user.uid) throw err('auth/user-mismatch'); s.users[user.uid].recent = true; W(s); return { user }; },
    deleteUser: async user => { const s = S(); if (!s.users[user.uid].recent) throw err('auth/requires-recent-login');
      delete s.users[user.uid]; if (s.apple === user.uid) s.apple = null; s.log.push('delete:' + user.uid); W(s); setCur(null); },
    signOut: async () => { setCur(null); },
    OAuthProvider, GoogleAuthProvider, reauthenticateWithPopup: async () => { throw err('auth/popup-blocked'); } } };
  /* app finta: iPhone con il plugin SocialLogin; ogni accesso dà un gettone nuovo; window.__cancel = n annulla l'n-esimo accesso da ora */
  window.Capacitor = { isNativePlatform: () => true, getPlatform: () => 'ios', nativePromise: async () => ({}),
    Plugins: { SocialLogin: { initialize: async () => {}, logout: async () => {},
      login: async ({ provider, options }) => { const s = S(); s.t++; s.log.push('sheet:' + provider); W(s);
        if (window.__cancel && --window.__cancel === 0) throw new Error('The operation couldn’t be completed. (com.apple.AuthenticationServices.AuthorizationError error 1001.)');
        if (provider === 'apple' && !(options && options.nonce)) throw new Error('nonce mancante');
        return { result: { idToken: provider + '-tok' + s.t } }; } } } };
  /* avvisi in basso, anche attraverso i ricaricamenti */
  addEventListener('DOMContentLoaded', () => { const t = document.getElementById('toast'); if (t) new MutationObserver(() => { const a = JSON.parse(sessionStorage.getItem('toasts') || '[]'); a.push(t.textContent); sessionStorage.setItem('toasts', JSON.stringify(a)); }).observe(t, { childList: true, characterData: true, subtree: true }); });
})();"""

def srv_state(pg): return json.loads(pg.evaluate("sessionStorage.getItem('srv')") or '{}')
def log_since(pg, n): return srv_state(pg).get('log', [])[n:]
def close_all(pg): pg.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
def toasts(pg): return json.loads(pg.evaluate("sessionStorage.getItem('toasts')") or '[]')
def watch(pg): pg.evaluate("sessionStorage.setItem('toasts', '[]')")
def ready(pg):
    pg.wait_for_selector('#home.on'); pg.wait_for_timeout(1200); close_all(pg)
def profile(pg):
    close_all(pg); pg.evaluate("document.getElementById('set').classList.remove('on')"); pg.locator('#gear').click(); pg.wait_for_timeout(300)

with sync_playwright() as p:
    br = p.chromium.launch(); errs = []
    c = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    c.add_init_script(FAKE); c.route(HOST + '/**', route)
    pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); ready(pg)
    ok(srv_state(pg).get('cur') == 'anon1', 'all\'avvio: account ospite ' + str(srv_state(pg).get('cur')))

    # 1. primo accesso con Apple: si collega all'ospite (un foglio di Apple)
    profile(pg); n0 = len(srv_state(pg)['log']); watch(pg)
    pg.locator('#pfApple').click(); pg.wait_for_timeout(900)
    s = srv_state(pg)
    ok(s['apple'] == 'anon1' and s['cur'] == 'anon1', 'primo accesso: Apple collegato all\'account ospite')
    ok(log_since(pg, n0) == ['sheet:apple', 'link:apple-tok1'], 'primo accesso: un solo foglio di Apple ' + str(log_since(pg, n0)))
    ok(any('collegato' in t for t in toasts(pg)), 'primo accesso: «Account Apple collegato» ' + str(toasts(pg)))
    pg.evaluate("(() => { const P = __v3.P(); P.lvl = 9; P.st = 12; })()")

    # 2. Scollega e di nuovo «Accedi con Apple»: l'account Apple ha già una partita → serve un gettone nuovo (quello del 10/12 sera)
    profile(pg); pg.locator('#pfOut').click(); pg.wait_for_timeout(200); pg.locator('#ov.on #yBtn').click()
    pg.wait_for_timeout(1500); ready(pg)
    ok(srv_state(pg)['cur'] == 'anon2' and pg.evaluate('__v3.P().lvl') == 0, 'Scollega: di nuovo ospite, si riparte da zero')
    profile(pg); n0 = len(srv_state(pg)['log']); watch(pg)
    pg.locator('#pfApple').click(); pg.wait_for_timeout(1500)
    s = srv_state(pg); L = log_since(pg, n0)
    ok(s['cur'] == 'anon1', 'dopo Scollega: si rientra nell\'account Apple ' + str(s['cur']))
    ok(L == ['sheet:apple', 'link:apple-tok2', 'sheet:apple', 'signin:apple-tok3'], 'dopo Scollega: il gettone usato non si riusa, se ne chiede uno nuovo ' + str(L))
    ok(not any('non riuscito' in t for t in toasts(pg)) and any('Conferma ancora con Apple' in t for t in toasts(pg)), 'dopo Scollega: niente errore, «Conferma ancora con Apple» ' + str(toasts(pg)))
    pg.wait_for_timeout(800)
    ok(pg.evaluate('__v3.P().lvl') == 9, 'dopo Scollega: ripresa la partita salvata online (livello 9) ' + str(pg.evaluate('__v3.P().lvl')))

    # 3. secondo foglio di Apple chiuso dal giocatore: resta ospite, col suo nome, senza messaggi d'errore
    profile(pg); pg.locator('#pfOut').click(); pg.wait_for_timeout(200); pg.locator('#ov.on #yBtn').click()
    pg.wait_for_timeout(1500); ready(pg)
    pg.evaluate("(() => { const P = __v3.P(); P.name = 'Prova'; P.nameKey = 'prova'; })()")
    profile(pg); pg.evaluate('window.__cancel = 2'); n0 = len(srv_state(pg)['log']); watch(pg)
    pg.locator('#pfApple').click(); pg.wait_for_timeout(1200)
    s = srv_state(pg)
    ok(s['cur'] == 'anon3' and pg.evaluate('__v3.P().name') == 'Prova', 'secondo foglio chiuso: resta ospite col suo nome ' + str(s['cur']))
    ok(not any('non riuscito' in t for t in toasts(pg)), 'secondo foglio chiuso: nessun errore ' + str(toasts(pg)))

    # 4. Elimina account con un accesso non recente: si conferma con Apple e l'utente si cancella davvero
    profile(pg)
    pg.evaluate("delete window.__cancel"); pg.locator('#pfApple').click(); pg.wait_for_timeout(1500)
    ok(srv_state(pg)['cur'] == 'anon1', 'di nuovo dentro l\'account Apple')
    pg.evaluate("(() => { const s = JSON.parse(sessionStorage.getItem('srv')); s.users.anon1.recent = false; sessionStorage.setItem('srv', JSON.stringify(s)); })()")
    profile(pg); n0 = len(srv_state(pg)['log'])
    pg.locator('#delAccBtn').click(); pg.wait_for_timeout(200); pg.locator('#ov.on #yBtn').click()
    pg.wait_for_timeout(2000); ready(pg)
    s = srv_state(pg); L = log_since(pg, n0)
    ok('anon1' not in s['users'] and s['apple'] is None, 'Elimina account: l\'utente Apple è cancellato davvero ' + str(list(s['users'])))
    ok(len(L) >= 3 and L[0] == 'sheet:apple' and L[1].startswith('reauth:') and L[2] == 'delete:anon1', 'Elimina account: conferma con Apple, poi cancella ' + str(L))
    # dopo l'eliminazione: «Accedi con Apple» collega subito (un foglio), nessuna partita vecchia
    profile(pg); n0 = len(srv_state(pg)['log'])
    pg.locator('#pfApple').click(); pg.wait_for_timeout(1200)
    L = log_since(pg, n0)
    ok(len(L) == 2 and L[0] == 'sheet:apple' and L[1].startswith('link:'), 'dopo l\'eliminazione: un solo foglio, si collega all\'ospite ' + str(L))

    # 5. Elimina account con il foglio di conferma chiuso: dati online cancellati, si esce soltanto (come prima)
    pg.evaluate("(() => { const s = JSON.parse(sessionStorage.getItem('srv')); s.users[s.cur].recent = false; sessionStorage.setItem('srv', JSON.stringify(s)); })()")
    me = srv_state(pg)['cur']
    profile(pg); pg.evaluate('window.__cancel = 1')
    pg.locator('#delAccBtn').click(); pg.wait_for_timeout(200); pg.locator('#ov.on #yBtn').click()
    pg.wait_for_timeout(2000); ready(pg)
    s = srv_state(pg)
    ok(me in s['users'] and s['cur'] != me and not get(['v2', 'players', me]), 'conferma chiusa: dati online cancellati, account solo chiuso ' + str(s['cur']))
    ok(not errs, 'nessun errore nella pagina ' + str(errs[:3]))
    pg.screenshot(path='/tmp/v3shots/a1_accesso.png')
    br.close()
print(f'{N - BAD} su {N} prove vanno' if BAD else f'tutte {N} le prove vanno')
