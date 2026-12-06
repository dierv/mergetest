"""Acquisti in-app di Stelladrop in App Store Connect (6/12/2026): li crea (o li completa) con la chiave API del team.

Lo usa il workflow .github/workflows/asc.yml (ramo «asc»). Per ogni prodotto: acquisto consumabile, nome e descrizione in
italiano e inglese, prezzo (base Italia, in euro), disponibile in tutti i paesi, screenshot per la revisione di Apple.
Se un pezzo c'è già, lo lascia com'è. Non scrive mai la chiave nei log (il repository è pubblico).

Uso: ASC_KEY_FILE=… ASC_KEY_ID=… ASC_ISSUER_ID=… python3 tools/asc_iap.py
"""
import hashlib, json, os, sys, time
import jwt, requests

BUNDLE = 'com.diervsoft.mergeheim'
API = 'https://api.appstoreconnect.apple.com'
HERE = os.path.dirname(os.path.abspath(__file__))

# id del prodotto, nome di riferimento, prezzo in euro, (nome, descrizione) in italiano e in inglese (nome ≤ 30, descrizione ≤ 45 caratteri)
PRODUCTS = [
    ('mergeheim.monete.1000', 'Monete 1000', '1.99', ('1.000 monete', 'Monete per poteri, vite e mosse'), ('1,000 coins', 'Coins for boosters, lives and moves'), 'shop.png'),
    ('mergeheim.monete.2750', 'Monete 2750', '4.99', ('2.750 monete', 'Monete per poteri, vite e mosse'), ('2,750 coins', 'Coins for boosters, lives and moves'), 'shop.png'),
    ('mergeheim.monete.6000', 'Monete 6000', '9.99', ('6.000 monete', 'Monete per poteri, vite e mosse'), ('6,000 coins', 'Coins for boosters, lives and moves'), 'shop.png'),
    ('mergeheim.pacchetto.piccolo', 'Pacchetto piccolo', '2.99', ('Pacchetto piccolo', '1.500 monete, poteri, vite e cariche'), ('Small pack', '1,500 coins, boosters, lives, charges'), 'shop.png'),
    ('mergeheim.pacchetto.grande', 'Pacchetto grande', '9.99', ('Pacchetto grande', '6.000 monete, poteri, vite e cariche'), ('Big pack', '6,000 coins, boosters, lives, charges'), 'shop.png'),
    ('mergeheim.monete.13000', 'Monete 13000', '19.99', ('13.000 monete', 'Monete per poteri, vite e mosse'), ('13,000 coins', 'Coins for boosters, lives and moves'), 'shop_monete.png'),
    ('mergeheim.monete.35000', 'Monete 35000', '49.99', ('35.000 monete', 'Monete per poteri, vite e mosse'), ('35,000 coins', 'Coins for boosters, lives and moves'), 'shop_monete.png'),
    ('mergeheim.monete.75000', 'Monete 75000', '99.99', ('75.000 monete', 'Monete per poteri, vite e mosse'), ('75,000 coins', 'Coins for boosters, lives and moves'), 'shop_monete.png'),
    ('mergeheim.pacchetto.gigante', 'Pacchetto gigante', '19.99', ('Pacchetto gigante', '14.000 monete, poteri, vite e cariche'), ('Giant pack', '14,000 coins, boosters, lives, charges'), 'shop_pacchetti.png'),
    ('mergeheim.pacchetto.reale', 'Forziere reale', '49.99', ('Forziere reale', '38.000 monete, poteri, vite e cariche'), ('Royal chest', '38,000 coins, boosters, lives, charges'), 'shop_pacchetti.png'),
    ('mergeheim.pacchetto.stelle', 'Tesoro delle stelle', '99.99', ('Tesoro delle stelle', '80.000 monete, poteri, vite e cariche'), ('Star treasure', '80,000 coins, boosters, lives, charges'), 'shop_pacchetti.png'),
    ('mergeheim.scalata.pro', 'Scalata Pro', '9.99', ('Scalata Pro', 'Premi Pro e 8 vite fino a fine mese'), ('Climb Pro', 'Pro rewards and 8 lives until month end'), 'scalata.png'),
]
NOTE = ('Consumable in-game item. Shop: tab "Shop" at the bottom. Scalata Pro: tap the gold medal at the top left of the Home '
        'puzzle, then the green "Attiva" button and the price button. The Pro pass lasts until the end of the current calendar month.')


def token():
    key = open(os.environ['ASC_KEY_FILE']).read()
    now = int(time.time())
    return jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now, 'exp': now + 15 * 60, 'aud': 'appstoreconnect-v1'},
                      key, algorithm='ES256', headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})


S = requests.Session()


def call(method, path, body=None, ok=(200, 201, 204)):
    r = S.request(method, path if path.startswith('http') else API + path, json=body,
                  headers={'Authorization': 'Bearer ' + token(), 'Content-Type': 'application/json'})
    if r.status_code not in ok:
        try:
            errs = r.json().get('errors', [])
            msg = '; '.join(f"{e.get('code')}: {e.get('detail') or e.get('title')}" for e in errs)
        except Exception:
            msg = r.text[:300]
        raise RuntimeError(f'{method} {path.split("?")[0]} → {r.status_code} {msg}')
    return r.json() if r.content else {}


def all_pages(path):
    out, url = [], path
    while url:
        j = call('GET', url)
        out += j.get('data', [])
        url = (j.get('links') or {}).get('next')
    return out


