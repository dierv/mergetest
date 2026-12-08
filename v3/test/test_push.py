"""Prove delle notifiche push degli amici (7/12 sera): il lavoro di GitHub (tools/push_amici.py) con un database e dei telefoni finti,
e la pagina dentro un'app finta (iPhone e Android) che scrive e toglie il suo indirizzo e apre la scheda Amici toccando la notifica.
Uso: python3 v3/test/test_push.py"""
import functools, http.server, io, json, os, sys, threading, urllib.parse, contextlib
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import push_amici as PA

N = BAD = 0
def ok(c, msg):
    global N, BAD
    N += 1
    if not c: BAD += 1; print('NO  ', msg)

# ---------- 1. il lavoro di GitHub, con database e telefoni finti ----------
DAY = PA.DAY
NOW = 1_800_000_000_000
class FakeDb:
    def __init__(self, data): self.d = data; self.patches = []
    def node(self, path):
        d = self.d
        for k in path.split('/'):
            if not isinstance(d, dict) or k not in d: return None
            d = d[k]
        return d
    def get(self, path, **q):
        v = self.node(path)
        if q and isinstance(v, dict): v = {k: x for k, x in v.items() if isinstance(x, dict) and x.get(q['orderBy']) is not None and x[q['orderBy']] >= q['startAt']}
        return json.loads(json.dumps(v))
    def patch(self, path, body):
        if not body: return
        self.patches.append((path, body))
        for k, v in body.items():
            parts = (path + '/' + k).split('/'); d = self.d
            for p in parts[:-1]: d = d.setdefault(p, {})
            if v is None: d.pop(parts[-1], None)
            else: d[parts[-1]] = v
class FakeSend:
    def __init__(self, res=None): self.sent = []; self.res = res or {}
    def send(self, tok, title, body, data, coll):
        self.sent.append({'tok': tok, 'title': title, 'body': body, 'data': data, 'coll': coll})
        return self.res.get(tok, 'ok')

def chal(**kw):
    c = {'a': 'u1', 'b': 'u2', 'an': 'Giulia', 'bn': 'Marco', 'mode': 'lv', 'crit': 'ms', 'g': 5, 'seed': 9, 't0': NOW - 600_000}
    c.update(kw); return c
def db_with(chals, push=None, log=None):
    return FakeDb({'v2': {'chal': chals, 'push': push if push is not None else {
        'u1': {'iA': {'t': 'tokG', 'p': 'ios', 'l': 'it', 'at': NOW - DAY}},
        'u2': {'aB': {'t': 'tokM', 'p': 'android', 'l': 'it', 'at': NOW - DAY}},
        'u3': {'iC': {'t': 'tokL', 'p': 'ios', 'l': 'en', 'at': NOW - DAY}}}, 'pushlog': log or {}}})

# vincitore come nella pagina
ok(PA.winner({'mode': 'mg', 'ra': {'sc': 20}, 'rb': {'sc': 17}}) == 'a', 'minigioco: vince il punteggio più alto')
ok(PA.winner({'mode': 'mg', 'ra': {'sc': 5}, 'rb': {'sc': 5}}) == '', 'minigioco: pari')
ok(PA.winner({'mode': 'lv', 'ra': {'ok': False}, 'rb': {'ok': True, 'ms': 9}}) == 'b', 'caduta: chi arriva all\'oggetto vince')
ok(PA.winner({'mode': 'lv', 'crit': 'mv', 'ra': {'ok': True, 'mv': 12, 'ms': 9}, 'rb': {'ok': True, 'mv': 10, 'ms': 99}}) == 'b', 'caduta, meno mosse')
ok(PA.winner({'mode': 'lv', 'crit': 'ms', 'ra': {'ok': True, 'mv': 12, 'ms': 9}, 'rb': {'ok': True, 'mv': 10, 'ms': 99}}) == 'a', 'caduta, meno tempo')
ok(PA.winner({'mode': 'lv', 'tl': 60, 'ra': {'ok': False, 'bg': 7, 'bmv': 30}, 'rb': {'ok': False, 'bg': 7, 'bmv': 25}}) == 'b', 'caduta a tempo (8/12): a pari pezzo, meno mosse')
ok(PA.winner({'mode': 'lv', 'tl': 60, 'ra': {'ok': False, 'bg': 8, 'bmv': 50}, 'rb': {'ok': False, 'bg': 7, 'bmv': 5}}) == 'a', 'caduta a tempo: il pezzo più alto')
ok(PA.winner({'mode': 'lv', 'ra': {'ok': False, 'bg': 8}, 'rb': {'ok': False, 'bg': 7}}) == '', 'caduta di prima, nessuno finisce: pari')
ok(PA.winner({'mode': 'lv', 'ra': {'ok': False}, 'rb': {'ok': False}}) == '', 'nessuno arriva: pari')

