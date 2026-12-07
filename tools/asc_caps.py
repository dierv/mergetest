"""Capacità dell'identificativo com.diervsoft.mergeheim su developer.apple.com (6/12/2026): accende «Accedi con Apple»
e (7/12) «Notifiche push» (per le notifiche degli amici: tools/push_amici.py).

Lo usa il workflow .github/workflows/asc.yml insieme a asc_iap.py. Se la capacità c'è già, non tocca nulla.
Uso: ASC_KEY_FILE=… ASC_KEY_ID=… ASC_ISSUER_ID=… python3 tools/asc_caps.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asc_iap import call, BUNDLE

ids = [b for b in call('GET', f'/v1/bundleIds?filter[identifier]={BUNDLE}&limit=200')['data'] if b['attributes']['identifier'] == BUNDLE]
if not ids:
    sys.exit(f'Identificativo {BUNDLE} non trovato')
bid = ids[0]['id']
have = {c['attributes']['capabilityType'] for c in call('GET', f'/v1/bundleIds/{bid}/bundleIdCapabilities')['data']}
print('Capacità attuali:', ', '.join(sorted(have)) or 'nessuna')
if 'APPLE_ID_AUTH' in have:
    print('Accedi con Apple: già attivo')
else:
    call('POST', '/v1/bundleIdCapabilities', {'data': {
        'type': 'bundleIdCapabilities',
        'attributes': {'capabilityType': 'APPLE_ID_AUTH', 'settings': [{'key': 'APPLE_ID_AUTH_APP_CONSENT', 'options': [{'key': 'PRIMARY_APP_CONSENT'}]}]},
        'relationships': {'bundleId': {'data': {'type': 'bundleIds', 'id': bid}}}}})
    print('Accedi con Apple: attivato')
if 'PUSH_NOTIFICATIONS' in have:
    print('Notifiche push: già attive')
else:
    call('POST', '/v1/bundleIdCapabilities', {'data': {
        'type': 'bundleIdCapabilities', 'attributes': {'capabilityType': 'PUSH_NOTIFICATIONS'},
        'relationships': {'bundleId': {'data': {'type': 'bundleIds', 'id': bid}}}}})
    print('Notifiche push: attivate')
