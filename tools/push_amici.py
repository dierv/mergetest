"""Notifiche push degli amici di Stelladrop (7/12/2026, l'utente: "si può fare anche una notifica con «pincopallo ti ha sfidato»
e «pincopallo ha vinto»?", poi: "si facciamolo con git hub").

Lo avvia ogni 5 minuti il workflow .github/workflows/push.yml (GitHub può ritardare gli avvii di 5-15 minuti).
Legge dal Realtime Database, come amministratore (account di servizio di Firebase):
  v2/chal/<id>        le sfide (a, b, an, bn, mode, crit, t0, ra, rb, st): solo quelle degli ultimi giorni
  v2/push/<uid>/<k>   gli indirizzi dei telefoni per le notifiche {t, p: ios|android, l: it|en, at}, li scrive l'app
  v2/pushlog/<id>     quello che è già partito: <evento><lato> = ora (nb, ra, rb, da, xa, xb)
e manda:
  sfida nuova                 → a chi è sfidato (b): «Giulia ti ha sfidato!»
  sfida finita                → a chi aveva giocato prima: «Hai vinto la sfida con…», «Marco ha vinto la sfida», «Pareggio con…»;
                                anche all'altro, se non ha visto il risultato quando ha giocato (ra/rb senza w)
  sfida rifiutata             → a chi ha sfidato: le monete da ritirare
  sfida scaduta (3 giorni)    → a chi aveva pagato: le monete da ritirare
iPhone e iPad direttamente al servizio di Apple (APNs, HTTP/2, chiave .p8 del team); Android con Firebase Cloud Messaging (API v1).
Gli indirizzi non più validi (app tolta, notifiche spente) si cancellano. Nei log (il repository è pubblico) solo numeri:
niente nomi, uid, indirizzi o chiavi.

Segreti di GitHub: FIREBASE_SA (file JSON dell'account di servizio), APNS_KEY_P8 (testo della chiave .p8 delle notifiche Apple).
APNS_KEY_ID: codice della chiave (non segreto). Senza FIREBASE_SA non fa niente ed esce senza errori; senza la chiave Apple
salta gli iPhone (e li riprova dopo).
Uso: FIREBASE_SA=… APNS_KEY_P8=… APNS_KEY_ID=… python3 tools/push_amici.py   (--prova: dice cosa manderebbe, senza mandare né scrivere)
"""
import json, os, sys, time

DB = 'https://mergetest-65a4e-default-rtdb.europe-west1.firebasedatabase.app'
PROJECT = 'mergetest-65a4e'
TEAM = '4T9977N43U'
TOPIC = 'com.diervsoft.mergeheim'
DAY = 86400000
CH_DAYS = 3                       # giorni per rispondere (CH_DAYS nella pagina)
LOOK = 5 * DAY                    # sfide guardate: create negli ultimi 5 giorni
LOG_KEEP = 8 * DAY                # il registro di una sfida si toglie dopo 8 giorni
TOK_OLD = 90 * DAY                # indirizzo non rinfrescato da 90 giorni (l'app lo rinfresca ogni settimana): si toglie