# sfida nuova: avviso a Marco, una volta sola
d = db_with({'c1': chal(ra={'ok': True, 'ms': 5000, 't': NOW - 500_000})}); fcm, apn = FakeSend(), FakeSend()
n = PA.run(d, {'android': fcm, 'ios': apn}, NOW)
ok(len(fcm.sent) == 1 and fcm.sent[0]['tok'] == 'tokM' and fcm.sent[0]['body'] == 'Giulia ti ha sfidato!' and not apn.sent, 'sfida nuova: «Giulia ti ha sfidato!» al telefono di Marco ' + json.dumps(fcm.sent))
ok(fcm.sent[0]['data'] == {'k': 'ch', 'id': 'c1'} and fcm.sent[0]['coll'] == 'c1-nb', 'con l\'id della sfida (per aprire la scheda Amici)')
ok(d.node('v2/pushlog/c1/nb') == NOW and n['mandati'] == 1, 'registro: nb')
PA.run(d, {'android': fcm, 'ios': apn}, NOW + 300_000)
ok(len(fcm.sent) == 1, 'al giro dopo non riparte')
# Marco gioca per secondo, vede il risultato (w) e vince: avviso solo a Giulia
d.d['v2']['chal']['c1']['rb'] = {'ok': True, 'ms': 4000, 't': NOW + 400_000, 'w': 1}
PA.run(d, {'android': fcm, 'ios': apn}, NOW + 600_000)
ok(len(apn.sent) == 1 and apn.sent[0]['tok'] == 'tokG' and apn.sent[0]['body'] == 'Marco ha vinto la sfida' and len(fcm.sent) == 1, 'finita: «Marco ha vinto la sfida» solo a Giulia (Marco l\'ha già visto) ' + json.dumps(apn.sent))
ok(d.node('v2/pushlog/c1/ra') and not d.node('v2/pushlog/c1/rb'), 'registro: ra')
# finita senza che il secondo abbia visto (giocata senza rete): avviso a tutti e due
d = db_with({'c2': chal(crit='mv', ra={'ok': True, 'mv': 9, 't': NOW - 9000}, rb={'ok': True, 'mv': 14, 't': NOW - 4000})}, log={'c2': {'nb': NOW - DAY}}); fcm, apn = FakeSend(), FakeSend()
PA.run(d, {'android': fcm, 'ios': apn}, NOW)
ok([x['body'] for x in apn.sent] == ['Hai vinto la sfida con Marco! Ritira il premio'] and [x['body'] for x in fcm.sent] == ['Giulia ha vinto la sfida'], 'senza w: «Hai vinto…» a Giulia e «Giulia ha vinto» a Marco')
ok(apn.sent[0]['title'] == '🏆 Sfida vinta', 'titolo: «🏆 Sfida vinta»')
# pareggio, in inglese per chi gioca in inglese
d = db_with({'c3': chal(a='u3', an='Luca', mode='mg', ra={'sc': 7, 't': NOW - 9000}, rb={'sc': 7, 't': NOW - 1000, 'w': 1})}, log={'c3': {'nb': 1}}); fcm, apn = FakeSend(), FakeSend()
PA.run(d, {'android': fcm, 'ios': apn}, NOW)
ok([x['body'] for x in apn.sent] == ['Draw with Marco: claim your coins'] and not fcm.sent, 'pareggio in inglese: «Draw with Marco: claim your coins»')
# rifiutata: a chi ha sfidato
d = db_with({'c4': chal(st='no', ra={'ok': True, 't': 1})}, log={'c4': {'nb': 1}}); fcm, apn = FakeSend(), FakeSend()
PA.run(d, {'android': fcm, 'ios': apn}, NOW)
ok([x['body'] for x in apn.sent] == ['Marco ha rifiutato la sfida: ritira le tue monete'] and not fcm.sent, 'rifiutata: avviso a Giulia')
# scaduta: a chi ha pagato (Giulia; Marco solo se ha giocato)
d = db_with({'c5': chal(t0=NOW - 3.5 * DAY, ra={'ok': True, 't': 1}), 'c6': chal(t0=NOW - 3.2 * DAY, rb={'ok': True, 't': 1}), 'c7': chal(t0=NOW - 6 * DAY)}); fcm, apn = FakeSend(), FakeSend()
PA.run(d, {'android': fcm, 'ios': apn}, NOW)
ok(sorted(x['coll'] for x in apn.sent) == ['c5-xa', 'c6-xa'] and [x['coll'] for x in fcm.sent] == ['c6-xb'], 'scaduta: le monete da ritirare a chi le ha pagate; sfide di 6 giorni fa ignorate ' + str([x['coll'] for x in apn.sent + fcm.sent]))
ok(apn.sent[0]['body'] == 'La sfida con Marco è scaduta: ritira le tue monete', 'testo della scaduta')
# indirizzi: non valido → tolto; da riprovare → non segnato; senza telefono → segnato; senza chiave Apple → riprova
d = db_with({'c8': chal(b='u1', bn='Giulia', a='u2', an='Marco')}, push={'u1': {'iA': {'t': 'tokG', 'p': 'ios', 'l': 'it', 'at': NOW}, 'iZ': {'t': 'tokOld', 'p': 'ios', 'l': 'it', 'at': NOW}}})
n = PA.run(d, {'android': FakeSend(), 'ios': FakeSend({'tokOld': 'bad'})}, NOW)
ok(not d.node('v2/push/u1/iZ') and d.node('v2/push/u1/iA') and n['indirizzi tolti'] == 1 and d.node('v2/pushlog/c8/nb'), 'indirizzo non più valido: tolto (l\'altro resta)')
d = db_with({'c9': chal()}); n = PA.run(d, {'android': FakeSend({'tokM': 'retry'}), 'ios': FakeSend()}, NOW)
ok(not d.node('v2/pushlog/c9') and n['da riprovare'] == 1, 'errore passeggero: si riprova al giro dopo')
d = db_with({'c9': chal(b='u9', bn='Anna')}); n = PA.run(d, {'android': FakeSend(), 'ios': FakeSend()}, NOW)
ok(d.node('v2/pushlog/c9/nb') and n['senza telefono'] == 1, 'chi non ha l\'app con le notifiche: segnato e basta')
d = db_with({'c9': chal(b='u1', bn='Giulia', a='u2', an='Marco')}); n = PA.run(d, {'android': FakeSend()}, NOW)
ok(not d.node('v2/pushlog/c9') and n['da riprovare'] == 1, 'iPhone senza chiave Apple: si riprova quando c\'è')
# stesso telefono con due giocatori: vale il più recente; indirizzo vecchio di 100 giorni: tolto
toks, drop = PA.tokens_by_uid({'u1': {'i1': {'t': 'X', 'p': 'ios', 'at': NOW - 5 * DAY}}, 'u4': {'i1': {'t': 'X', 'p': 'ios', 'at': NOW - DAY}},
                               'u5': {'a1': {'t': 'Y', 'p': 'android', 'at': NOW - 100 * DAY}}, 'u6': {'zz': {'t': 'Z'}}}, NOW)
