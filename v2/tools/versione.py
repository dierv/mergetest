"""Mette la versione (aaaammgg-hhmm, ora UTC) nelle pagine della v2: meta app-version e ?v= degli script.
Uso: python3 v2/tools/versione.py   (dalla radice del repo, prima di pubblicare)"""
import re, time, pathlib
v = time.strftime('%Y%m%d-%H%M', time.gmtime())
for f in ['v2/index.html', 'v2/icone.html', 'v2/suoni.html']:
    p = pathlib.Path(f); s = p.read_text()
    s = re.sub(r'(<meta name="app-version" content=")[^"]*(")', rf'\g<1>{v}\2', s)
    s = re.sub(r'(mondo\d\.js\?v=)[^"]*(")', rf'\g<1>{v}\2', s)
    s = re.sub(r'(suoni\.js\?v=)[^"]*(")', rf'\g<1>{v}\2', s)
    p.write_text(s)
print(v)
