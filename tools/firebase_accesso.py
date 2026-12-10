"""Controllo degli accessi di Firebase Authentication (10/12/2026: nell'app «Accedi con Apple» dice auth/invalid-credential).

Legge come amministratore (segreto FIREBASE_SA), senza cambiare niente:
  - i provider di accesso (anonimo, Google, Apple) e, per Apple, Services ID e bundle accettati;
  - le app iOS registrate nel progetto Firebase.
Nei log (repository pubblico) solo cose non segrete: bundle, Services ID, sì/no. Mai la chiave privata di Apple.
Uso: FIREBASE_SA=… python3 tools/firebase_accesso.py
"""
import json, os, sys

PROJECT = 'mergetest-65a4e'
IDT = f'https://identitytoolkit.googleapis.com/admin/v2/projects/{PROJECT}'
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