ok(list(toks) == ['u4'] and sorted(drop) == ['u1/i1', 'u5/a1', 'u6/zz'], f'indirizzi doppi, vecchi o rotti: {sorted(drop)}')
# registri vecchi: tolti solo per sfide fuori tempo
d = db_with({'c10': chal()}, log={'c10': {'nb': NOW - 9 * DAY}, 'gone': {'ra': NOW - 9 * DAY}, 'fresh': {'ra': NOW - DAY}})
PA.run(d, {'android': FakeSend(), 'ios': FakeSend()}, NOW)
ok(sorted(d.node('v2/pushlog')) == ['c10', 'fresh'], 'registro: si toglie solo quello delle sfide vecchie ' + str(sorted(d.node('v2/pushlog'))))
# prova a secco: non manda e non scrive
d = db_with({'c11': chal()}); s = FakeSend(); out = io.StringIO()
with contextlib.redirect_stdout(out): PA.run(d, {'android': s, 'ios': s}, NOW, dry=True)
ok(not s.sent and not d.patches and 'manderei' in out.getvalue(), '--prova: niente invii né scritture')
# senza segreti: esce senza errori e senza collegarsi
os.environ.pop('FIREBASE_SA', None); out = io.StringIO()
with contextlib.redirect_stdout(out): r = PA.main()
ok(r == 0 and 'FIREBASE_SA' in out.getvalue(), 'senza FIREBASE_SA: esce (0) senza fare niente')
# chiave .p8: testo, solo il codice in mezzo, o file in base64
import base64
pem = '-----BEGIN PRIVATE KEY-----\nMIGTAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBHkwdwIBAQQg\n-----END PRIVATE KEY-----\n'
ok(PA.apns_key(pem) == pem and PA.apns_key(base64.b64encode(pem.encode()).decode()) == pem, 'chiave .p8: testo o file in base64')
ok(PA.apns_key('MIGTAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBHkwdwIBAQQg').startswith('-----BEGIN PRIVATE KEY-----\nMIGT'), 'chiave .p8: solo il codice')
# gettone per Apple: uguale per tutta la mezz'ora (Apple non vuole gettoni nuovi più spesso di ogni 20 minuti), firma valida
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
k = ec.generate_private_key(ec.SECP256R1())
kpem = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
t0s = 1_800_000_000 // 1800 * 1800
j1, j2, j3 = PA.apns_jwt(kpem, 'KID1', t0s + 60), PA.apns_jwt(kpem, 'KID1', t0s + 1700), PA.apns_jwt(kpem, 'KID1', t0s + 1860)
ok(j1 == j2 and j1 != j3, 'gettone Apple: lo stesso per tutti i giri della mezz\'ora, nuovo dopo')
def b64d(x): return base64.urlsafe_b64decode(x + '=' * (-len(x) % 4))
hd, bd, sg = j1.split('.'); raw = b64d(sg)
try:
    k.public_key().verify(encode_dss_signature(int.from_bytes(raw[:32], 'big'), int.from_bytes(raw[32:], 'big')), (hd + '.' + bd).encode(), ec.ECDSA(hashes.SHA256())); good = True
