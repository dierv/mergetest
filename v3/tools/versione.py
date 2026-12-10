"""Mette l'ora (UTC) come versione della prova V3: nei ?v= di logica.js, livelli.js, serra.js, mondo.js, puzzle.js, minigioco.js, musica.js, lingua.js e lingua_en.js e nella scritta in fondo alla pagina dei livelli.
Così il telefono non mescola file vecchi e nuovi (le pagine di GitHub restano in cache fino a 10 minuti).
Uso: python3 v3/tools/versione.py"""
import datetime, os, re
f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index.html')
v = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M')
s = open(f, encoding='utf-8').read()
s = re.sub(r'(logica|livelli|serra|mondo|minigioco|puzzle|musica|lingua|lingua_en|suoni|prova_regole|prova_v3|prova_v4|prova_v5|prova)\.js\?v=[\d-]+', lambda m: f'{m.group(1)}.js?v={v}', s)
s = re.sub(r"(\.js\?v=)\d{8}-\d{4}", lambda m: m.group(1) + v, s)   # 10/12: anche lingua_xx.js (caricatore delle lingue)
s = re.sub(r'versione \d{8}-\d{4}', 'versione ' + v, s)
open(f, 'w', encoding='utf-8').write(s)
print('versione', v)
