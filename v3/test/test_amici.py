"""Prove di amici, regali e sfide (7/12 sera) con un Firebase finto condiviso da due telefoni (u1 Giulia, u2 Marco).
Uso: python3 v3/test/test_amici.py"""
import functools, http.server, json, os, sys, threading, urllib.parse, time
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import push_amici as PA                                               # il lavoro di GitHub delle notifiche push
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/v3/?fast=1'
HOST = 'https://mergetest-65a4e-default-rtdb.europe-west1.firebasedatabase.app'
N = BAD = 0

SB_CNT = """(() => { const s = __v3.serra.get(), all = s.grid.concat(s.queue || []); return [all.filter(x => x && x.rw === 'C' && x.t === 1).length, all.filter(x => x && x.rw === 'E' && x.t === 3).length, all.filter(x => x && x.rw === 'M' && x.t === 3).length]; })()"""   # premi sulla Scacchiera (anche in coda): [cuori ×1, cariche ×5, monete ×80]

def ok(c, msg):
    global N, BAD
    N += 1
    if not c: BAD += 1; print('NO  ', msg)

DBS = {'v2': {'names': {'giulia': 'u1', 'marco': 'u2'},
              'players': {'u1': {'name': 'Giulia', 'icon': '🐱', 'world': 1, 'score': 40, 'rank': 1e13 + 40e6, 'top': 30, 'updated': 1},
                          'u2': {'name': 'Marco', 'icon': '🐼', 'world': 1, 'score': 12, 'rank': 1e13 + 12e6, 'top': 9, 'updated': 1}}}}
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
DENY = set()
DELS = []                                                             # percorsi cancellati (prova di «Elimina account»)
def route(r):
    u = urllib.parse.urlparse(r.request.url)
    path = [urllib.parse.unquote(x) for x in u.path[:-5].strip('/').split('/')]
    m = r.request.method
    if any(ch in k for k in path for ch in '.#$[]'):
        r.fulfill(status=400, content_type='application/json', body=json.dumps({'error': 'Invalid path'}), headers={'Access-Control-Allow-Origin': '*'}); return
    if len(path) > 1 and path[1] in DENY:
        r.fulfill(status=401, content_type='application/json', body=json.dumps({'error': 'Permission denied'}), headers={'Access-Control-Allow-Origin': '*'}); return
    if m == 'GET': body = get(path)
    elif m == 'PUT': body = json.loads(r.request.post_data); put(path, body)
    elif m == 'DELETE': put(path, None); body = None; DELS.append('/'.join(path))
    else: body = None
    r.fulfill(status=200, content_type='application/json', body=json.dumps(body), headers={'Access-Control-Allow-Origin': '*'})
def auth(uid, name, icon):
    return """window.semeAuth = { auth: {}, A: {
  onAuthStateChanged: (a, cb) => setTimeout(() => cb({ uid: '%s', isAnonymous: true, getIdToken: async () => 'tok',
    getIdTokenResult: async () => ({ claims: { iat: Math.floor(Date.now() / 1000) } }) }), 50),
  signInAnonymously: async () => {}, GoogleAuthProvider: function () {} } };
if (!localStorage.getItem('semeV3')) localStorage.setItem('semeV2.save', JSON.stringify({ v: 6, name: '%s', icon: '%s' }));""" % (uid, name, icon)
def P(pg, expr): return pg.evaluate('(() => { const P = __v3.P(); return ' + expr + '; })()')
def close_all(pg):
    for _ in range(4):
        b = pg.locator('#ov.on button.bt').first
        if not pg.locator('#ov.on').count() or not b.count(): break
        b.click(); pg.wait_for_timeout(150)