TXT = {
    'it': {'n': ('⚔️ Nuova sfida', '{o} ti ha sfidato!'),
           'w': ('🏆 Sfida vinta', 'Hai vinto la sfida con {o}! Ritira il premio'),
           'l': ('⚔️ Sfida finita', '{o} ha vinto la sfida'),
           'p': ('⚔️ Sfida finita', 'Pareggio con {o}: ritira le tue monete'),
           'd': ('⚔️ Sfida rifiutata', '{o} ha rifiutato la sfida: ritira le tue monete'),
           'x': ('⌛ Sfida scaduta', 'La sfida con {o} è scaduta: ritira le tue monete')},
    'en': {'n': ('⚔️ New challenge', '{o} challenged you!'),
           'w': ('🏆 Challenge won', 'You won the challenge with {o}! Claim your prize'),
           'l': ('⚔️ Challenge over', '{o} won the challenge'),
           'p': ('⚔️ Challenge over', 'Draw with {o}: claim your coins'),
           'd': ('⚔️ Challenge declined', '{o} declined the challenge: claim your coins'),
           'x': ('⌛ Challenge expired', 'The challenge with {o} expired: claim your coins')},
    # 10/12: le lingue nuove del gioco (tedesco, francese, spagnolo, portoghese, giapponese)
    'de': {'n': ('⚔️ Neue Herausforderung', '{o} fordert dich heraus!'),
           'w': ('🏆 Herausforderung gewonnen', 'Du hast gegen {o} gewonnen! Hol dir deinen Gewinn'),
           'l': ('⚔️ Herausforderung vorbei', '{o} hat die Herausforderung gewonnen'),
           'p': ('⚔️ Herausforderung vorbei', 'Unentschieden mit {o}: Hol dir deine Münzen'),
           'd': ('⚔️ Herausforderung abgelehnt', '{o} hat die Herausforderung abgelehnt: Hol dir deine Münzen'),
           'x': ('⌛ Herausforderung abgelaufen', 'Die Herausforderung mit {o} ist abgelaufen: Hol dir deine Münzen')},
    'fr': {'n': ('⚔️ Nouveau défi', '{o} te lance un défi\u00a0!'),
           'w': ('🏆 Défi gagné', 'Tu as gagné le défi contre {o}\u00a0! Récupère ton gain'),
           'l': ('⚔️ Défi terminé', '{o} a gagné le défi'),
           'p': ('⚔️ Défi terminé', 'Égalité avec {o}\u00a0: récupère tes pièces'),
           'd': ('⚔️ Défi refusé', '{o} a refusé le défi\u00a0: récupère tes pièces'),
           'x': ('⌛ Défi expiré', 'Le défi avec {o} a expiré\u00a0: récupère tes pièces')},
    'es': {'n': ('⚔️ Nuevo desafío', '¡{o} te ha desafiado!'),
           'w': ('🏆 Desafío ganado', '¡Ganaste el desafío con {o}! Recoge tu premio'),
           'l': ('⚔️ Desafío terminado', '{o} ganó el desafío'),
           'p': ('⚔️ Desafío terminado', 'Empate con {o}: recoge tus monedas'),
           'd': ('⚔️ Desafío rechazado', '{o} rechazó el desafío: recoge tus monedas'),
           'x': ('⌛ Desafío caducado', 'El desafío con {o} caducó: recoge tus monedas')},
    'pt': {'n': ('⚔️ Novo desafio', '{o} desafiou você!'),
           'w': ('🏆 Desafio vencido', 'Você venceu o desafio com {o}! Pegue seu prêmio'),
           'l': ('⚔️ Desafio encerrado', '{o} venceu o desafio'),
           'p': ('⚔️ Desafio encerrado', 'Empate com {o}: pegue suas moedas'),
           'd': ('⚔️ Desafio recusado', '{o} recusou o desafio: pegue suas moedas'),
           'x': ('⌛ Desafio expirado', 'O desafio com {o} expirou: pegue suas moedas')},
    'ja': {'n': ('⚔️ 新しいチャレンジ', '{o}からチャレンジが届きました！'),
           'w': ('🏆 チャレンジ勝利', '{o}とのチャレンジに勝ちました！賞品を受け取ろう'),
           'l': ('⚔️ チャレンジ終了', '{o}がチャレンジに勝ちました'),
           'p': ('⚔️ チャレンジ終了', '{o}と引き分け：コインを受け取ろう'),
           'd': ('⚔️ チャレンジ辞退', '{o}がチャレンジを辞退しました：コインを受け取ろう'),
           'x': ('⌛ チャレンジ期限切れ', '{o}とのチャレンジの期限が切れました：コインを受け取ろう')},
}


def winner(c):
    """'a', 'b' o '' (pareggio): come chWinner nella pagina."""
    A, B = c.get('ra') or {}, c.get('rb') or {}
    if c.get('mode') == 'mg':
        sa, sb = A.get('sc') or 0, B.get('sc') or 0
        return 'a' if sa > sb else 'b' if sb > sa else ''
    if bool(A.get('ok')) != bool(B.get('ok')):
        return 'a' if A.get('ok') else 'b'
    if not A.get('ok'):
        if not c.get('tl'):
            return ''                                   # sfide di prima: nessuno dei due = pari
        # 8/12, sfide a tempo: il pezzo più alto, poi meno mosse, poi meno tempo
        ka = (-(A.get('bg') or 0), A.get('bmv') or 0, A.get('bms') or 0)
        kb = (-(B.get('bg') or 0), B.get('bmv') or 0, B.get('bms') or 0)
        return 'a' if ka < kb else 'b' if kb < ka else ''
    if c.get('crit') == 'mv' and A.get('mv') != B.get('mv'):
        return 'a' if (A.get('mv') or 0) < (B.get('mv') or 0) else 'b'
    ma, mb = A.get('ms') or 0, B.get('ms') or 0
    return 'a' if ma < mb else 'b' if mb < ma else ''