def main():
    app = call('GET', f'/v1/apps?filter[bundleId]={BUNDLE}')['data']
    if not app:
        sys.exit(f'App {BUNDLE} non trovata in App Store Connect')
    app_id = app[0]['id']
    print('App', BUNDLE, 'id', app_id)
    have = {x['attributes']['productId']: x for x in all_pages(f'/v1/apps/{app_id}/inAppPurchasesV2?limit=200')}
    terr = [{'type': 'territories', 'id': t['id']} for t in all_pages('/v1/territories?limit=200')]
    bad = 0
    for pid, ref, eur, it, en, shot in PRODUCTS:
        try:
            print('—', pid)
            if pid in have:
                iap = have[pid]; print('  c\'è già:', iap['attributes'].get('state'))
            else:
                iap = call('POST', '/v2/inAppPurchases', {'data': {'type': 'inAppPurchases', 'attributes': {
                    'name': ref, 'productId': pid, 'inAppPurchaseType': 'CONSUMABLE', 'reviewNote': NOTE, 'familySharable': False},
                    'relationships': {'app': {'data': {'type': 'apps', 'id': app_id}}}}})['data']
                print('  creato')
            iid = iap['id']
            # nomi e descrizioni
            locs = {l['attributes']['locale'] for l in all_pages(f'/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations')}
            for loc, (name, desc) in (('it', it), ('en-US', en)):
                if loc in locs:
                    continue
                call('POST', '/v1/inAppPurchaseLocalizations', {'data': {'type': 'inAppPurchaseLocalizations',
                    'attributes': {'locale': loc, 'name': name, 'description': desc},
                    'relationships': {'inAppPurchaseV2': {'data': {'type': 'inAppPurchases', 'id': iid}}}}})
                print('  testo', loc)
            # prezzo (base Italia)
            try:
                sched = call('GET', f'/v2/inAppPurchases/{iid}/iapPriceSchedule')
                has_price = bool(sched.get('data'))
            except RuntimeError:
                has_price = False
            if not has_price:
                pts = all_pages(f'/v2/inAppPurchases/{iid}/pricePoints?filter[territory]=ITA&limit=200')
                pp = next((p for p in pts if p['attributes'].get('customerPrice') == eur), None)
                if not pp:
                    raise RuntimeError(f'prezzo {eur} € non trovato')
                call('POST', '/v1/inAppPurchasePriceSchedules', {
                    'data': {'type': 'inAppPurchasePriceSchedules', 'relationships': {
                        'inAppPurchase': {'data': {'type': 'inAppPurchases', 'id': iid}},
                        'baseTerritory': {'data': {'type': 'territories', 'id': 'ITA'}},
                        'manualPrices': {'data': [{'type': 'inAppPurchasePrices', 'id': '${p0}'}]}}},
                    'included': [{'type': 'inAppPurchasePrices', 'id': '${p0}', 'attributes': {'startDate': None},
                                  'relationships': {'inAppPurchaseV2': {'data': {'type': 'inAppPurchases', 'id': iid}},
                                                    'inAppPurchasePricePoint': {'data': {'type': 'inAppPurchasePricePoints', 'id': pp['id']}}}}]})
                print('  prezzo', eur, '€')
            # tutti i paesi
            try:
                av = call('GET', f'/v2/inAppPurchases/{iid}/inAppPurchaseAvailability')
                has_av = bool(av.get('data'))
            except RuntimeError:
                has_av = False
            if not has_av:
                call('POST', '/v1/inAppPurchaseAvailabilities', {'data': {'type': 'inAppPurchaseAvailabilities',
                    'attributes': {'availableInNewTerritories': True},
                    'relationships': {'inAppPurchase': {'data': {'type': 'inAppPurchases', 'id': iid}},
                                      'availableTerritories': {'data': terr}}}})
                print('  disponibile in', len(terr), 'paesi')
            # screenshot per la revisione
            try:
                sc = call('GET', f'/v2/inAppPurchases/{iid}/appStoreReviewScreenshot')
                has_sc = bool(sc.get('data'))
            except RuntimeError:
                has_sc = False
            if not has_sc:
                data = open(os.path.join(HERE, 'asc', shot), 'rb').read()
                res = call('POST', '/v1/inAppPurchaseAppStoreReviewScreenshots', {'data': {'type': 'inAppPurchaseAppStoreReviewScreenshots',
                    'attributes': {'fileName': shot, 'fileSize': len(data)},
                    'relationships': {'inAppPurchaseV2': {'data': {'type': 'inAppPurchases', 'id': iid}}}}})['data']
                for op in res['attributes']['uploadOperations']:
                    part = data[op['offset']:op['offset'] + op['length']]
                    r = requests.request(op['method'], op['url'], data=part, headers={h['name']: h['value'] for h in op.get('requestHeaders', [])})
                    if r.status_code >= 300:
                        raise RuntimeError(f'caricamento screenshot → {r.status_code}')
                call('PATCH', f'/v1/inAppPurchaseAppStoreReviewScreenshots/{res["id"]}', {'data': {'type': 'inAppPurchaseAppStoreReviewScreenshots',
                    'id': res['id'], 'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(data).hexdigest()}}})
                print('  screenshot', shot)
        except RuntimeError as e:
            bad += 1
            print('  ERRORE', e)
    print('fatto' if not bad else f'{bad} prodotti con errori')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
