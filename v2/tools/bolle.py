#!/usr/bin/env python3
"""Bolle del tabellone del Borgo (mondo 2), disegni dell'utente con ChatGPT (1/12): solo ritagliati e misurati, mai ritoccati.

L'ostacolo del Borgo è fatto di soli disegni interi (prima era una trama ritagliata casella per casella e restavano "mezze bolle"):
  griglie/bolle_mucchi.png  (4×2)  → bolle/mucchio1–8.webp   un mucchio di bolle per casella fitta
  griglie/bolle_grandi.png  (4×2)  → bolle/bolla1–4.webp     riga sopra: la bolla grande trasparente della casella rada
                                    → bolle/scoppio1–4.webp   riga sotto: la stessa bolla che scoppia
  griglie/gocce.png         (4×3)  → bolle/goccia1–12.webp   le gocce che volano (nel gioco si usano la 1 e la 8)

Tutti 256×256 con la trasparenza originale. Dentro ogni gruppo la scala è la stessa:
- mucchi: centrati sul loro riquadro, in un quadrato grande come il mucchio più grande;
- bolle grandi: centrate sul CENTRO DEL CERCHIO (non del riquadro: le bolline sul bordo lo sposterebbero), in un quadrato che contiene
  anche la bollina che sporge di più; così nel gioco il quadrato è la casella e il cerchio sta al centro, largo il 90%;
- scoppi: centrati sul loro riquadro, nello stesso quadrato delle bolle grandi (stessa scala).

Uso, dalla cartella del repo:  /home/claude/bvenv/bin/python v2/tools/bolle.py
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, '..', 'art', 'mondo2', 'griglie'); OUT = os.path.join(HERE, '..', 'art', 'mondo2', 'bolle')
S = 256


def celle(nome, cols, rows):
    im = Image.open(os.path.join(G, nome)).convert('RGBA'); W, H = im.size
    return [im.crop((round(c * W / cols), round(r * H / rows), round((c + 1) * W / cols), round((r + 1) * H / rows))) for r in range(rows) for c in range(cols)]


def riquadro(cell, soglia=40):
    ys, xs = np.nonzero(np.asarray(cell)[..., 3] > soglia)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def quadrato(cell, cx, cy, lato):
    """Il pezzo della cella dentro il quadrato di lato `lato` centrato in (cx, cy), portato a S×S (ricampionato con l'alfa premoltiplicata)."""
    x0, y0 = int(round(cx - lato / 2)), int(round(cy - lato / 2))
    can = Image.new('RGBA', (lato, lato), (0, 0, 0, 0)); can.paste(cell, (-x0, -y0))
    return can.convert('RGBa').resize((S, S), Image.LANCZOS).convert('RGBA')


def salva(im, nome):
    im.save(os.path.join(OUT, nome), 'WEBP', quality=90, method=6)


def main():
    os.makedirs(OUT, exist_ok=True)
    # mucchi
    m = celle('bolle_mucchi.png', 4, 2); bb = [riquadro(c) for c in m]
    lato = max(max(b[2] - b[0], b[3] - b[1]) for b in bb) + 4
    for k, (c, b) in enumerate(zip(m, bb)):
        salva(quadrato(c, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, lato), f'mucchio{k + 1}.webp')
    print(f'mucchi: lato {lato} px; il mucchio occupa', [f'{(b[2] - b[0]) / lato:.2f}×{(b[3] - b[1]) / lato:.2f}' for b in bb])
    # bolle grandi e scoppi
    g = celle('bolle_grandi.png', 4, 2); centri = []; fuori = []
    for c in g[:4]:
        a = np.asarray(c)[..., 3]; pieno = a > 120
        buco = nd.binary_fill_holes(pieno) & ~pieno; lab, n = nd.label(buco); sz = nd.sum(buco, lab, range(1, n + 1)); j = int(np.argmax(sz)) + 1
        cy, cx = nd.center_of_mass(lab == j); b = riquadro(c)
        centri.append((cx, cy)); fuori.append(max(cx - b[0], b[2] - cx, cy - b[1], b[3] - cy))
    lato = int(np.ceil(max(fuori))) * 2 + 2
    for k, (c, (cx, cy)) in enumerate(zip(g[:4], centri)):
        salva(quadrato(c, cx, cy, lato), f'bolla{k + 1}.webp')
    for k, c in enumerate(g[4:]):
        b = riquadro(c); assert max(b[2] - b[0], b[3] - b[1]) <= lato
        salva(quadrato(c, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, lato), f'scoppio{k + 1}.webp')
    cerchio = []
    for c, (cx, cy) in zip(g[:4], centri):                       # diametro esterno del cerchio: a sinistra e a destra, in alto e in basso
        a = np.asarray(c)[..., 3] > 40; riga = np.nonzero(a[int(cy)])[0]; col = np.nonzero(a[:, int(cx)])[0]
        cerchio.append(min(2 * (cx - riga.min()), 2 * (riga.max() - cx), 2 * (cy - col.min()), 2 * (col.max() - cy)))
    print(f'bolle grandi: lato {lato} px; il cerchio è largo', [f'{d / lato:.3f}' for d in cerchio], 'del quadrato')
    # gocce (come il 30/11: ritaglio stretto con 10 px di margine, al centro di un quadrato, 160×160)
    for k, c in enumerate(celle('gocce.png', 4, 3)):
        b = riquadro(c); p = c.crop((max(0, b[0] - 10), max(0, b[1] - 10), b[2] + 10, b[3] + 10)); n = max(p.size)
        can = Image.new('RGBA', (n, n), (0, 0, 0, 0)); can.paste(p, ((n - p.width) // 2, (n - p.height) // 2))
        can.resize((160, 160), Image.LANCZOS).save(os.path.join(OUT, f'goccia{k + 1}.webp'), 'WEBP', quality=88, method=6)
    print('fatto:', len(os.listdir(OUT)), 'file in', os.path.normpath(OUT))


if __name__ == '__main__':
    main()
