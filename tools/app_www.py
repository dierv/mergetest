"""Prepara la cartella dell'app (app/www) per Capacitor: il gioco della cartella v3 e i disegni e suoni della v2 che usa.
Stessa struttura del sito (www/v3, www/v2/art/...), così i percorsi ../v2/ funzionano uguali; www/index.html porta a v3/.
Non copia prove, strumenti e originali dei disegni (cartelle griglie).
Uso, dalla cartella del repo:  python3 tools/app_www.py"""
import os, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'app', 'www')
SKIP = shutil.ignore_patterns('test', 'tools', 'griglie', '*.py', '.DS_Store')
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, 'v2', 'art'))
shutil.copytree(os.path.join(ROOT, 'v3'), os.path.join(OUT, 'v3'), ignore=SKIP)
for d in ('mondo1', 'ui'):
    shutil.copytree(os.path.join(ROOT, 'v2', 'art', d), os.path.join(OUT, 'v2', 'art', d), ignore=SKIP)
shutil.copy(os.path.join(ROOT, 'v2', 'suoni.js'), os.path.join(OUT, 'v2', 'suoni.js'))
for f in ('manifest.webmanifest', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png'):
    shutil.copy(os.path.join(ROOT, f), os.path.join(OUT, f))
# 7/12: notifiche push su Android solo se l'app ha google-services.json (senza, il plugin farebbe chiudere l'app): la pagina lo sa da window.__FCM
if os.path.exists(os.path.join(ROOT, 'android', 'app', 'google-services.json')):
    pg = os.path.join(OUT, 'v3', 'index.html')
    with open(pg, encoding='utf-8') as fh: txt = fh.read()
    assert '<head>' in txt
    with open(pg, 'w', encoding='utf-8') as fh: fh.write(txt.replace('<head>', '<head><script>window.__FCM = 1</script>', 1))
    print('notifiche push Android: sì (google-services.json)')
with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as fh:
    fh.write('<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
             '<body style="margin:0;background:#4f6ef0"><script>location.replace("v3/index.html")</script>\n')
tot = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(OUT) for f in fs)
print('app/www pronta:', round(tot / 1e6, 1), 'MB')
