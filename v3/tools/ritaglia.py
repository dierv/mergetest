"""Ritaglia le griglie dei disegni della V3 (solo ritaglio e misura, il disegno non si tocca).
Uso: python3 v3/tools/ritaglia.py"""
import os
from PIL import Image
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(HERE, 'art')

def cut(src, cols, rows, names, size=256, margin=10):
    im = Image.open(os.path.join(ART, 'griglie', src)).convert('RGBA')
    W, H = im.size
    cw, ch = W / cols, H / rows
    for k, name in enumerate(names):
        c, r = k % cols, k // cols
        cell = im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch)))
        a = cell.split()[3].point(lambda v: 255 if v > 24 else 0)
        bb = a.getbbox()
        cell = cell.crop(bb)
        s = (size - 2 * margin) / max(cell.size)
        cell = cell.resize((max(1, round(cell.size[0] * s)), max(1, round(cell.size[1] * s))), Image.LANCZOS)
        out = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        out.alpha_composite(cell, ((size - cell.size[0]) // 2, (size - cell.size[1]) // 2))
        out.save(os.path.join(ART, name + '.webp'), quality=90, method=6)
        print(name, bb, out.size)

cut('cuori.png', 4, 1, ['cuori1', 'cuori2', 'cuori4', 'cuori8'])
cut('interfaccia_v3.png', 3, 2, ['vita', 'vite_infinite', 'scopa', 'jolly', 'uovo', 'tappa_oro'])
