#!/usr/bin/env python3
"""Reti del tabellone del Porto di legno (mondo 4), disegni dell'utente con ChatGPT (3/12): solo ritagliati e misurati, mai ritoccati.

Come le bolle del Borgo (tools/bolle.py), solo disegni interi, mai ritagliati casella per casella:
  griglie/reti_mucchi.png   (4×2)  → reti/mucchio1–8.webp   un mucchio di rete aggrovigliata per casella fitta (sotto non si vede)
  griglie/reti_leggere.png  (4×2)  → reti/rete1–4.webp      riga sopra: la rete leggera della casella rada (fra le maglie si vede il pezzo)
                                    → reti/strappo1–4.webp   riga sotto: la stessa rete che si strappa (centro vuoto)
  griglie/reti_pezzi.png    (4×3)  → reti/pezzo1–12.webp    i pezzi che volano: 1–6 corde, 7–8 nodi, 9–10 galleggianti, 11 sughero, 12 fili

Mucchi, reti e strappi 256×256 con la trasparenza originale (i puntini quasi trasparenti dello sfondo, alfa < 12, tolti). Dentro ogni
gruppo la scala è la stessa:
- mucchi: centrati sul loro riquadro, in un quadrato grande come il mucchio più grande;
- reti e strappi: centrati sul corpo della rete (la corda blu-verde, non il galleggiante che sporge in un angolo), in un quadrato che
  contiene anche il galleggiante; ogni strappo nello stesso quadrato della sua rete, così nel gioco si sostituiscono senza spostarsi.
Uso, dalla cartella del repo:  python3 v2/tools/reti.py
"""
import os
import numpy as np
from PIL import Image
from skimage.color import rgb2hsv

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, '..', 'art', 'mondo4', 'griglie'); OUT = os.path.join(HERE, '..', 'art', 'mondo4', 'reti')
S = 256


def celle(nome, cols, rows):
    im = Image.open(os.path.join(G, nome)).convert('RGBA'); A = np.asarray(im).copy(); A[A[..., 3] < 12] = 0; im = Image.fromarray(A); W, H = im.size
    return [im.crop((round(c * W / cols), round(r * H / rows), round((c + 1) * W / cols), round((r + 1) * H / rows))) for r in range(rows) for c in range(cols)]


def riquadro(m):
    ys, xs = np.nonzero(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def pieno(cell, soglia=40): return np.asarray(cell)[..., 3] > soglia


def corda(cell):                                                   # la corda blu-verde (non il galleggiante rosso e bianco)
    A = np.asarray(cell).astype(float) / 255; h = rgb2hsv(A[..., :3])
    return (A[..., 3] > .5) & (h[..., 0] * 360 > 150) & (h[..., 0] * 360 < 210) & (h[..., 1] > .3)


def quadrato(cell, cx, cy, lato, s=S):
    x0, y0 = int(round(cx - lato / 2)), int(round(cy - lato / 2))
    can = Image.new('RGBA', (lato, lato), (0, 0, 0, 0)); can.paste(cell, (-x0, -y0))
    return can.convert('RGBa').resize((s, s), Image.LANCZOS).convert('RGBA')


def salva(im, nome): im.save(os.path.join(OUT, nome), 'WEBP', quality=90, method=6)


def main():
    os.makedirs(OUT, exist_ok=True)
    m = celle('reti_mucchi.png', 4, 2); bb = [riquadro(pieno(c)) for c in m]
    lato = max(max(b[2] - b[0], b[3] - b[1]) for b in bb) + 4
    for k, (c, b) in enumerate(zip(m, bb)): salva(quadrato(c, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, lato), f'mucchio{k + 1}.webp')
    print(f'mucchi: lato {lato} px; il mucchio occupa', [f'{(b[2] - b[0]) / lato:.2f}×{(b[3] - b[1]) / lato:.2f}' for b in bb])
    g = celle('reti_leggere.png', 4, 2); centri, fuori = [], []
    for k in range(4):
        for c in (g[k], g[k + 4]):
            b = riquadro(corda(c)); bt = riquadro(pieno(c))
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; centri.append((cx, cy))
            fuori.append(max(cx - bt[0], bt[2] - cx, cy - bt[1], bt[3] - cy))
    lato = int(np.ceil(max(fuori))) * 2 + 4
    for k in range(4):
        for j, (c, nome) in enumerate(((g[k], 'rete'), (g[k + 4], 'strappo'))):
            cx, cy = centri[2 * k + j]; salva(quadrato(c, cx, cy, lato), f'{nome}{k + 1}.webp')
    corpo = [riquadro(corda(g[k])) for k in range(4)]
    print(f'reti: lato {lato} px; il corpo della rete è largo', [f'{(b[2] - b[0]) / lato:.2f}×{(b[3] - b[1]) / lato:.2f}' for b in corpo], 'del quadrato')
    for k, c in enumerate(celle('reti_pezzi.png', 4, 3)):
        b = riquadro(pieno(c)); p = c.crop((max(0, b[0] - 10), max(0, b[1] - 10), b[2] + 10, b[3] + 10)); n = max(p.size)
        can = Image.new('RGBA', (n, n), (0, 0, 0, 0)); can.paste(p, ((n - p.width) // 2, (n - p.height) // 2))
        can.resize((160, 160), Image.LANCZOS).save(os.path.join(OUT, f'pezzo{k + 1}.webp'), 'WEBP', quality=88, method=6)
    print('fatto:', len(os.listdir(OUT)), 'file in', os.path.normpath(OUT))


if __name__ == '__main__':
    main()
