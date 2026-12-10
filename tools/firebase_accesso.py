"""Controllo degli accessi di Firebase Authentication (10/12/2026: nell'app «Accedi con Apple» dice auth/invalid-credential).

Legge come amministratore (segreto FIREBASE_SA), senza cambiare niente:
  - i provider di accesso (anonimo, Google, Apple) e, per Apple, Services ID e bundle accettati;
  - le app iOS registrate nel progetto Firebase.
Nei log (repository pubblico) solo cose non segrete: bundle, Services ID, sì/no. Mai la chiave privata di Apple.
Con MODO=bundle (solo col permesso dell'utente) aggiunge il bundle dell'app iPhone a quelli accettati da «Accedi con Apple»
(appleSignInConfig.bundleIds), poi rilegge. Il 10/12 mancava: Firebase rifiutava il gettone di Apple (auth/invalid-credential).
Con MODO=servizio (solo col permesso dell'utente) mette il bundle anche come «Services ID» del provider, se è vuoto: il gettone
arriva dall'SDK JavaScript di Firebase dentro la pagina, che non manda il bundle; coi soli bundleIds l'errore restava.
Uso: FIREBASE_SA=… [MODO=bundle] python3 tools/firebase_accesso.py
"""
import json, os, sys

PROJECT = 'mergetest-65a4e'
IDT = f'https://identitytoolkit.googleapis.com/admin/v2/projects/{PROJECT}'
BUNDLE = 'com.diervsoft.mergeheim'
FB = f'https://firebase.googleapis.com/v1beta1/projects/{PROJECT}'


def main():
    sa = os.environ.get('FIREBASE_SA', '').strip()
    if not sa:
        print('Manca il segreto FIREBASE_SA')
        return 1
    from google.oauth2 import service_account
    import google.auth.transport.requests, requests
    cred = service_account.Credentials.from_service_account_info(json.loads(sa), scopes=['https://www.googleapis.com/auth/cloud-platform'])
    cred.refresh(google.auth.transport.requests.Request())
    s = requests.Session()
    s.headers['Authorization'] = 'Bearer ' + cred.token

    def get(url):
        r = s.get(url, timeout=30)
        try:
            body = r.json()
        except ValueError:
            body = {}
        if r.status_code != 200:
            err = body.get('error', {}) if isinstance(body, dict) else {}
            print(f'  errore {r.status_code} {err.get("status", "")}: {str(err.get("message", ""))[:160]}')
            return None
        return body

    if os.environ.get('MODO') == 'bundle':
        print('Aggiungo il bundle dell\'app iPhone ad «Accedi con Apple»:')
        cur = get(IDT + '/defaultSupportedIdpConfigs/apple.com') or {}
        have = list((cur.get('appleSignInConfig') or {}).get('bundleIds') or [])
        if BUNDLE in have:
            print('  c\'era già')
        else:
            r = s.patch(IDT + '/defaultSupportedIdpConfigs/apple.com', params={'updateMask': 'appleSignInConfig.bundleIds'},
                        json={'appleSignInConfig': {'bundleIds': have + [BUNDLE]}}, timeout=30)
            print('  fatto' if r.status_code == 200 else f'  errore {r.status_code}: {r.text[:200]}')

    if os.environ.get('MODO') == 'servizio':
        # 10/12 sera, col sì dell'utente: coi soli bundleIds l'errore restava. Il gettone di Apple arriva a Firebase dal suo SDK
        # JavaScript dentro la pagina, che non dice a Firebase il bundle dell'app: Firebase lo confronta col «Services ID» del
        # provider. Rimedio noto delle app Expo: «Services ID» = bundle dell'app. Solo se è vuoto, per non toccare un Services ID vero.
        print('«Services ID» di Accedi con Apple = bundle dell\'app iPhone:')
        cur = get(IDT + '/defaultSupportedIdpConfigs/apple.com') or {}
        if cur.get('clientId') == BUNDLE:
            print('  c\'era già')
        elif cur.get('clientId'):
            print('  c\'è già un altro Services ID: non lo tocco')
        else:
            r = s.patch(IDT + '/defaultSupportedIdpConfigs/apple.com', params={'updateMask': 'clientId'}, json={'clientId': BUNDLE}, timeout=30)
            print('  fatto' if r.status_code == 200 else f'  errore {r.status_code}: {r.text[:200]}')

    print('Accessi (config del progetto):')
    c = get(IDT + '/config')
    if c:
        si = c.get('signIn') or {}
        print('  anonimo:', (si.get('anonymous') or {}).get('enabled'), '| email:', (si.get('email') or {}).get('enabled'))
        print('  domini autorizzati:', ', '.join(c.get('authorizedDomains') or []) or '—')

    print('Provider:')
    l = get(IDT + '/defaultSupportedIdpConfigs')
    for p in (l or {}).get('defaultSupportedIdpConfigs', []):
        print(f'  {p.get("name", "").split("/")[-1]}: attivo {p.get("enabled")}')

    print('Apple (apple.com):')
    a = get(IDT + '/defaultSupportedIdpConfigs/apple.com')
    if a:
        asc = a.get('appleSignInConfig') or {}
        cf = asc.get('codeFlowConfig') or {}
        print('  attivo:', a.get('enabled'))
        print('  Services ID (clientId):', a.get('clientId') or '—')
        print('  bundle accettati (appleSignInConfig.bundleIds):', asc.get('bundleIds') or '—')
        print('  flusso col codice: team', bool(cf.get('teamId')), '| chiave', bool(cf.get('keyId')))

    print('App iOS registrate in Firebase:')
    i = get(FB + '/iosApps')
    if i is not None:
        apps = i.get('apps') or []
        for x in apps:
            print('  ', x.get('bundleId'), '|', x.get('displayName') or '')
        if not apps:
            print('   nessuna')
    print('App Android registrate in Firebase:')
    d = get(FB + '/androidApps')
    if d is not None:
        for x in d.get('apps') or []:
            print('  ', x.get('packageName'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