def name(c, side):
    n = str(c.get(side + 'n') or '').strip()[:16]
    return n or '…'


def events(c, now):
    """Gli avvisi che una sfida chiede adesso: [(chiave del registro, lato, tipo di testo, nome dell'altro)]."""
    a, b, t0 = c.get('a'), c.get('b'), c.get('t0')
    if not a or not b or not isinstance(t0, (int, float)):
        return []
    ra, rb = c.get('ra'), c.get('rb')
    if c.get('st') == 'no':                                    # rifiutata: chi ha sfidato riprende le monete
        return [('da', 'a', 'd', name(c, 'b'))]
    if ra and rb:
        w = winner(c)
        first = 'a' if (ra.get('t') or 0) <= (rb.get('t') or 0) else 'b'
        out = []
        for side in ('a', 'b'):
            mine = ra if side == 'a' else rb
            if side != first and mine.get('w'):              # ha giocato per secondo e ha già visto chi ha vinto
                continue
            out.append(('r' + side, side, 'p' if not w else 'w' if w == side else 'l', name(c, 'b' if side == 'a' else 'a')))
        return out
    if now > t0 + CH_DAYS * DAY:                               # scaduta: chi ha pagato riprende le monete
        out = [('xa', 'a', 'x', name(c, 'b'))]
        if rb:
            out.append(('xb', 'b', 'x', name(c, 'a')))
        return out
    if not rb:
        return [('nb', 'b', 'n', name(c, 'a'))]
    return []


def tokens_by_uid(push, now):
    """{uid: [(chiave, voce)]} con gli indirizzi validi, più gli indirizzi da togliere (vecchi o doppi)."""
    seen, drop = {}, []
    for uid, devs in (push or {}).items():
        if not isinstance(devs, dict):
            continue
        for k, d in devs.items():
            if not isinstance(d, dict) or not isinstance(d.get('t'), str) or d.get('p') not in ('ios', 'android'):
                drop.append(f'{uid}/{k}')
                continue
            at = d.get('at') if isinstance(d.get('at'), (int, float)) else 0
            if now - at > TOK_OLD:
                drop.append(f'{uid}/{k}')
                continue
            old = seen.get(d['t'])
            if old and old[2] >= at:                           # stesso telefono con un altro giocatore: vale il più recente
                drop.append(f'{uid}/{k}')
                continue
            if old:
                drop.append(f'{old[0]}/{old[1]}')
            seen[d['t']] = (uid, k, at, d)
    out = {}
    for uid, k, at, d in seen.values():
        out.setdefault(uid, []).append((k, d))
    return out, drop


def plan(chals, log, push, now):
    """Cosa mandare: [{'id', 'ev', 'uid', 'kind', 'other'}], quali indirizzi togliere e quali registri vecchi cancellare."""
    toks, drop = tokens_by_uid(push, now)
    jobs = []
    for cid, c in (chals or {}).items():
        if not isinstance(c, dict) or not isinstance(c.get('t0'), (int, float)) or now - c['t0'] > LOOK:
            continue
        done = (log or {}).get(cid) or {}
        for ev, side, kind, other in events(c, now):
            if ev in done:
                continue
            jobs.append({'id': cid, 'ev': ev, 'uid': c[side], 'kind': kind, 'other': other, 'devs': toks.get(c[side], [])})
    old = []                                                   # registri da togliere: sfida fuori tempo e niente di nuovo da 8 giorni
    for cid, e in (log or {}).items():
        ts = [v for v in e.values() if isinstance(v, (int, float))] if isinstance(e, dict) else []
        c = (chals or {}).get(cid)
        gone = not isinstance(c, dict) or not isinstance(c.get('t0'), (int, float)) or now - c['t0'] > LOOK
        if gone and (not ts or now - max(ts) > LOG_KEEP):
            old.append(cid)
    return jobs, drop, sorted(old)


def message(lang, kind, other):
    t = TXT.get(lang) or TXT['en']
    title, body = t[kind]
    return title, body.format(o=other)


# ---------- collegamenti (solo con i segreti) ----------

