"""Statistiche vere dei livelli (8/12/2026, per la taratura: l'utente: "son tarate male le difficoltà. è molto difficile il livello 159
mentre è facilissimo il 160, rivedi la designazione facile/difficile con i livelli attuali").

Legge come amministratore il registro del gioco (v2/an/ev/<giorno>/<uid>/<blocco> = { t0, v, e: [[secondi, codice, ...]] }) e per ogni
livello conta: giocatori, partite (ls), vinte (lw, con le mosse avanzate), perse (lf), lasciate (lq), tentativi prima della prima vittoria.
Il repository è pubblico: il risultato esce nel log CIFRATO con la chiave pubblica tools/stats_chiave.pub (la privata è solo di Claude);
in chiaro solo i totali. Lo avvia .github/workflows/stats.yml quando cambia questo file (o a mano).
8/12 (taratura nuova: "quelli che son difficili per me sono facili per l'algoritmo e viceversa"): anche le partite una per una
(«plays»: giocatore anonimo, versione del gioco, ora, evento) per confrontare i giocatori simulati con quelli veri, livello per livello
e versione per versione. Chiave nuova (la privata è solo nella sessione di Claude che legge il log).
Uso: FIREBASE_SA=… python3 tools/stats_livelli.py"""
import base64, gzip, json, os, sys

DB = 'https://mergetest-65a4e-default-rtdb.europe-west1.firebasedatabase.app'


def main():
    sa = os.environ.get('FIREBASE_SA', '').strip()
    if not sa:
        print('Manca FIREBASE_SA')
        return 0
    import requests
    from google.oauth2 import service_account
    import google.auth.transport.requests
    cred = service_account.Credentials.from_service_account_info(json.loads(sa), scopes=[
        'https://www.googleapis.com/auth/firebase.database', 'https://www.googleapis.com/auth/userinfo.email'])
    cred.refresh(google.auth.transport.requests.Request())
    S = requests.Session()

    def get(path, **q):
        q = {k: json.dumps(v) if not isinstance(v, str) else v for k, v in q.items()}
        r = S.get(f'{DB}/{path}.json', params=dict(q, access_token=cred.token), timeout=60)
        r.raise_for_status()
        return r.json()

    days = sorted((get('v2/an/ev', shallow='true') or {}).keys())
    per = {}                                                  # (giocatore, livello) → lista di partite in ordine
    nev = 0
    # 8/12, l'utente: "ho sbloccato il pro e dovrei avere circa 4 ore di vita, invece ho 190h": gli eventi che danno premi, per giocatore (cifrati)
    import hashlib
    ECO = {'iap', 'buy', 'ps', 'pro', 'cw', 'fgc', 'evs', 'pk', 'mg', 'q', 'wk', 'acc', 'bye', 'set', 'pz'}
    eco = {}
    plays = []                                                # 8/12: ogni partita con la versione del gioco (i livelli sono cambiati più volte)
    for d in days:
        users = get(f'v2/an/ev/{d}') or {}
        for u, batches in users.items():
            for b in (batches or {}).values():
                t0 = b.get('t0') or 0
                for e in b.get('e') or []:
                    if len(e) >= 2 and e[1] in ECO:
                        eco.setdefault(hashlib.sha256(u.encode()).hexdigest()[:8], []).append([t0 + (e[0] or 0) * 1000, b.get('v', '')] + e[1:])
                    if len(e) >= 3 and e[1] in ('ls', 'lw', 'lf', 'lq', 'lr', 'm5', 'pw', 'pwb'):
                        plays.append([hashlib.sha256(u.encode()).hexdigest()[:8], b.get('v', ''), t0 + (e[0] or 0) * 1000] + e[1:])
                    if len(e) < 3 or e[1] not in ('ls', 'lw', 'lf', 'lq'):
                        continue
                    nev += 1
                    t = t0 + (e[0] or 0) * 1000
                    lv = e[2]
                    if not isinstance(lv, int):
                        continue
                    per.setdefault((u, lv), []).append((t, e[1], e[3:]))
    out = {}
    for (u, lv), evs in per.items():
        evs.sort(key=lambda x: x[0])
        o = out.setdefault(str(lv), {'pl': 0, 'ls': 0, 'lw': 0, 'lf': 0, 'lq': 0, 'first': [], 'left': [], 'hard': 0, 'secW': []})
        o['pl'] += 1
        tries = 0
        won = False
        for t, k, a in evs:
            o[k] += 1
            if k == 'ls':
                tries += 1
                if len(a) > 1 and a[1]:
                    o['hard'] = 1
            if k == 'lw' and not won:
                won = True
                o['first'].append(max(1, tries))
                if a and isinstance(a[0], (int, float)):
                    o['left'].append(a[0])
                if len(a) > 1 and isinstance(a[1], (int, float)):
                    o['secW'].append(a[1])
        if not won:
            o['first'].append(-max(1, tries))                  # mai vinto: tentativi fatti (negativo)
    for v in eco.values():
        v.sort(key=lambda x: x[0])
    pls = {hashlib.sha256(u.encode()).hexdigest()[:8]: x for u, x in (get('v2/an/pl') or {}).items()}
    data = gzip.compress(json.dumps({'days': len(days), 'events': nev, 'levels': out, 'eco': eco, 'pl': pls, 'plays': plays}, separators=(',', ':')).encode())
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    pub = serialization.load_pem_public_key(open(os.path.join(os.path.dirname(__file__), 'stats_chiave.pub'), 'rb').read())
    key, nonce = AESGCM.generate_key(256), os.urandom(12)
    ek = pub.encrypt(key, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    blob = base64.b64encode(len(ek).to_bytes(2, 'big') + ek + nonce + AESGCM(key).encrypt(nonce, data, None)).decode()
    print(f'giorni: {len(days)}, eventi dei livelli: {nev}, livelli: {len(out)}')
    for i in range(0, len(blob), 3000):
        print('CIFRATO', i // 3000, blob[i:i + 3000])
    print('FINE CIFRATO')
    return 0


if __name__ == '__main__':
    sys.exit(main())
