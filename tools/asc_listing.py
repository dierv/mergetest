"""Scheda di Stelladrop su App Store Connect (6/12/2026): testi, categorie, copyright e schermate.
11/12: anche tedesco, francese, spagnolo, portoghese e giapponese, più le varianti che servono nei vari App Store
(inglese UK/Australia/Canada, francese del Canada, spagnolo del Messico per l'America Latina, portoghese del Portogallo).
Se non c'è una versione modificabile e in scheda.json c'è "version" (es. "1.0.1"), la crea: la scheda nuova esce con quella versione.

Lo usa il workflow .github/workflows/asc.yml. Testi in tools/scheda.json, schermate in tools/asc/scheda/
(iphone_<lingua>_<n>.jpg 1290×2796 e ipad_<lingua>_<n>.jpg 2048×2732). Le schermate già caricate vengono sostituite.
Classificazione per età: stampa le domande e mette «nessuno» a quelle classiche (niente violenza, niente gioco d'azzardo…).
Uso: ASC_KEY_FILE=… ASC_KEY_ID=… ASC_ISSUER_ID=… python3 tools/asc_listing.py
"""
import hashlib, json, os, sys
import requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asc_iap import call, all_pages, BUNDLE, HERE

S = json.load(open(os.path.join(HERE, 'scheda.json')))
# (testi in scheda.json, lingua di App Store Connect, schermate) — una riga per ogni lingua della scheda
LOC = [('it', 'it', 'it'), ('en', 'en-US', 'en'), ('en', 'en-GB', 'en'), ('en', 'en-AU', 'en'), ('en', 'en-CA', 'en'),
       ('de', 'de-DE', 'de'), ('fr', 'fr-FR', 'fr'), ('fr', 'fr-CA', 'fr'), ('es', 'es-ES', 'es'), ('es-MX', 'es-MX', 'es'),
       ('pt', 'pt-BR', 'pt'), ('pt-PT', 'pt-PT', 'pt'), ('ja', 'ja', 'ja')]
SETS = {'iphone': 'APP_IPHONE_67', 'ipad': 'APP_IPAD_PRO_3GEN_129'}
EDIT = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED', 'WAITING_FOR_REVIEW', 'INVALID_BINARY'}
bad = 0


def step(name, fn):
    global bad
    try:
        fn()
    except RuntimeError as e:
        bad += 1
        print('  ERRORE', name, '→', e)


app = call('GET', f'/v1/apps?filter[bundleId]={BUNDLE}')['data'][0]
app_id = app['id']
print('App', app['attributes']['name'], app_id, 'lingua principale:', app['attributes'].get('primaryLocale'))

# ---------- versione nuova, se serve (la scheda di una versione già in vendita non si cambia) ----------
def editable(v):
    return v['attributes'].get('appStoreState') in EDIT or v['attributes'].get('appVersionState') in EDIT
vers = call('GET', f'/v1/apps/{app_id}/appStoreVersions?filter[platform]=IOS&limit=20')['data']
if not any(editable(v) for v in vers) and S.get('version'):
    nv = call('POST', '/v1/appStoreVersions', {'data': {'type': 'appStoreVersions', 'attributes': {'platform': 'IOS', 'versionString': S['version']},
        'relationships': {'app': {'data': {'type': 'apps', 'id': app_id}}}}})['data']
    print('Versione nuova creata:', nv['attributes']['versionString'])

# ---------- informazioni dell'app: nome, sottotitolo, privacy, categorie ----------
infos = call('GET', f'/v1/apps/{app_id}/appInfos')['data']
ist = lambda i: i['attributes'].get('appStoreState') or i['attributes'].get('state')
info = next((i for i in infos if ist(i) in EDIT), None) or next((i for i in infos if ist(i) == 'READY_FOR_DISTRIBUTION'), infos[0])
print('appInfo', info['id'], info['attributes'].get('appStoreState') or info['attributes'].get('state'))
step('categorie', lambda: call('PATCH', f'/v1/appInfos/{info["id"]}', {'data': {'type': 'appInfos', 'id': info['id'], 'relationships': {
    'primaryCategory': {'data': {'type': 'appCategories', 'id': 'GAMES'}},
    'primarySubcategoryOne': {'data': {'type': 'appCategories', 'id': 'GAMES_PUZZLE'}},
    'primarySubcategoryTwo': {'data': {'type': 'appCategories', 'id': 'GAMES_CASUAL'}}}}}))
