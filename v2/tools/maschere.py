#!/usr/bin/env python3
"""Maschere dei compiti di una zona del giardino (29/11 sera).

Ogni compito scopre il "dopo" solo dove cambia il suo oggetto, intero: così il muretto rotto sparisce tutto
(mattoni a terra compresi) e compare tutto quello nuovo, senza metà vecchio e metà nuovo
(l'utente: "fino a che non ha finito la sovrapposizione è orribile, si vede metà muretto vecchio e metà nuovo").

Uso, dalla cartella del repo:
    python v2/tools/maschere.py 1
Legge v2/art/mondo1/griglie/zonaN_prima.png e zonaN_dopo.png, scrive v2/art/mondo1/zone/zonaN_m1.png, _m2.png, _m3.png
(una per catena: piante, mattoni, acqua; bianco con trasparenza, 512×768) e stampa i riquadri da mettere in art/mondo1.js.
Con --anteprima salva anche zonaN_anteprima.png con gli stati (niente, ogni compito da solo, tutti).

Tipi di parte, in pixel del disegno 1024×1536:
  ellisse  [cx, cy, rx, ry]                tutta l'ellisse (per un oggetto che resta nello stesso posto, come l'aiuola)
  pietra   + secchio [cx, cy, rx, ry]      la stradina di pietra del prima e del dopo insieme, più dove cambia nell'ellisse del secchio
  cambia   [[x, y], ...] (poligono)        dove prima e dopo sono diversi dentro il poligono, fuori dalla stradina
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

ZONE = {
    1: [  # L'ingresso: aiuola (piante), muretto (mattoni), vialetto con il secchio (acqua)
        {'tipo': 'ellisse', 'e': [193, 628, 200, 150]},
        {'tipo': 'cambia', 'poli': [[600, 360], [1024, 360], [1024, 860], [690, 860], [650, 780], [630, 640], [615, 470]], 'soglia': 60},
        {'tipo': 'pietra', 'secchio': [585, 735, 95, 110]},
    ],
}
W, H = 512, 768
K = W / 1024


def disk(r):
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx * xx + yy * yy <= r * r


def clean(m, close=6, open_=2, minsz=400, dil=4):
    m = nd.binary_closing(m, structure=disk(close))
    m = nd.binary_fill_holes(m)
    if open_:
        m = nd.binary_opening(m, structure=disk(open_))
    lab, n = nd.label(m)
    keep = np.zeros_like(m)
    for k, sz in enumerate(nd.sum(m, lab, range(1, n + 1)), 1):
        if sz >= minsz:
            keep |= lab == k
    return nd.binary_dilation(keep, structure=disk(dil)) if dil else keep


def stone(im):
    """Stradina di pietra: colori chiari poco saturi tra il beige e il rosa, pezzi grandi."""
    a = np.asarray(im).astype(float)
    h, s, v = np.moveaxis(np.asarray(im.convert('HSV')).astype(float) / 255., 2, 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (s < .42) & (v > .42) & (b > 85) & (r > g - 5) & ((h < .16) | (h > .92))
    m = nd.binary_opening(m, iterations=1)
    m = nd.binary_closing(m, iterations=4)
    lab, n = nd.label(m)
    keep = np.zeros_like(m)
    for k, sz in enumerate(nd.sum(m, lab, range(1, n + 1)), 1):
        if sz > 3000:
            keep |= lab == k
    return nd.binary_fill_holes(keep)


def ellipse(cx, cy, rx, ry):
    yy, xx = np.mgrid[0:H, 0:W]
    return ((xx - cx * K) / (rx * K)) ** 2 + ((yy - cy * K) / (ry * K)) ** 2 <= 1


def polygon(pts):
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon([(x * K, y * K) for x, y in pts], fill=255)
    return np.asarray(im) > 0


def build(z, root):
    g = os.path.join(root, 'v2', 'art', 'mondo1', 'griglie')
    pr = Image.open(os.path.join(g, f'zona{z}_prima.png')).convert('RGB').resize((W, H), Image.LANCZOS)
    do = Image.open(os.path.join(g, f'zona{z}_dopo.png')).convert('RGB').resize((W, H), Image.LANCZOS)
    P, D = np.asarray(pr).astype(float), np.asarray(do).astype(float)
    bl = lambda a: np.stack([nd.gaussian_filter(a[..., k], 1.5) for k in range(3)], -1)
    diff = np.abs(bl(P) - bl(D)).sum(-1)
    parts = ZONE[z]
    path = np.zeros((H, W), bool)
    for p in parts:                                       # la stradina prima: le altre parti non ci entrano
        if p['tipo'] == 'pietra':
            path = clean(stone(pr) | stone(do), close=6, open_=2, minsz=2000, dil=4)
            if p.get('secchio'):
                path |= clean((diff > 70) & ellipse(*p['secchio']), close=5, open_=1, minsz=200, dil=3)
    masks = []
    for p in parts:
        if p['tipo'] == 'ellisse':
            m = ellipse(*p['e'])
        elif p['tipo'] == 'pietra':
            m = path
        else:
            reg = polygon(p['poli']) & ~nd.binary_dilation(path, structure=disk(3))
            m = clean((diff > p.get('soglia', 60)) & reg, close=9, open_=2, minsz=600, dil=5) & ~path
        masks.append(np.clip(nd.gaussian_filter(m.astype(float), 3.5 if p['tipo'] == 'cambia' else 3), 0, 1))
    out = os.path.join(root, 'v2', 'art', 'mondo1', 'zone')
    boxes = []
    for c, m in enumerate(masks):
        a = (m * 255).round().astype(np.uint8)
        rgba = np.dstack([np.full((H, W), 255, np.uint8)] * 3 + [a])
        Image.fromarray(rgba, 'RGBA').save(os.path.join(out, f'zona{z}_m{c + 1}.png'), optimize=True)
        ys, xs = np.where(m > .5)
        boxes.append([int(xs.min() / K), int(ys.min() / K), int((xs.max() + 1) / K), int((ys.max() + 1) / K)])
    print('riquadri (box) per art/mondo1.js:', json.dumps(boxes))
    if '--anteprima' in sys.argv:
        def comp(ms):
            a = np.zeros((H, W))
            for m in ms:
                a = np.maximum(a, m)
            return Image.fromarray((P * (1 - a[..., None]) + D * a[..., None]).astype(np.uint8))
        st = [comp([])] + [comp([m]) for m in masks] + [comp(masks)]
        o = Image.new('RGB', (W * len(st) + 10 * (len(st) - 1), H), 'white')
        for k, im in enumerate(st):
            o.paste(im, (k * (W + 10), 0))
        o.save(os.path.join(g, f'zona{z}_anteprima.png'))
    return boxes


if __name__ == '__main__':
    build(int(sys.argv[1]), os.getcwd())
