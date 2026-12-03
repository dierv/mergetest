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

def cut_same(src, cols, rows, names, size=256, margin=6):
    """Come cut, ma con lo stesso riquadro e la stessa scala per tutte le caselle (cespugli: i 3 stati devono combaciare)."""
    im = Image.open(os.path.join(ART, 'griglie', src)).convert('RGBA')
    W, H = im.size
    cw, ch = W / cols, H / rows
    cells, box = [], [1e9, 1e9, -1, -1]
    for k in range(len(names)):
        c, r = k % cols, k // cols
        cell = im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch)))
        bb = cell.split()[3].point(lambda v: 255 if v > 24 else 0).getbbox()
        box = [min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3])]
        cells.append(cell)
    side = max(box[2] - box[0], box[3] - box[1])
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    for cell, name in zip(cells, names):
        sq = cell.crop((round(cx - side / 2), round(cy - side / 2), round(cx + side / 2), round(cy + side / 2)))
        sq = sq.resize((size - 2 * margin, size - 2 * margin), Image.LANCZOS)
        out = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        out.alpha_composite(sq, (margin, margin))
        out.save(os.path.join(ART, name + '.webp'), quality=90, method=6)
        print(name, box, out.size)

cut('cuori.png', 4, 1, ['cuori1', 'cuori2', 'cuori4', 'cuori8'])
cut('interfaccia_v3.png', 3, 2, ['vita', 'vite_infinite', 'scopa', 'jolly', 'uovo', 'tappa_oro'])
# cespugli (3/12): colonne = 3 varianti; righe = spesso (Serra e livelli, 2 colpi), rado (livelli, 1 colpo), aperto (Serra, si vede sotto)
cut_same('cespugli.png', 3, 3, ['cesp_spesso1', 'cesp_spesso2', 'cesp_spesso3', 'cesp_rado1', 'cesp_rado2', 'cesp_rado3', 'cesp_aperto1', 'cesp_aperto2', 'cesp_aperto3'], margin=0)
# lucchetti (3/12): chiuso e aperto, stessa scala
cut_same('lucchetti.png', 2, 1, ['lucchetto', 'lucchetto_aperto'])