except Exception: good = False
ok(good and json.loads(b64d(hd)) == {'alg': 'ES256', 'kid': 'KID1'} and json.loads(b64d(bd)) == {'iss': PA.TEAM, 'iat': t0s}, 'gettone Apple: ES256 valido, kid, iss del team, ora a blocchi')
# i testi nei log: niente nomi, uid o indirizzi
d = db_with({'c12': chal()}); out = io.StringIO()
with contextlib.redirect_stdout(out): print(', '.join(f'{k}: {v}' for k, v in PA.run(d, {'android': FakeSend({'tokM': 'err 400 X'}), 'ios': FakeSend()}, NOW).items()))
ok(not any(x in out.getvalue() for x in ('Giulia', 'Marco', 'u1', 'u2', 'tokM', 'tokG')), 'log senza dati personali: ' + out.getvalue().replace('\n', ' | '))
# anche la chiave delle sfide create dalla pagina va bene come chiave del registro
ok(all(PA.message(l, k, 'X')[1] for l in ('it', 'en', 'de') for k in 'nwlpdx'), 'testi per tutte le lingue (le altre in inglese)')

# ---------- 2. la pagina nell'app (finta) ----------
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/v3/?fast=1'
HOST = 'https://mergetest-65a4e-default-rtdb.europe-west1.firebasedatabase.app'
DBS = {'v2': {'players': {'u1': {'name': 'Giulia', 'icon': '🐱', 'world': 1, 'score': 40, 'rank': 1e13 + 40e6, 'top': 30, 'updated': 1}}}}
CNT = {}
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
    m = r.request.method; key = m + ' ' + '/'.join(path[1:3]); CNT[key] = CNT.get(key, 0) + 1
    if m == 'GET': body = get(path)
    elif m == 'PUT': body = json.loads(r.request.post_data); put(path, body)
    elif m == 'DELETE': put(path, None); body = None
    else: body = None
    r.fulfill(status=200, content_type='application/json', body=json.dumps(body), headers={'Access-Control-Allow-Origin': '*'})