class Google:
    """Accesso con l'account di servizio: un token per il database e per Firebase Cloud Messaging."""
    def __init__(self, sa_json):
        from google.oauth2 import service_account
        import google.auth.transport.requests
        info = json.loads(sa_json)
        self.cred = service_account.Credentials.from_service_account_info(info, scopes=[
            'https://www.googleapis.com/auth/firebase.database', 'https://www.googleapis.com/auth/userinfo.email',
            'https://www.googleapis.com/auth/firebase.messaging'])
        self.req = google.auth.transport.requests.Request()
        self.cred.refresh(self.req)

    def token(self):
        if not self.cred.valid:
            self.cred.refresh(self.req)
        return self.cred.token


class Rtdb:
    def __init__(self, g):
        import requests
        self.g, self.s = g, requests.Session()

    def get(self, path, **q):
        q = {k: json.dumps(v) for k, v in q.items()}
        r = self.s.get(f'{DB}/{path}.json', params=dict(q, access_token=self.g.token()), timeout=30)
        if r.status_code == 400 and q:                         # niente indice (.indexOn) nelle regole: si legge tutto
            print('(manca l\'indice t0 nelle regole: lettura completa)')
            return self.get(path)
        r.raise_for_status()
        return r.json()

    def patch(self, path, body):
        if not body:
            return
        r = self.s.patch(f'{DB}/{path}.json', params={'access_token': self.g.token()}, data=json.dumps(body), timeout=30)
        r.raise_for_status()


