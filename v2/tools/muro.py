#!/usr/bin/env python3
"""Muro del tabellone del Villaggio (mondo 3), disegni dell'utente con ChatGPT (2/12): solo ritagliati e misurati, mai ritoccati.

  griglie/muro_fitto.png   (1024×1024)  → muro/fitto.webp        la trama del muro intero (4 mattoni × 8 file)
  griglie/muro_rado.png    (4×2)        → muro/crepa1–8.webp     la casella del muro crepato: resti di muro negli angoli, centro libero
  griglie/pezzi_rotti.png  (4×3)        → muro/pezzo1–12.webp    i pezzi che volano quando il muro si rompe (cocci e polvere)
  griglie/bordo_muro.png   (4×2)        → non usato: i suoi mattoni sono grandi la metà di quelli del muro (vedi art/mondo3.js)
  griglie/sfondo_gioco.png (1024×1536)  → sfondo_gioco.webp      lo sfondo della schermata di gioco

- crepe: nel foglio ogni casella è un quadrato di ~360 px con i resti appoggiati ai suoi lati. Il quadrato di ogni casella si misura
  dalle colonne e dalle righe (dove comincia e finisce il disegno), si ritaglia e si porta a 256×256: così i lati dritti dei resti
  toccano il bordo della casella (fra larghezza e altezza dei riquadri c'è al massimo il 2% di differenza);
- pezzi: ritaglio stretto con 10 px di margine, al centro di un quadrato, 160×160 (come le foglie e le gocce);

Uso, dalla cartella del repo:  python3 v2/tools/muro.py
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
A3 = os.path.join(HERE, '..', 'art', 'mondo3'); G = os.path.join(A3, 'griglie'); OUT = os.path.join(A3, 'muro')


def foglio(nome):
    return Image.open(os.path.join(G, nome)).convert('RGBA')


def riquadri(im, cols, rows, soglia=40):
    """riquadro del disegno (alfa > soglia) dentro ogni cella della griglia, in coordinate del foglio: [riga][colonna] = (x0, y0, x1, y1)"""
    a = np.asarray(im)[..., 3] > soglia; H, W = a.shape; out = []
    for r in range(rows):
        riga = []
        for c in range(cols):
            x0, x1, y0, y1 = round(c * W / cols), round((c + 1) * W / cols), round(r * H / rows), round((r + 1) * H / rows)
            ys, xs = np.nonzero(a[y0:y1, x0:x1]); riga.append((x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1))
        out.append(riga)
    return out


def scala(im, size):
    return im.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')        # ricampionato con l'alfa premoltiplicata: niente aloni


def main():
    os.makedirs(OUT, exist_ok=True)
    Image.open(os.path.join(G, 'muro_fitto.png')).convert('RGB').save(os.path.join(OUT, 'fitto.webp'), quality=90, method=6)
    # dove cade la malta nella trama (in unità: 200 = tutto il disegno = 2 caselle): serve a slabOff in art/mondo3.js
    f = np.asarray(Image.open(os.path.join(G, 'muro_fitto.png')).convert('RGB')).astype(float)[..., 2] > 150; W = f.shape[1]
    def centri(v):
        on = v > .6; out = []; s0 = None
        for i, o in enumerate(list(on) + [False]):
            if o and s0 is None: s0 = i
            if not o and s0 is not None: out.append((s0 + i) / 2 * 200 / W); s0 = None
        return out[1:-1]                                              # senza le due mezze fasce ai bordi del disegno
    cx, cy = centri(f.mean(axis=0)), centri(f.mean(axis=1))
    print('malta: colonne a', [round(c, 2) for c in cx], '→ in media', round(float(np.mean([c - 50 * (k + 1) for k, c in enumerate(cx)])), 2), 'oltre i multipli di 50')
    print('malta: righe a', [round(c, 2) for c in cy], '→ in media', round(float(np.mean([c - 25 * (k + 1) for k, c in enumerate(cy)])), 2), 'oltre i multipli di 25')
    # crepe: il quadrato della casella = da dove comincia a dove finisce il disegno nella sua colonna e nella sua riga
    im = foglio('muro_rado.png'); B = riquadri(im, 4, 2); lati = []
    for r in range(2):
        for c in range(4):
            x0, x1 = min(B[q][c][0] for q in range(2)), max(B[q][c][2] for q in range(2))
            y0, y1 = min(B[r][q][1] for q in range(4)), max(B[r][q][3] for q in range(4))
            lati.append((x1 - x0, y1 - y0))
            scala(im.crop((x0, y0, x1, y1)), (256, 256)).save(os.path.join(OUT, f'crepa{r * 4 + c + 1}.webp'), quality=90, method=6)
    print('crepe: quadrati delle caselle', lati)
    # pezzi
    im = foglio('pezzi_rotti.png'); B = riquadri(im, 4, 3)
    for r in range(3):
        for c in range(4):
            b = B[r][c]; p = im.crop((max(0, b[0] - 10), max(0, b[1] - 10), b[2] + 10, b[3] + 10)); n = max(p.size)
            can = Image.new('RGBA', (n, n), (0, 0, 0, 0)); can.paste(p, ((n - p.width) // 2, (n - p.height) // 2))
            scala(can, (160, 160)).save(os.path.join(OUT, f'pezzo{r * 4 + c + 1}.webp'), quality=88, method=6)
    Image.open(os.path.join(G, 'sfondo_gioco.png')).convert('RGB').save(os.path.join(A3, 'sfondo_gioco.webp'), quality=86)
    print('fatto:', len(os.listdir(OUT)), 'file in', os.path.normpath(OUT))


if __name__ == '__main__':
    main()