AUTH = """window.semeAuth = { auth: {}, A: {
  onAuthStateChanged: (a, cb) => setTimeout(() => cb({ uid: 'u1', isAnonymous: true, getIdToken: async () => 'tok',
    getIdTokenResult: async () => ({ claims: { iat: Math.floor(Date.now() / 1000) } }) }), 50),
  signInAnonymously: async () => {}, GoogleAuthProvider: function () {} } };
if (!localStorage.getItem('semeV3')) localStorage.setItem('semeV2.save', JSON.stringify({ v: 6, name: 'Giulia', icon: '🐱' }));"""
def app(plat, fcm=False):
    return """window.__ev = {}; window.__calls = [];%s
window.__fire = (e, d) => (window.__ev[e] || []).forEach(f => f(d));
window.Capacitor = { isNativePlatform: () => true, getPlatform: () => '%s',
  nativePromise: async (pl, m, o) => { window.__calls.push(pl + '.' + m); return pl === 'LocalNotifications' && m === 'requestPermissions' ? { display: 'granted' } : {}; },
  Plugins: { PushNotifications: {
    addListener: (e, cb) => { (window.__ev[e] = window.__ev[e] || []).push(cb); return { remove: () => {} }; },
    checkPermissions: async () => ({ receive: window.__perm || 'granted' }),
    register: async () => { window.__calls.push('register'); setTimeout(() => window.__fire('registration', { value: window.__tok || 'f00dcafe01' }), 30); },
    createChannel: async o => { window.__calls.push('channel:' + o.id); } } } };""" % (' window.__FCM = 1;' if fcm else '', plat)