def apns_jwt(key_pem, key_id, now_s):
    """Gettone per APNs (ES256). Apple rifiuta (429 TooManyProviderTokenUpdates) chi lo rifà più spesso di ogni 20 minuti, e ogni giro
    è un programma nuovo: ora di emissione a blocchi di 30 minuti e firma deterministica, così tutti i giri della stessa mezz'ora
    mandano lo stesso gettone (mai più vecchio di 60 minuti)."""
    import base64
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b'=')
    head = b64(json.dumps({'alg': 'ES256', 'kid': key_id}, separators=(',', ':')).encode())
    body = b64(json.dumps({'iss': TEAM, 'iat': int(now_s) // 1800 * 1800}, separators=(',', ':')).encode())
    key = serialization.load_pem_private_key(key_pem.encode(), password=None)
    try:
        der = key.sign(head + b'.' + body, ec.ECDSA(hashes.SHA256(), deterministic_signing=True))
    except Exception:                                          # OpenSSL vecchio: firma normale
        der = key.sign(head + b'.' + body, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)
    return (head + b'.' + body + b'.' + b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))).decode()


class Apns:
    def __init__(self, key_pem, key_id):
        import httpx
        self.jwt = apns_jwt(key_pem, key_id, time.time())
        self.c = httpx.Client(http2=True, timeout=20)

    def send(self, tok, title, body, data, coll):
        payload = dict(data, aps={'alert': {'title': title, 'body': body}, 'sound': 'default', 'thread-id': 'amici'})
        h = {'authorization': 'bearer ' + self.jwt, 'apns-topic': TOPIC, 'apns-push-type': 'alert', 'apns-priority': '10',
             'apns-expiration': str(int(time.time()) + CH_DAYS * 86400), 'apns-collapse-id': coll[:64]}
        why = ''
        for host in ('api.push.apple.com', 'api.sandbox.push.apple.com'):   # le app di TestFlight e dell'App Store usano il primo
            try:
                r = self.c.post(f'https://{host}/3/device/{tok}', headers=h, content=json.dumps(payload).encode())
            except Exception:
                return 'retry'
            if r.status_code == 200:
                return 'ok'
            try:
                why = (r.json() or {}).get('reason', '')
            except Exception:
                why = ''
            if r.status_code == 400 and why == 'BadDeviceToken':
                continue                                       # forse è un indirizzo di prova (sandbox)
            if r.status_code == 410 or why in ('Unregistered', 'DeviceTokenNotForTopic'):
                return 'bad'
            if r.status_code == 429 or r.status_code >= 500:
                return 'retry'
            return 'err ' + str(r.status_code) + ' ' + why
        return 'bad'


class Fcm:
    def __init__(self, g):
        import requests
        self.g, self.s = g, requests.Session()

    def send(self, tok, title, body, data, coll):
        msg = {'message': {'token': tok, 'notification': {'title': title, 'body': body}, 'data': {k: str(v) for k, v in data.items()},
                           'android': {'priority': 'HIGH', 'ttl': f'{CH_DAYS * 86400}s', 'collapse_key': coll,
                                       'notification': {'channel_id': 'amici', 'icon': 'ic_stat_star', 'color': '#f4b400', 'tag': coll}}}}
        try:
            r = self.s.post(f'https://fcm.googleapis.com/v1/projects/{PROJECT}/messages:send',
                            headers={'Authorization': 'Bearer ' + self.g.token()}, json=msg, timeout=20)
        except Exception:
            return 'retry'
        if r.ok:
            return 'ok'
        try:
            err = r.json().get('error', {})
        except Exception:
            err = {}
        codes = {d.get('errorCode') for d in err.get('details', []) if isinstance(d, dict)}
        if r.status_code == 404 or 'UNREGISTERED' in codes or (r.status_code == 400 and 'registration token' in str(err.get('message', '')).lower()):
            return 'bad'
        if r.status_code == 429 or r.status_code >= 500:
            return 'retry'
        return 'err ' + str(r.status_code) + ' ' + ','.join(sorted(c for c in codes if c))


def apns_key(raw):
    raw = (raw or '').strip()
    if not raw:
        return ''
    if 'BEGIN PRIVATE KEY' in raw:
        return raw.replace('\r', '') + '\n'
    import base64, textwrap
    b = ''.join(raw.split())
    try:                                                       # anche il file .p8 intero in base64
        d = base64.b64decode(b).decode()
        if 'BEGIN PRIVATE KEY' in d:
            return d
    except Exception:
        pass
    return '-----BEGIN PRIVATE KEY-----\n' + '\n'.join(textwrap.wrap(b, 64)) + '\n-----END PRIVATE KEY-----\n'


def run(db, senders, now, dry=False):
    """Un giro: legge, manda, scrive il registro. Ritorna i conti (solo numeri)."""
    chals = db.get('v2/chal', orderBy='t0', startAt=now - LOOK) or {}
    log = db.get('v2/pushlog') or {}
    push = db.get('v2/push') or {}
    jobs, drop, old = plan(chals, log, push, now)
    n = {'sfide': len(chals), 'avvisi': len(jobs), 'mandati': 0, 'senza telefono': 0, 'da riprovare': 0, 'errori': 0,
         'indirizzi tolti': 0, 'registri tolti': 0}
    logw, bad = {}, set(drop)
    for j in jobs:
        retry = False
        if not j['devs']:
            n['senza telefono'] += 1
        for k, d in j['devs']:
            snd = senders.get(d['p'])
            if not snd:                                        # chiave Apple non ancora messa: si riprova al prossimo giro
                retry = True
                continue
            title, body = message(d.get('l'), j['kind'], j['other'])
            res = 'ok' if dry else snd.send(d['t'], title, body, {'k': 'ch', 'id': j['id']}, f"{j['id']}-{j['ev']}")
            if dry:
                print('  manderei:', d['p'], j['kind'])
            if res == 'ok':
                n['mandati'] += 1
            elif res == 'bad':
                bad.add(f"{j['uid']}/{k}")
            elif res == 'retry':
                retry = True
            else:
                n['errori'] += 1
                print('  errore:', d['p'], res)
        if retry:
            n['da riprovare'] += 1
        else:
            logw[f"{j['id']}/{j['ev']}"] = now
    for cid in old:
        logw[cid] = None
        n['registri tolti'] += 1
    n['indirizzi tolti'] = len(bad)
    if not dry:
        db.patch('v2/pushlog', logw)
        db.patch('v2/push', {p: None for p in sorted(bad)})
    return n


def main():
    dry = '--prova' in sys.argv
    sa = os.environ.get('FIREBASE_SA', '').strip()
    if not sa:
        print('Manca FIREBASE_SA: nessuna notifica (va bene finché non è configurato).')
        return 0
    g = Google(sa)
    senders = {'android': Fcm(g)}
    key, kid = apns_key(os.environ.get('APNS_KEY_P8')), os.environ.get('APNS_KEY_ID', '').strip()
    if key and kid:
        senders['ios'] = Apns(key, kid)
    else:
        print('iPhone: manca la chiave APNs (APNS_KEY_P8 e APNS_KEY_ID), per ora solo Android')
    n = run(Rtdb(g), senders, int(time.time() * 1000), dry)
    print(', '.join(f'{k}: {v}' for k, v in n.items()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
