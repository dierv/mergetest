"""Stelladrop: stato della versione per l'App Store e invio alla revisione di Apple (10/12/2026).

Lo usa .github/workflows/asc_review.yml (git push -f origin HEAD:asc-review). Legge tools/asc/review.json:
  {"mode": "status"}                       solo guardare (non cambia niente)
  {"mode": "submit", "build": "30"}        collega la build alla versione, manda gli acquisti in-app e invia alla revisione
  {"mode": "prepare", "build": "33"}       (11/12) collega la build, mette le Note per la revisione (tools/asc/note_revisione.txt)
                                           e «contenuti degli utenti» = sì nella classificazione per età; non invia niente
Il repository è pubblico: nei log solo stati e sì/no, mai dati personali (telefono, email) né chiavi.
Uso: ASC_KEY_FILE=… ASC_KEY_ID=… ASC_ISSUER_ID=… python3 tools/asc_review.py
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asc_iap import call, all_pages, BUNDLE, HERE

CFG = json.load(open(os.path.join(HERE, 'asc', 'review.json')))
MODE = CFG.get('mode', 'status')
EDIT = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED', 'INVALID_BINARY'}
print('Modo:', MODE)

app = call('GET', f'/v1/apps?filter[bundleId]={BUNDLE}')['data'][0]
app_id = app['id']
print('App', app['attributes']['name'], app_id)


def yn(v):
    return 'sì' if v else 'NO'


# ---------- versioni ----------
vers = call('GET', f'/v1/apps/{app_id}/appStoreVersions?filter[platform]=IOS&limit=10')['data']
for v in vers:
    a = v['attributes']
    print('versione', a['versionString'], a.get('appStoreState') or a.get('appVersionState'), 'rilascio:', a.get('releaseType'))
ver = next((v for v in vers if (v['attributes'].get('appStoreState') or '') in EDIT), None)
if not ver:
    print('Nessuna versione da preparare (stati:', [v['attributes'].get('appStoreState') for v in vers], ')')
    sys.exit(0 if MODE == 'status' else 1)
vid = ver['id']
print('Versione da inviare:', ver['attributes']['versionString'], vid)

b = call('GET', f'/v1/appStoreVersions/{vid}/build').get('data')
print('build collegata:', b['attributes']['version'] if b else 'nessuna')

# ---------- dati per la revisione (contatto) ----------
rd = call('GET', f'/v1/appStoreVersions/{vid}/appStoreReviewDetail').get('data')
if rd:
    a = rd['attributes']
    print('contatto revisione: nome', yn(a.get('contactFirstName')), '· cognome', yn(a.get('contactLastName')), '· telefono', yn(a.get('contactPhone')),
          '· email', yn(a.get('contactEmail')), '· account demo richiesto', a.get('demoAccountRequired'), '· note', len(a.get('notes') or ''), 'caratteri')
else:
    print('contatto revisione: NON compilato')

# ---------- testi e schermate della versione ----------
for loc in call('GET', f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations')['data']:
    a = loc['attributes']
    sets = call('GET', f'/v1/appStoreVersionLocalizations/{loc["id"]}/appScreenshotSets')['data']
    shots = {s['attributes']['screenshotDisplayType']: len(call('GET', f'/v1/appScreenshotSets/{s["id"]}/appScreenshots')['data']) for s in sets}
    print('lingua', a['locale'], '· descrizione', yn(a.get('description')), '· parole chiave', yn(a.get('keywords')), '· supporto', yn(a.get('supportUrl')), '· schermate', shots)

# ---------- informazioni dell'app ----------
for inf in call('GET', f'/v1/apps/{app_id}/appInfos')['data']:
    st = inf['attributes'].get('appStoreState') or inf['attributes'].get('state')
    locs = call('GET', f'/v1/appInfos/{inf["id"]}/appInfoLocalizations')['data']
    print('info', st, '· privacy URL', {l['attributes']['locale']: yn(l['attributes'].get('privacyPolicyUrl')) for l in locs},
          '· età', (inf['attributes'].get('appStoreAgeRating') or '?'))

# ---------- build ----------
builds = call('GET', f'/v1/builds?filter[app]={app_id}&sort=-uploadedDate&limit=5')['data']
for x in builds:
    a = x['attributes']
    print('build', a['version'], a.get('processingState'), '· cifratura', a.get('usesNonExemptEncryption'), '· scaduta', a.get('expired'), '·', a.get('uploadedDate', '')[:16])

# ---------- acquisti in-app ----------
iaps = all_pages(f'/v1/apps/{app_id}/inAppPurchasesV2?limit=50')
cnt = {}
for x in iaps:
    cnt[x['attributes'].get('state')] = cnt.get(x['attributes'].get('state'), 0) + 1
print('acquisti in-app:', len(iaps), cnt)

# ---------- invii già fatti ----------
for r in call('GET', f'/v1/reviewSubmissions?filter[app]={app_id}&limit=10').get('data', []):
    print('invio', r['id'], r['attributes'].get('state'), r['attributes'].get('submittedDate'))

if MODE == 'prepare':
    # 11/12: dopo il video dell'utente (risposta ad Apple, 2.1 Information Needed). L'invio lo fa l'utente dal sito, insieme alla risposta col video.
    want = str(CFG['build'])
    bl = call('GET', f'/v1/builds?filter[app]={app_id}&filter[version]={want}')['data']
    if not bl or bl[0]['attributes'].get('processingState') != 'VALID':
        sys.exit(f'build {want} non pronta')
    call('PATCH', f'/v1/appStoreVersions/{vid}/relationships/build', {'data': {'type': 'builds', 'id': bl[0]['id']}})
    b = call('GET', f'/v1/appStoreVersions/{vid}/build').get('data')
    print('build collegata ora:', b['attributes']['version'] if b else 'nessuna')
    note = open(os.path.join(HERE, 'asc', 'note_revisione.txt'), encoding='utf-8').read().strip()
    if len(note) > 4000:
        sys.exit(f'note troppo lunghe: {len(note)} caratteri')
    if not rd:
        sys.exit('dati per la revisione mancanti')
    call('PATCH', f'/v1/appStoreReviewDetails/{rd["id"]}', {'data': {'type': 'appStoreReviewDetails', 'id': rd['id'], 'attributes': {'notes': note}}})
    a = call('GET', f'/v1/appStoreVersions/{vid}/appStoreReviewDetail')['data']['attributes']
    print('note per la revisione ora:', len(a.get('notes') or ''), 'caratteri (uguali al file:', (a.get('notes') or '').strip() == note, ')')
    for inf in call('GET', f'/v1/apps/{app_id}/appInfos')['data']:
        st = inf['attributes'].get('appStoreState') or inf['attributes'].get('state')
        if st not in EDIT and st not in ('PREPARE_FOR_SUBMISSION', 'DEVELOPER_ACTION_NEEDED'):
            continue
        ar = call('GET', f'/v1/appInfos/{inf["id"]}/ageRatingDeclaration')['data']
        before = ar['attributes'].get('userGeneratedContent')
        if before is not True:
            call('PATCH', f'/v1/ageRatingDeclarations/{ar["id"]}', {'data': {'type': 'ageRatingDeclarations', 'id': ar['id'], 'attributes': {'userGeneratedContent': True}}})
        after = call('GET', f'/v1/appInfos/{inf["id"]}/ageRatingDeclaration')['data']['attributes'].get('userGeneratedContent')
        again = call('GET', f'/v1/appInfos/{inf["id"]}')['data']['attributes']
        print('età: contenuti degli utenti', before, '→', after, '· classificazione', again.get('appStoreAgeRating'))
    sys.exit(0)
if MODE != 'submit':
    sys.exit(0)

# ======================= invio =======================
want = str(CFG['build'])
for k in range(40):                                                   # la build appena caricata deve finire l'elaborazione (fino a 20 minuti)
    bl = call('GET', f'/v1/builds?filter[app]={app_id}&filter[version]={want}')['data']
    st = bl[0]['attributes'].get('processingState') if bl else 'non ancora arrivata'
    print('build', want, st)
    if bl and st == 'VALID':
        break
    if bl and st in ('FAILED', 'INVALID'):
        sys.exit('build non valida')
    time.sleep(30)
else:
    sys.exit('build non pronta')
bid = bl[0]['id']
call('PATCH', f'/v1/appStoreVersions/{vid}/relationships/build', {'data': {'type': 'builds', 'id': bid}})
print('build', want, 'collegata alla versione')

bad = 0
for x in iaps:                                                        # i primi acquisti in-app vanno in revisione con la versione
    if x['attributes'].get('state') != 'READY_TO_SUBMIT':
        continue
    try:
        call('POST', '/v1/inAppPurchaseSubmissions', {'data': {'type': 'inAppPurchaseSubmissions',
             'relationships': {'inAppPurchaseV2': {'data': {'type': 'inAppPurchases', 'id': x['id']}}}}})
        print('  acquisto in revisione:', x['attributes'].get('productId'))
    except RuntimeError as e:
        bad += 1
        print('  ERRORE acquisto', x['attributes'].get('productId'), '→', e)
if bad:
    sys.exit(f'{bad} acquisti non inviati: la versione non parte')

subs = [r for r in call('GET', f'/v1/reviewSubmissions?filter[app]={app_id}&filter[state]=READY_FOR_REVIEW').get('data', [])]
sub = subs[0] if subs else call('POST', '/v1/reviewSubmissions', {'data': {'type': 'reviewSubmissions', 'attributes': {'platform': 'IOS'},
                                'relationships': {'app': {'data': {'type': 'apps', 'id': app_id}}}}})['data']
try:
    call('POST', '/v1/reviewSubmissionItems', {'data': {'type': 'reviewSubmissionItems', 'relationships': {
        'reviewSubmission': {'data': {'type': 'reviewSubmissions', 'id': sub['id']}},
        'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': vid}}}}})
except RuntimeError as e:
    print('  versione già nell\'invio o errore →', e)
r = call('PATCH', f'/v1/reviewSubmissions/{sub["id"]}', {'data': {'type': 'reviewSubmissions', 'id': sub['id'], 'attributes': {'submitted': True}}})
print('INVIATA ALLA REVISIONE:', r['data']['attributes'].get('state'))