have = {l['attributes']['locale']: l for l in call('GET', f'/v1/appInfos/{info["id"]}/appInfoLocalizations')['data']}
print('lingue (info):', ', '.join(have))
for k, loc, _ in LOC:
    t = S[k]
    attrs = {'name': t['name'], 'subtitle': t['subtitle'], 'privacyPolicyUrl': S['privacy_url']}
    if loc in have:
        step('info ' + loc, lambda: call('PATCH', f'/v1/appInfoLocalizations/{have[loc]["id"]}', {'data': {'type': 'appInfoLocalizations', 'id': have[loc]['id'], 'attributes': attrs}}))
    else:
        step('info ' + loc, lambda: call('POST', '/v1/appInfoLocalizations', {'data': {'type': 'appInfoLocalizations', 'attributes': dict(attrs, locale=loc),
            'relationships': {'appInfo': {'data': {'type': 'appInfos', 'id': info['id']}}}}}))
    print('  info', loc, 'ok')

# ---------- contenuti di terzi, prezzo (gratis) e paesi (tutti) ----------
step('contenuti', lambda: call('PATCH', f'/v1/apps/{app_id}', {'data': {'type': 'apps', 'id': app_id, 'attributes': {'contentRightsDeclaration': 'DOES_NOT_USE_THIRD_PARTY_CONTENT'}}}))


def price():
    try:
        call('GET', f'/v1/apps/{app_id}/appPriceSchedule?include=manualPrices')
        print('  prezzo: già impostato'); return
    except RuntimeError as e:
        if '404' not in str(e): raise
    free = next(p for p in all_pages(f'/v1/apps/{app_id}/appPricePoints?filter[territory]=ITA&limit=200') if float(p['attributes']['customerPrice']) == 0)
    call('POST', '/v1/appPriceSchedules', {'data': {'type': 'appPriceSchedules', 'relationships': {
        'app': {'data': {'type': 'apps', 'id': app_id}}, 'baseTerritory': {'data': {'type': 'territories', 'id': 'ITA'}},
        'manualPrices': {'data': [{'type': 'appPrices', 'id': '${p0}'}]}}},
        'included': [{'type': 'appPrices', 'id': '${p0}', 'attributes': {'startDate': None},
                      'relationships': {'appPricePoint': {'data': {'type': 'appPricePoints', 'id': free['id']}}}}]})
    print('  prezzo: gratis')
step('prezzo', price)


def avail():
    try:
        a = call('GET', f'/v1/apps/{app_id}/appAvailabilityV2')
        if a.get('data'): print('  paesi: già impostati'); return
    except RuntimeError as e:
        if '404' not in str(e): raise
    terr = [t['id'] for t in all_pages('/v1/territories?limit=200')]
    call('POST', '/v2/appAvailabilities', {'data': {'type': 'appAvailabilities', 'attributes': {'availableInNewTerritories': True}, 'relationships': {
        'app': {'data': {'type': 'apps', 'id': app_id}},
        'territoryAvailabilities': {'data': [{'type': 'territoryAvailabilities', 'id': f'${{t{k}}}'} for k in range(len(terr))]}}},
        'included': [{'type': 'territoryAvailabilities', 'id': f'${{t{k}}}', 'attributes': {'available': True},
                      'relationships': {'territory': {'data': {'type': 'territories', 'id': t}}}} for k, t in enumerate(terr)]})
    print('  paesi:', len(terr))
step('paesi', avail)

# ---------- classificazione per età ----------
def age():
    a = call('GET', f'/v1/appInfos/{info["id"]}/ageRatingDeclaration')['data']
    print('  domande età:', json.dumps(a['attributes'], ensure_ascii=False))
    none = {}
    for key, v in a['attributes'].items():
        if key in ('kidsAgeBand', 'ageRatingOverride', 'ageRatingOverrideV2', 'koreaAgeRatingOverride', 'developerAgeRatingInfoUrl'):
            continue
        if key in ('alcoholTobaccoOrDrugUseOrReferences', 'contests', 'gamblingSimulated', 'horrorOrFearThemes', 'matureOrSuggestiveThemes',
                   'medicalOrTreatmentInformation', 'profanityOrCrudeHumor', 'sexualContentGraphicAndNudity', 'sexualContentOrNudity',
                   'violenceCartoonOrFantasy', 'violenceRealistic', 'violenceRealisticProlongedGraphicOrSadistic', 'gunsOrOtherWeapons'):
            none[key] = 'NONE'
        elif key in ('gambling', 'unrestrictedWebAccess', 'lootBox', 'seventeenPlus', 'healthOrWellnessTopics', 'messagingAndChat', 'parentalControls', 'ageAssurance'):
            none[key] = False
        elif key == 'advertising':
            none[key] = False                                          # 7/12: niente pubblicità (video premio di AdMob tolti)
        elif key in ('socialMedia', 'socialMediaAgeRestricted', 'datingAndRelationships', 'sharedLocation'):
            none[key] = False
        elif key in S.get('age', {}):
            none[key] = S['age'][key]
    if 'userGeneratedContent' in a['attributes'] and 'userGeneratedContent' not in none:
        print('  età: manca la scelta su userGeneratedContent (nomi e foto dei giocatori in classifica): la decide l\'utente'); return
    call('PATCH', f'/v1/ageRatingDeclarations/{a["id"]}', {'data': {'type': 'ageRatingDeclarations', 'id': a['id'], 'attributes': none}})
    print('  età: impostate', len(none), 'risposte')
