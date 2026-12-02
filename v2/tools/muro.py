#!/usr/bin/env python3
"""Muro del tabellone del Villaggio (mondo 3), disegni dell'utente con ChatGPT: solo ritagliati e misurati, mai ritoccati.
Seconda versione (2/12 sera): la prima (mattoni rossi e arancioni lucidi, griglie/*_v1.png) non piaceva all'utente: "sono del colore
simile agli oggetti, inoltre non sembrano affatto mattoni, anche quando vengono rotti, si vede troppo «sotto»".

  griglie/muro_fitto.png     (1254×1254)  → muro/fitto.webp       la trama del muro intero: 8 file × 4 mattoni grigio-azzurri, file sfalsate
  griglie/muro_sfondato.png  (4×2)        → muro/crepa1–8.webp    la casella del muro crepato: un quadrato di muro con un buco al centro
  griglie/pezzi_rotti.png    (4×3)        → muro/pezzo1–12.webp   i pezzi che volano quando il muro si rompe: 10 cocci, polvere al n. 8 e 12
  griglie/sfondo_gioco.png   (1024×1536)  → sfondo_gioco.webp     lo sfondo della schermata di gioco
  griglie/bordo_muro.png                  → non usato (era della prima versione)

- trama: si toglie solo la prima riga di punti in alto (una riga scura sul bordo del disegno, che ripetendo la trama farebbe una
  righina nella malta); si stampa dove cade la malta, per slabOff in art/mondo3.js;
- caselle sfondate: ogni casella è il riquadro del suo quadrato (375 px), portato a 256×256. Nel foglio il buco non è trasparente ma
  bianco: si ritaglia tutto il bianco collegato al centro della casella; i punti del bordo, mescolati col bianco, diventano
  semitrasparenti e riprendono il colore del muro (niente alone chiaro). I sassolini chiari intorno al buco restano;
- pezzi: ritaglio stretto con 10 px di margine, al centro di un quadrato, 160×160 (come le foglie e le gocce).

Uso, dalla cartella del repo:  python3 v2/tools/muro.py
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as nd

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
            ys, xs = np.nonzero(a[y0:y1, x0:x1]); riga.append((int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max() + 1), int(y0 + ys.max() + 1)))
        out.append(riga)
    return out


def scala(im, size):
    return im.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')        # ricampionato con l'alfa premoltiplicata: niente aloni


def fasce(v, soglia):
    """centri dei tratti in cui v supera la soglia"""
    out = []; s0 = None
    for i, o in enumerate(list(v > soglia) + [False]):
        if o and s0 is None: s0 = i
        if not o and s0 is not None: out.append((s0 + i) / 2); s0 = None
    return out


def buca(cell):
    """il buco della casella sfondata: il bianco collegato al centro diventa trasparente, col bordo morbido"""
    a = np.asarray(cell).astype(float); h, w = a.shape[:2]; mn = a[..., :3].min(axis=2)
    lab, n = nd.label(mn > 232); j = lab[h // 2, w // 2]
    if not j: raise SystemExit('buco non trovato al centro della casella')
    buco = lab == j; bordo = nd.binary_dilation(buco, iterations=2) & ~buco
    k = np.clip((255 - mn) / 55.0, 0, 1)                           # quanto muro c'è nel punto: bianco pieno 0, da 200 in giù 1
    alfa = a[..., 3].copy(); alfa[buco] = 0
    kb = np.maximum(k[bordo], .05)
    for q in range(3): a[..., q][bordo] = np.clip((a[..., q][bordo] - (1 - kb) * 255) / kb, 0, 255)   # via il bianco mescolato nel colore
    alfa[bordo] = np.minimum(alfa[bordo], k[bordo] * 255)
    a[..., 3] = alfa
    ys, xs = np.nonzero(buco)
    return Image.fromarray(a.round().astype(np.uint8), 'RGBA'), (xs.max() + 1 - xs.min()) / w, (ys.max() + 1 - ys.min()) / h, buco.sum() / buco.size


def main():
    os.makedirs(OUT, exist_ok=True)
    # trama: via la prima riga di punti; dove cade la malta (in unità: 200 = tutto il disegno = 2 caselle)
    t = Image.open(os.path.join(G, 'muro_fitto.png')).convert('RGB'); t = t.crop((0, 1, t.width, t.height))
    t.save(os.path.join(OUT, 'fitto.webp'), quality=90, method=6)
    f = np.asarray(t).astype(float); H, W = f.shape[:2]
    malta = (f.min(axis=2) > 150) & (abs(f[..., 0] - f[..., 2]) < 14)                 # grigio chiaro neutro (i mattoni sono azzurri)
    cy = [c * 200 / H for c in fasce(malta.mean(axis=1), .5)]
    righe = [c for c in cy if 5 < c < 195]
    print(f'trama {W}×{H}; malta: righe a', [round(c, 2) for c in righe], '→ in media', round(float(np.mean([c - 25 * round(c / 25) for c in righe])), 2), 'oltre i multipli di 25')
    fila_a = malta[int(H * .02):int(H * .10)].mean(axis=0)                             # prima fila: i giunti dei mattoni interi
    cx = [c * 200 / W for c in fasce(fila_a, .5)]; col = [c for c in cx if 5 < c < 195]
    print('       giunti della prima fila a', [round(c, 2) for c in col], '→ in media', round(float(np.mean([c - 50 * round(c / 50) for c in col])), 2), 'oltre i multipli di 50')
    # caselle sfondate
    im = foglio('muro_sfondato.png'); B = riquadri(im, 4, 2); mis = []
    for r in range(2):
        for c in range(4):
            b = B[r][c]; cell, lw, lh, area = buca(im.crop(b)); mis.append(f'{b[2] - b[0]}×{b[3] - b[1]} buco {lw:.0%}×{lh:.0%}')
            scala(cell, (256, 256)).save(os.path.join(OUT, f'crepa{r * 4 + c + 1}.webp'), quality=90, method=6)
    print('caselle sfondate:', mis)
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