with sync_playwright() as p:
    br = p.chromium.launch(); errs = []
    def ctx(uid, name, icon, ua=None):
        c = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True, **({'user_agent': ua} if ua else {}))
        c.add_init_script(auth(uid, name, icon)); c.route(HOST + '/**', route); return c
    c1 = ctx('u1', 'Giulia', '🐱'); g = c1.new_page(); g.on('pageerror', lambda e: errs.append('u1 ' + str(e)))
    g.goto(BASE); g.wait_for_selector('#home.on'); g.wait_for_timeout(1500)
    code = g.evaluate('__v3.ch.code()')
    ok(len(code) == 6 and get(['v2', 'fcode', code]) == 'u1', 'codice amico di Giulia registrato: ' + str(code))
    # Marco apre il link d'invito
    c2 = ctx('u2', 'Marco', '🐼'); m = c2.new_page(); m.on('pageerror', lambda e: errs.append('u2 ' + str(e)))
    m.goto(BASE + '&amico=' + code); m.wait_for_selector('#home.on'); m.wait_for_timeout(1800)
    ok(get(['v2', 'friends', 'u2', 'u1']) and get(['v2', 'friends', 'u1', 'u2']), 'link d\'invito: amici tutti e due')
    ok('Giulia' in m.locator('#toast').inner_text(), 'invito: «Ora sei amico di Giulia!» ' + m.locator('#toast').inner_text())
    # Marco: scheda Amici, regalo a Giulia
    m.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
    m.locator('#tabs [data-tab="rankScr"]').click(); m.wait_for_timeout(300)
    ok(m.locator('#rankScr.on').count() == 1, 'Marco: classifica aperta')
    m.locator('.rkTabs [data-rk="fr"]').click(); m.wait_for_timeout(600)
    ok(m.locator('.frCode b').inner_text() != '…' and m.locator('.rk.fr').count() == 1 and 'Giulia' in m.locator('.rk.fr').inner_text(), 'Marco: scheda Amici col codice e Giulia')
    m.screenshot(path='/tmp/v3shots/c1_amici.png')
    m.locator('.rk.fr [data-fa="gift"]').click(); m.wait_for_timeout(400)
    ok(get(['v2', 'fgift', 'u1', 'u2']) and m.locator('.rk.fr .frB.gift.done').count() == 1, 'Marco regala a Giulia (una volta al giorno)')
    # Giulia prende il regalo
    g.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
    g.locator('#tabs [data-tab="rankScr"]').click(); g.wait_for_timeout(300)
    g.locator('.rkTabs [data-rk="fr"]').click(); g.wait_for_timeout(600)
    l0, c0, n0 = P(g, 'P.lives'), P(g, 'P.ch'), g.evaluate(SB_CNT)
    ok(g.locator('.frGift').count() == 1, 'Giulia: «1 regalo dagli amici»')
    g.locator('.frGift [data-fa="take"]').click(); g.wait_for_timeout(900)
    # 8/12, l'utente: "ritiri e vanno nel tabellone con un'animazione": 1 cuore e 5 cariche diventano premi della Scacchiera
    n1 = g.evaluate(SB_CNT)
    ok(P(g, 'P.lives') == l0 and P(g, 'P.ch') == c0 and n1[0] == n0[0] + 1 and n1[1] == n0[1] + 1 and g.locator('#serraScr.on').count() == 1 and not get(['v2', 'fgift', 'u1', 'u2']),
       f'Giulia: il regalo (1 cuore e 5 cariche) entra nella Scacchiera, regalo tolto ({n0} → {n1})')
    g.evaluate('__v3.home()'); g.locator('#tabs [data-tab="rankScr"]').click(); g.wait_for_timeout(300)
    g.locator('.rkTabs [data-rk="fr"]').click(); g.wait_for_timeout(500)
    # Giulia sfida Marco: caduta, meno mosse, Cespuglietto fiorito (8/12: dal Cespuglietto fiorito, di 2 in 2, 1 minuto)
    co = P(g, 'P.coins')
    g.locator('.rk.fr [data-fa="vs"]').click(); g.wait_for_timeout(300)
    ok(g.locator('#ov.on .chOpt').count() == 3, 'sfida: modo, oggetto, chi vince')
    gs = g.evaluate("[...document.querySelectorAll('#ov.on .chOpt[data-o=\"g\"] button')].map(b => +b.dataset.v)")
    ok(gs == [6, 8, 10] and 'Cespuglietto fiorito' in g.locator('#ov.on .chOpt[data-o="g"]').inner_text(), 'sfida: oggetti dal Cespuglietto fiorito, di 2 in 2 ' + str(gs))
    g.locator('#ov.on .chOpt[data-o="g"] button[data-v="6"]').click(); g.locator('#ov.on .chOpt[data-o="crit"] button[data-v="mv"]').click()
    g.screenshot(path='/tmp/v3shots/c2_sfida.png')
    g.locator('#ov.on #okBtn').click(); g.wait_for_timeout(700)
    chs = get(['v2', 'chal']) or {}; cid = list(chs)[0] if chs else None; ch = chs.get(cid, {})
    ok(cid and all(x not in cid for x in '.#$[]'), 'id della sfida valido per Firebase: ' + str(cid))
    ok(cid and ch.get('a') == 'u1' and ch.get('b') == 'u2' and ch.get('crit') == 'mv' and ch.get('g') == 6 and ch.get('tl') == 60 and get(['v2', 'chin', 'u2', cid]), 'sfida scritta, 1 minuto (e nella lista di Marco)')
    ok(P(g, 'P.coins') == co - 40 and g.locator('#game.on').count() == 1 and g.evaluate('!!__v3.ch.run()'), 'Giulia paga 40 e gioca subito')
    # Giulia gioca davvero: pezzi uguali per tutti e due, fino al Cespuglietto fiorito
    seq_g = []
    for k in range(70):
        if not g.evaluate('!!__v3.ch.run()'): break
        seq_g.append(g.evaluate('__v3.state().cur'))
        g.evaluate("(() => { const r = __v3.ch.run(); if (r) r.t0 = Math.max(r.t0, Date.now() - 30000); })()")   # il minuto (8/12) non deve dipendere dalla velocità della prova
        g.evaluate("""(() => { const s = __v3.state(), V = window.V3; let best = -1, bv = -1e9;
          for (let c = 0; c < s.C; c++) { if (!V.canDrop(s, c)) continue; const t = V.clone(s); const r = V.act(t, c, s.cur);
            const v = r.steps.filter(x => x.t === 'merge').length * 10 + t.best * 30 - (s.R - V.landRow(t, c)) + Math.random(); if (v > bv) { bv = v; best = c; } }
          __v3.drop(best); })()""")
        g.wait_for_timeout(120)
        for _ in range(40):
            if not g.evaluate('__v3.busy()'): break
            g.wait_for_timeout(50)
    g.wait_for_timeout(900)
    ra = get(['v2', 'chal', cid, 'ra']) or {}
    ok(ra.get('ok') and ra.get('mv', 0) > 0 and g.locator('#ov.on .chBig').count() == 1, 'Giulia finisce: risultato scritto ' + json.dumps(ra))
    close_all(g)
    # Marco: avviso «Giulia ti ha sfidato!», pallino rosso sulla Classifica; poi la sfida da giocare (qui finisce in più mosse)
    m.locator('.rkTabs [data-rk="wk"]').click(); m.wait_for_timeout(200); m.locator('.rkTabs [data-rk="fr"]').click(); m.wait_for_timeout(700)
    ok(P(m, "P.chSeen['" + cid + "']") == 'p' and m.locator('#tabs [data-tab="rankScr"].badge').count() == 1 and m.locator('.rkTabs [data-rk="fr"].dot').count() == 1, 'Marco: avviso della sfida nuova e pallino rosso')
    ok('Senza internet' not in m.locator('#rankBody').inner_text() and m.evaluate('!document.getElementById("mg")'), 'avviso senza aver mai aperto il minigioco: niente «Senza internet» (7/12 notte)')
    ok('Giulia ti ha sfidato' in m.locator('#toast').inner_text(), 'avviso in basso: «Giulia ti ha sfidato!» ' + m.locator('#toast').inner_text())
    ok(m.evaluate("[...document.querySelectorAll('#rankBody .frH')].map(h => h.textContent).join('|')").startswith('▾Amici'), 'prima gli amici, poi le sfide: ' + m.evaluate("[...document.querySelectorAll('#rankBody .frH')].map(h => h.textContent).join('|')"))
    m.locator('.frH[data-s="fr"]').click(); m.wait_for_timeout(200)
    ok(m.locator('.rk.fr').count() == 0 and m.locator('.rk.ch').count() >= 1, 'freccetta: la sezione Amici si chiude')
    m.locator('.frH[data-s="fr"]').click(); m.wait_for_timeout(200)
    ok(m.locator('.rk.fr').count() >= 1, 'freccetta: e si riapre')
    ok(m.locator('.rk.ch.play').count() == 1, 'Marco: «Gioca» sulla sfida di Giulia')
    cm = P(m, 'P.coins'); m.locator('.rk.ch.play [data-fa="play"]').click(); m.wait_for_timeout(300)
    m.locator('#ov.on #okBtn').click(); m.wait_for_timeout(500)
    ok(P(m, 'P.coins') == cm - 40 and m.locator('#game.on').count() == 1, 'Marco paga 40 e gioca')
    first = m.evaluate('__v3.state().cur')
    ok(first == seq_g[0], f'stesso primo pezzo per tutti e due ({first} = {seq_g[0]})')
    # Marco fa una mossa, poi il minuto finisce (8/12): conta il pezzo più alto, con le mosse di quando l'ha fatto
    m.evaluate('__v3.drop(0)'); m.wait_for_timeout(600)
    m.evaluate("window.__toasts = []; new MutationObserver(() => window.__toasts.push(document.getElementById('toast').textContent)).observe(document.getElementById('toast'), { childList: true, characterData: true, subtree: true })")
    m.evaluate('__v3.ch.run().t0 -= 61000')
    m.wait_for_function('!__v3.ch.run()', timeout=8000); m.wait_for_timeout(400)
    rb = get(['v2', 'chal', cid, 'rb']) or {}
    ok(not rb.get('ok') and rb.get('bg', 0) >= 1 and rb.get('ms') == 60000 and 'bmv' in rb and any('Tempo scaduto' in t for t in m.evaluate('window.__toasts')), 'Marco: finito il minuto, risultato col pezzo più alto ' + json.dumps(rb))
    ok('Giulia' in m.locator('#ov.on').inner_text(), 'Marco: «Ha vinto Giulia.» ' + m.locator('#ov.on').inner_text().replace('\n', ' '))
    close_all(m)
    ok(P(m, 'P.coins') == cm - 40, 'Marco perde: niente monete')
    W = lambda c: m.evaluate('c => __v3.ch.win(c)', c)
    ok(W({'mode': 'lv', 'tl': 60, 'ra': {'ok': False, 'bg': 7, 'bmv': 30}, 'rb': {'ok': False, 'bg': 6, 'bmv': 9}}) == 'a', 'a tempo: vince il pezzo più alto')
    ok(W({'mode': 'lv', 'tl': 60, 'ra': {'ok': False, 'bg': 7, 'bmv': 30}, 'rb': {'ok': False, 'bg': 7, 'bmv': 25}}) == 'b', 'a tempo: a pari pezzo, meno mosse')
    ok(W({'mode': 'lv', 'tl': 60, 'ra': {'ok': False, 'bg': 7, 'bmv': 25, 'bms': 40000}, 'rb': {'ok': False, 'bg': 7, 'bmv': 25, 'bms': 41000}}) == 'a', 'a tempo: a pari mosse, meno tempo')
    ok(W({'mode': 'lv', 'tl': 60, 'ra': {'ok': True, 'mv': 40, 'ms': 59000}, 'rb': {'ok': False, 'bg': 7, 'bmv': 5}}) == 'a', 'a tempo: chi fa l\'oggetto vince sempre')
    ok(W({'mode': 'lv', 'ra': {'ok': False}, 'rb': {'ok': False}}) == '', 'sfide di prima: nessuno dei due finisce = pari')
    # 7/12 notte: Marco ha giocato per secondo e ha visto chi ha vinto (w): la notifica push (tools/push_amici.py) va solo a Giulia
    rb = get(['v2', 'chal', cid, 'rb']) or {}
    ok(rb.get('w') == 1 and 'w' not in ra, 'Marco ha visto chi ha vinto (w), Giulia no')
    tnow = int(time.time() * 1000)
    jobs = [j for j in PA.plan(get(['v2', 'chal']), {cid: {'nb': 1}}, {'u1': {'i1': {'t': 'T1', 'p': 'ios', 'l': 'it', 'at': tnow}}}, tnow)[0] if j['id'] == cid]
    ok(len(jobs) == 1 and jobs[0]['uid'] == 'u1' and jobs[0]['kind'] == 'w' and jobs[0]['other'] == 'Marco', 'notifica: «Hai vinto la sfida con Marco!» solo a Giulia ' + json.dumps([{k: j[k] for k in ('uid', 'kind', 'other')} for j in jobs]))
    # Giulia vede il risultato: 80 monete e 1 cuore, che entrano nella Scacchiera (8/12)
    c1v, l1v, n0 = P(g, 'P.coins'), P(g, 'P.lives'), g.evaluate(SB_CNT)
    g.locator('.rkTabs [data-rk="wk"]').click(); g.wait_for_timeout(200); g.locator('.rkTabs [data-rk="fr"]').click(); g.wait_for_timeout(800)
    ok(P(g, 'P.coins') == c1v and g.locator('.rk.ch [data-fa="claim"]').count() == 1, 'Giulia vince: il premio aspetta il pulsante «Ritira la vincita»')
    ok(P(g, "P.chSeen['" + cid + "']") == 'd', 'Giulia: avviso «Hai vinto la sfida»')
    g.evaluate("window.__fly = []; new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.classList && n.classList.contains('fly')) window.__fly.push(n.src.split('/').pop()); }))).observe(document.body, { childList: true })")
    g.locator('.rk.ch [data-fa="claim"]').click(force=True); g.wait_for_timeout(900)
    flying = g.evaluate('window.__fly')
    n1 = g.evaluate(SB_CNT)
    ok(P(g, 'P.coins') == c1v and P(g, 'P.lives') == l1v and n1[2] == n0[2] + 1 and n1[0] == n0[0] + 1 and g.locator('#serraScr.on').count() == 1 and 'premio_m3.webp' in flying and 'cuori1.webp' in flying,
       f'«Ritira»: 80 monete e 1 cuore entrano volando nella Scacchiera ({flying})')
    ok(g.locator('.rk.ch [data-fa="claim"]').count() == 0 and g.locator('.rk.ch .chS.win').count() == 1, 'dopo il ritiro: «Vinta!»')
    g.evaluate('__v3.home()'); g.locator('#tabs [data-tab="rankScr"]').click(); g.wait_for_timeout(300)
    g.locator('.rkTabs [data-rk="wk"]').click(); g.wait_for_timeout(200); g.locator('.rkTabs [data-rk="fr"]').click(); g.wait_for_timeout(600)
    ok(P(g, 'P.coins') == c1v and g.evaluate(SB_CNT) == n1, 'il premio si prende una volta sola')
    # sfida scaduta: Giulia ne lancia una che Marco non gioca per 3 giorni → 40 restituite
    put(['v2', 'chal', 'old1'], {'a': 'u1', 'b': 'u2', 'an': 'Giulia', 'bn': 'Marco', 'mode': 'mg', 'crit': 'ms', 'g': 5, 'seed': 7, 't0': int(time.time() * 1000) - 4 * 864e5, 'ra': {'sc': 20, 't': 1}})
    put(['v2', 'chin', 'u1', 'old1'], 1)
    g.evaluate("__v3.P().chPaid.old1 = 1"); cg = P(g, 'P.coins')
    g.locator('.rkTabs [data-rk="wk"]').click(); g.wait_for_timeout(200); g.locator('.rkTabs [data-rk="fr"]').click(); g.wait_for_timeout(800)
    ok(P(g, 'P.coins') == cg and g.locator('.rk.ch [data-fa="claim"]').count() == 1, 'sfida scaduta dopo 3 giorni: «Ritira 40»')
    g.locator('.rk.ch [data-fa="claim"]').click(force=True); g.wait_for_timeout(800)
    ok(P(g, 'P.coins') == cg + 40 and 'Scaduta' in g.locator('#rankBody').inner_text(), 'sfida scaduta: 40 monete restituite, subito in tasca')
    # minigioco: Marco sfida Giulia a Taglia la frutta
    m.locator('.rk.fr [data-fa="vs"]').click(); m.wait_for_timeout(300)
    m.locator('#ov.on .chOpt[data-o="mode"] button[data-v="mg"]').click(); m.locator('#ov.on #okBtn').click(); m.wait_for_timeout(600)
    ok(m.locator('#mg.on').count() == 1 and 'VIA' in m.locator('#mgCard').inner_text(), 'sfida al minigioco: si apre con «VIA!»')
    m.locator('#mgCard [data-mg="play"]').click(); m.wait_for_timeout(300); m.evaluate('MINIGIOCO.test.score(17)'); m.wait_for_timeout(700)
    ok('+' not in m.locator('#mgCard .box').inner_text() and m.locator('#mgCard [data-mg="take"]').count() == 1, 'minigioco in sfida: niente energie in premio, solo i punti')
    m.locator('#mgCard [data-mg="take"]').click(); m.wait_for_timeout(600)
    mid = [k for k, v in (get(['v2', 'chal']) or {}).items() if v.get('a') == 'u2'][0]
    ok((get(['v2', 'chal', mid, 'ra']) or {}).get('sc') == 17, 'minigioco: 17 punti scritti')

    # 7/12 sera: regole dei regali che mancano → gli amici si vedono lo stesso, e si dice cosa non va
    close_all(m); m.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
    if not m.locator('#rankScr.on').count(): m.locator('#tabs [data-tab="rankScr"]').click(); m.wait_for_timeout(300)
    DENY.add('fgift')
    m.locator('.rkTabs [data-rk="wk"]').click(); m.wait_for_timeout(200); m.locator('.rkTabs [data-rk="fr"]').click(); m.wait_for_timeout(700)
    ok(m.locator('.rk.fr').count() >= 1 and 'Accesso negato a: regali' in m.locator('#rankBody').inner_text(), 'regali non leggibili: amici visibili e motivo scritto: ' + m.locator('#rankBody .rkMsg').first.inner_text() if m.locator('#rankBody .rkMsg').count() else 'niente')
    DENY.discard('fgift'); DENY.add('friends')
    m.locator('.rkTabs [data-rk="wk"]').click(); m.wait_for_timeout(200); m.locator('.rkTabs [data-rk="fr"]').click(); m.wait_for_timeout(700)
    ok('Accesso negato a: amici' in m.locator('#rankBody').inner_text(), 'amici non leggibili: lo dice (non «Senza internet»)')
    DENY.discard('friends')
    # invito aperto sul telefono: «Apri nell'app» o «Gioca qui»
    c3 = ctx('u3', 'Luca', '🐸', 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    put(['v2', 'players', 'u3'], {'name': 'Luca', 'icon': '🐸', 'world': 1, 'score': 3, 'rank': 1e13 + 3e6, 'top': 1, 'updated': 1})
    l = c3.new_page(); l.on('pageerror', lambda e: errs.append('u3 ' + str(e)))
    l.goto(BASE + '&amico=' + code); l.wait_for_selector('#home.on'); l.wait_for_timeout(2600)
    ok('Apri nell' in l.locator('#ov.on').inner_text() and not get(['v2', 'friends', 'u3']), 'invito sul telefono: chiede «Apri nell\'app» o «Gioca qui», ancora niente amico')
    l.locator('#ov.on #nBtn').click(); l.wait_for_timeout(900)
    ok(get(['v2', 'friends', 'u3', 'u1']) and get(['v2', 'friends', 'u1', 'u3']), '«Gioca qui»: amico aggiunto sul sito')
    # nell'app: il link stelladrop://amico/CODICE aggiunge l'amico
    l.evaluate(f"__v3.ch.url('stelladrop://amico/{m.evaluate('__v3.ch.code()')}')"); l.wait_for_timeout(900)
    ok(get(['v2', 'friends', 'u3', 'u2']), 'link dell\'app stelladrop://amico/…: amico aggiunto')
    # 10/12 (Apple, regola 1.2): Luca blocca Marco toccandolo tra gli amici → amicizia tolta dalle due parti, Marco sparisce
    l.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
    l.locator('#tabs [data-tab="rankScr"]').click(); l.wait_for_timeout(300)
    l.locator('.rkTabs [data-rk="fr"]').click(); l.wait_for_timeout(900)
    ok(l.locator('.rk.fr').count() == 2, 'Luca: due amici (Giulia e Marco)')
    l.locator('.rk.fr[data-pl="u2"] .nm').click(); l.wait_for_timeout(250)
    ok('Marco' in l.evaluate('__v3.ov()'), 'tocco su un amico: la sua scheda')
    l.locator('#ov.on #blkBtn').click(); l.wait_for_timeout(150); l.locator('#ov.on #yBtn').click(); l.wait_for_timeout(700)
    ok(not get(['v2', 'friends', 'u3', 'u2']) and not get(['v2', 'friends', 'u2', 'u3']) and l.locator('.rk.fr').count() == 1 and l.locator('.rk.fr[data-pl="u2"]').count() == 0,
       'Luca blocca Marco: amicizia tolta dalle due parti, Marco sparisce')
    lcode = l.evaluate('__v3.ch.code()')
    m.evaluate(f"__v3.ch.add('{lcode}')"); m.wait_for_timeout(600)
    ok(get(['v2', 'friends', 'u3', 'u2']), 'Marco ri-aggiunge Luca col codice')
    l.locator('.rkTabs [data-rk="wk"]').click(); l.wait_for_timeout(200); l.locator('.rkTabs [data-rk="fr"]').click(); l.wait_for_timeout(900)
    ok(l.locator('.rk.fr[data-pl="u2"]').count() == 0 and not get(['v2', 'friends', 'u3', 'u2']) and not get(['v2', 'friends', 'u2', 'u3']),
       'per Luca Marco resta bloccato: l\'amicizia si toglie di nuovo')
    # nome tolto dopo le segnalazioni (tools/modera.py scrive names/<nome> = "#bloccato"): il gioco chiede di sceglierne un altro
    l.evaluate('__v3.home()'); l.wait_for_timeout(300)
    ok(P(l, 'P.name') == 'Luca' and get(['v2', 'names', 'luca']) == 'u3', 'Luca ha il suo nome')
    put(['v2', 'names', 'luca'], '#bloccato')
    l.evaluate('__v3.nameCheck()'); l.wait_for_timeout(700)
    ok(P(l, 'P.name') == '' and 'Nome tolto' in l.evaluate('__v3.ov()'), 'nome tolto: «Nome tolto», e il nome non c\'è più')
    l.screenshot(path='/tmp/v3shots/c9_nome_tolto.png')
    l.locator('#ov.on #okBtn').click(); l.wait_for_timeout(300)
    ok(l.locator('#set.on').count() == 1 and l.locator('#pfName').count() == 1, '«Scegli un nome» apre il Profilo')
    # Elimina account: via anche amici (le due parti), regali, sfide ricevute, codice amico e indirizzi per le notifiche
    put(['v2', 'push', 'u3'], {'k1': {'t': 'tok', 'p': 'ios', 'l': 'it', 'at': 1}})
    ok(get(['v2', 'friends', 'u1', 'u3']) and get(['v2', 'fcode', lcode]) == 'u3', 'prima: Luca amico di Giulia, codice amico registrato')
    DELS.clear()
    l.locator('#delAccBtn').click(); l.wait_for_timeout(150); l.locator('#ov.on #yBtn').click(); l.wait_for_timeout(1500)
    ok(not get(['v2', 'friends', 'u1', 'u3']) and 'v2/friends/u3/u1' in DELS and f'v2/fcode/{lcode}' in DELS and not get(['v2', 'push', 'u3']) and not get(['v2', 'players', 'u3']),
       'Elimina account: via amici (le due parti), codice amico, notifiche e classifica ' + str(DELS[:12]))
    # 10/12, l'utente: "dobbiamo mettere anche il tasto scollega, non per forza elimina" e "togli il ricomincia da capo"
    LINKED = """(() => { const out = sessionStorage.getItem('so'), tok = { getIdToken: async () => 'tok', getIdTokenResult: async () => ({ claims: { iat: Math.floor(Date.now() / 1000) } }) };
      window.semeAuth = { auth: {}, A: {
        onAuthStateChanged: (a, cb) => setTimeout(() => cb(out ? Object.assign({ uid: 'u8b', isAnonymous: true, providerData: [] }, tok)
          : Object.assign({ uid: 'u8', isAnonymous: false, email: 'prova@example.com', providerData: [{ providerId: 'apple.com' }] }, tok)), 50),
        signOut: async () => { sessionStorage.setItem('so', '1'); },
        signInAnonymously: async () => {}, GoogleAuthProvider: function () {}, OAuthProvider: function () {} } }; })();"""
    c8 = br.new_context(locale='it-IT', viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    c8.add_init_script(LINKED); c8.route(HOST + '/**', route)
    a = c8.new_page(); a.on('pageerror', lambda e: errs.append('u8 ' + str(e)))
    a.goto(BASE); a.wait_for_selector('#home.on'); a.wait_for_timeout(1500)
    close_all(a); a.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
    a.evaluate("(() => { const P = __v3.P(); P.lvl = 7; P.stars = 9; })()")
    a.locator('#gear').click(); a.wait_for_timeout(300)
    ok('Progressi salvati con Apple' in a.locator('.pfAcc').inner_text() and a.locator('#pfOut').count() == 1 and a.locator('#pfGoogle').count() == 0,
       'account collegato: «Scollega», niente «Accedi»')
    ok(a.locator('#resetBtn').count() == 0 and 'Ricomincia' not in a.locator('#set').inner_text(), '«Ricomincia da capo» tolto')
    a.screenshot(path='/tmp/v3shots/c10_scollega.png')
    a.locator('#pfOut').click(); a.wait_for_timeout(200)
    ok('Scollegare Apple?' in a.evaluate('__v3.ov()'), 'Scollega: chiede conferma')
    a.locator('#ov.on #yBtn').click(); a.wait_for_timeout(1800)
    sv = get(['v2', 'saves', 'u8']) or {}
    ok(sv and json.loads(sv.get('data') or '{}').get('lvl') == 7, 'Scollega: prima i progressi vanno online (livello 7 nel salvataggio di Apple)')
    a.wait_for_selector('#home.on'); a.wait_for_timeout(1200)
    ok(P(a, 'P.lvl') == 0 and a.evaluate("sessionStorage.getItem('so')") == '1' and get(['v2', 'saves', 'u8']), 'Scollega: uscito, sul telefono si riparte da zero, il salvataggio online resta')
    close_all(a); a.evaluate("document.querySelectorAll('#ov.on').forEach(o => o.classList.remove('on'))")
    a.locator('#gear').click(); a.wait_for_timeout(300)
    ok(a.locator('#pfGoogle').count() == 1 and a.locator('#pfOut').count() == 0, 'dopo Scollega: si può accedere di nuovo')
    ok(not errs, 'nessun errore ' + str(errs[:3]))
    br.close()
print(f'{N - BAD} su {N} prove vanno' if BAD else f'tutte {N} le prove vanno')
