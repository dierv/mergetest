# Immagine in evidenza di Google Play (1024×500), dal modello evidenza.html (lo stesso del 6/12). Esce in /tmp/scheda/out/play_feature_<lingua>.png
import os
from playwright.sync_api import sync_playwright
HT = 'file://' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'evidenza.html')
os.makedirs('/tmp/scheda/out', exist_ok=True)
from urllib.parse import quote
N = ' '
LINE = {'it': 'Unisci, vinci, completa i puzzle!', 'en': 'Merge, win, complete the puzzles!', 'de': 'Verbinden, gewinnen, puzzeln!', 'fr': f'Fusionne, gagne et complète les puzzles{N}!', 'es': '¡Fusiona, gana y completa puzles!',
        'pt': 'Junte, vença e complete quebra-cabeças!', 'ja': '合体して、勝って、<br>パズルを完成！'}
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={'width': 1024, 'height': 500})
    for l, t in LINE.items():
        pg.goto(f'{HT}?l={l}#' + quote(t)); pg.wait_for_timeout(600)
        pg.screenshot(path=f'/tmp/scheda/out/play_feature_{l}.png')
        print(l, pg.evaluate("document.getElementById('s').getBoundingClientRect().height"))
    br.close()
