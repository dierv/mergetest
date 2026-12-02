#!/usr/bin/env python3
"""Un'icona sola dell'interfaccia da un disegno dell'utente con lo sfondo trasparente: solo ritagliata e misurata, mai ritoccata.
Ritaglio stretto sul disegno (alfa > 40), poi al centro di un quadrato 256×256 con 6 punti di margine sul lato più lungo
(come art/ui/compostiera.webp, fatta così il 29/11).

Uso, dalla cartella del repo:  python3 v2/tools/icona.py v2/art/mondo1/griglie/cestino.png v2/art/ui/cestino.webp
"""
import sys
import numpy as np
from PIL import Image

S, M = 256, 6


def main(src, dst):
    im = Image.open(src).convert('RGBA'); a = np.asarray(im)[..., 3] > 40
    ys, xs = np.nonzero(a); p = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    k = (S - 2 * M) / max(p.size); size = (round(p.width * k), round(p.height * k))
    p = p.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')              # ricampionato con l'alfa premoltiplicata: niente aloni
    can = Image.new('RGBA', (S, S), (0, 0, 0, 0)); can.paste(p, ((S - size[0]) // 2, (S - size[1]) // 2))
    can.save(dst, 'WEBP', quality=90, method=6); print(dst, size)


if __name__ == '__main__':
    main(*sys.argv[1:3])