step('età', age)

# ---------- versione: copyright, testi, schermate ----------
vers = call('GET', f'/v1/apps/{app_id}/appStoreVersions?filter[platform]=IOS&limit=20')['data']
ver = next((v for v in vers if editable(v)), None)
if not ver:
    sys.exit('Nessuna versione iOS modificabile: ' + ', '.join(f"{v['attributes']['versionString']} {v['attributes'].get('appStoreState')}" for v in vers))
print('Versione', ver['attributes']['versionString'], ver['attributes'].get('appStoreState'))
step('copyright', lambda: call('PATCH', f'/v1/appStoreVersions/{ver["id"]}', {'data': {'type': 'appStoreVersions', 'id': ver['id'], 'attributes': {'copyright': S['copyright']}}}))
vl = {l['attributes']['locale']: l for l in call('GET', f'/v1/appStoreVersions/{ver["id"]}/appStoreVersionLocalizations')['data']}
print('lingue (versione):', ', '.join(vl))


def upload_set(loc_id, kind, lang):
    sets = {s['attributes']['screenshotDisplayType']: s for s in call('GET', f'/v1/appStoreVersionLocalizations/{loc_id}/appScreenshotSets')['data']}
    st = sets.get(SETS[kind])
    if not st:
        st = call('POST', '/v1/appScreenshotSets', {'data': {'type': 'appScreenshotSets', 'attributes': {'screenshotDisplayType': SETS[kind]},
            'relationships': {'appStoreVersionLocalization': {'data': {'type': 'appStoreVersionLocalizations', 'id': loc_id}}}}})['data']
    files = [os.path.join(HERE, 'asc', 'scheda', f'{kind}_{lang}_{k}.jpg') for k in range(1, 11)]
    files = [f for f in files if os.path.exists(f)]
    olds = all_pages(f'/v1/appScreenshotSets/{st["id"]}/appScreenshots')
    if [o['attributes'].get('sourceFileChecksum') for o in olds] == [hashlib.md5(open(f, 'rb').read()).hexdigest() for f in files]:
        print(f'  schermate {kind} {lang}: già uguali'); return
    for old in olds:
        call('DELETE', f'/v1/appScreenshots/{old["id"]}')
    n = 0
    for k in range(1, 11):
        f = os.path.join(HERE, 'asc', 'scheda', f'{kind}_{lang}_{k}.jpg')
        if not os.path.exists(f):
            break
        data = open(f, 'rb').read()
        res = call('POST', '/v1/appScreenshots', {'data': {'type': 'appScreenshots', 'attributes': {'fileName': os.path.basename(f), 'fileSize': len(data)},
            'relationships': {'appScreenshotSet': {'data': {'type': 'appScreenshotSets', 'id': st['id']}}}}})['data']
        for op in res['attributes']['uploadOperations']:
            r = requests.request(op['method'], op['url'], data=data[op['offset']:op['offset'] + op['length']],
                                 headers={h['name']: h['value'] for h in op.get('requestHeaders', [])})
            if r.status_code >= 300:
                raise RuntimeError(f'caricamento {os.path.basename(f)} → {r.status_code}')
        call('PATCH', f'/v1/appScreenshots/{res["id"]}', {'data': {'type': 'appScreenshots', 'id': res['id'],
            'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(data).hexdigest()}}})
        n += 1
    print(f'  schermate {kind} {lang}: {n}')


first = ver['attributes']['versionString'] in ('1.0', '1.0.0')
for k, loc, shots in LOC:
    t = S[k]
    attrs = {'description': t['description'], 'keywords': t['keywords'], 'promotionalText': t['promo'], 'supportUrl': S['support_url']}
    if not first and t.get('whats_new'):
        attrs['whatsNew'] = t['whats_new']                             # «Novità» obbligatorie dagli aggiornamenti in poi
    try:
        if loc in vl:
            call('PATCH', f'/v1/appStoreVersionLocalizations/{vl[loc]["id"]}', {'data': {'type': 'appStoreVersionLocalizations', 'id': vl[loc]['id'], 'attributes': attrs}})
            lid = vl[loc]['id']
        else:
            lid = call('POST', '/v1/appStoreVersionLocalizations', {'data': {'type': 'appStoreVersionLocalizations', 'attributes': dict(attrs, locale=loc),
                'relationships': {'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': ver['id']}}}}})['data']['id']
        print('  testi', loc, 'ok')
        for kind in SETS:
            step(f'schermate {kind} {loc}', lambda: upload_set(lid, kind, shots))
    except RuntimeError as e:
        bad += 1
        print('  ERRORE testi', loc, '→', e)

print('fatto' if not bad else f'{bad} errori')
sys.exit(1 if bad else 0)