with sync_playwright() as p:
    br = p.chromium.launch(); errs = []
    def page(plat, fcm=False):
        c = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        c.add_init_script(AUTH); c.add_init_script(app(plat, fcm)); c.route(HOST + '/**', route)
        pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(plat + ' ' + str(e)))
        pg.goto(BASE); pg.wait_for_selector('#home.on'); pg.wait_for_timeout(1500)
        return pg
    g = page('ios')
    key = g.evaluate("__v3.push.key('f00dcafe01')")
    tok = get(['v2', 'push', 'u1', key])
    ok(g.evaluate('__v3.push.on()') and 'register' in g.evaluate('window.__calls'), 'iPhone: le notifiche degli amici si registrano all\'avvio')
    ok(tok and tok.get('t') == 'f00dcafe01' and tok.get('p') == 'ios' and tok.get('l') == 'it' and tok.get('at', 0) > 0, 'indirizzo scritto in push/u1/' + key + ': ' + json.dumps(tok))
    ok(g.evaluate('__v3.P().pushId') == 'u1/' + key, 'il gioco sa dove l\'ha scritto')
    n0 = CNT.get('PUT push/u1', 0); g.evaluate('__v3.push.reg()'); g.wait_for_timeout(300)
    ok(CNT.get('PUT push/u1', 0) == n0, 'riaprendo: non lo riscrive (una volta a settimana)')
    # notifiche spente nelle Impostazioni: l'indirizzo si toglie; riaccese: torna
    g.evaluate("document.getElementById('notiBtn').click()"); g.wait_for_timeout(400)
    ok(not get(['v2', 'push', 'u1', key]) and not g.evaluate('__v3.P().pushId'), 'notifiche spente: indirizzo tolto')
    g.evaluate("document.getElementById('notiBtn').click()"); g.wait_for_timeout(500)
    ok(get(['v2', 'push', 'u1', key]) and g.evaluate('__v3.P().pushId') == 'u1/' + key, 'notifiche riaccese: indirizzo di nuovo scritto')
    # il telefono cambia indirizzo: il vecchio si toglie
    g.evaluate("window.__fire('registration', { value: 'beef02' })"); g.wait_for_timeout(400)
    k2 = g.evaluate("__v3.push.key('beef02')")
    ok(get(['v2', 'push', 'u1', k2]) and not get(['v2', 'push', 'u1', key]), 'indirizzo nuovo: scritto, il vecchio tolto')
    # notifica arrivata ad app aperta: il gioco guarda subito (avviso e pallino)
    n1 = CNT.get('GET friends/u1', 0); g.evaluate("window.__fire('pushNotificationReceived', { title: 'x' })"); g.wait_for_timeout(500)
    ok(CNT.get('GET friends/u1', 0) > n1, 'notifica ad app aperta: il gioco ricarica amici e sfide')
    # notifica toccata: Classifica › Amici
    g.evaluate("window.__fire('pushNotificationActionPerformed', { actionId: 'tap', notification: { data: { k: 'ch', id: 'c1' } } })"); g.wait_for_timeout(700)
    ok(g.locator('#rankScr.on').count() == 1 and g.evaluate("(document.querySelector('.rkTabs button.on') || {}).dataset?.rk") == 'fr', 'notifica toccata: si apre la scheda Amici')
    g.screenshot(path='/tmp/v3shots/p1_notifica_amici.png')
    # in mezzo a un livello non interrompe
    g.evaluate('__v3.home()'); g.wait_for_timeout(300); g.evaluate('__v3.start(1)'); g.wait_for_timeout(500)
    g.evaluate("window.__fire('pushNotificationActionPerformed', {})"); g.wait_for_timeout(1200)
    ok(g.locator('#game.on').count() == 1, 'notifica toccata durante un livello: il livello resta')
    # Android: senza google-services.json (window.__FCM) niente notifiche push (il plugin farebbe chiudere l'app)
    a = page('android')
    ok(not a.evaluate('__v3.push.on()') and 'register' not in a.evaluate('window.__calls'), 'Android senza google-services.json: niente registrazione')
    a2 = page('android', fcm=True)
    ok(a2.evaluate('__v3.push.on()') and 'register' in a2.evaluate('window.__calls') and 'channel:amici' in a2.evaluate('window.__calls'), 'Android con google-services.json: canale «amici» e registrazione')
    ok(any(v.get('p') == 'android' for v in (get(['v2', 'push', 'u1']) or {}).values()), 'Android: indirizzo scritto')
    # permesso non dato: niente registrazione
    DBS['v2'].pop('push', None)
    c = br.new_context(locale='it-IT'); c.add_init_script(AUTH); c.add_init_script(app('ios') + " window.__perm = 'prompt';"); c.route(HOST + '/**', route)
    q = c.new_page(); q.goto(BASE); q.wait_for_selector('#home.on'); q.wait_for_timeout(1500)
    ok('register' not in q.evaluate('window.__calls') and not get(['v2', 'push']), 'senza permesso: niente registrazione (il permesso lo chiede il gioco dopo il primo livello)')
    ok(not errs, 'nessun errore ' + str(errs[:3]))
    br.close()
print(f'{N - BAD} su {N} prove vanno' if BAD else f'tutte {N} le prove vanno')
