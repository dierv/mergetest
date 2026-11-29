"""Immagini del minigioco "Taglia la frutta" (disegni dell'utente con ChatGPT, 29/11 notte).
Uso (dalla cartella del repo): python v2/tools/minigioco.py
  griglie/minigioco_interi.png (3×3: pesca, mela, pera, arancia, limone, ciliegie, kiwi, fragola, vespa)
  griglie/minigioco_meta.png   (3×3: le stesse metà tagliate, poi il cesto)
  griglie/minigioco_sfondo.png (1024×1536)
→ art/mondo1/minigioco/frutto1–8.webp, vespa.webp, meta1–8.webp, cesto.webp (256×256, centrati, senza ombra: volano) e sfondo.webp.
Solo ritaglio e misura, la grafica non si ritocca."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.join(HERE, '..', 'art', 'mondo1'); G = os.path.join(ART, 'griglie')
OUT = os.path.join(ART, 'minigioco'); S = 256


def cut(path, cols=3, rows=3):
    im = Image.open(path).convert('RGBA'); A = np.asarray(im); H, W = A.shape[:2]
    mask = A[..., 3] > 40; lab, n = ndi.label(mask); idx = np.arange(1, n + 1)
    area = ndi.sum(mask, lab, idx); cen = ndi.center_of_mass(mask, lab, idx)
    cw, ch = W / cols, H / rows; cells = {}
    for i in range(n):
        if area[i] < 15: continue
        cy, cx = cen[i]; cells.setdefault((min(rows - 1, int(cy // ch)), min(cols - 1, int(cx // cw))), []).append(i + 1)
    out = []
    for r in range(rows):
        for c in range(cols):
            sel = np.isin(lab, cells[(r, c)]); ys, xs = np.where(sel)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            piece = A[y0:y1, x0:x1].copy(); piece[..., 3] = np.where(sel[y0:y1, x0:x1], piece[..., 3], 0)
            p = Image.fromarray(piece); k = S * .92 / max(p.size); p = p.resize((max(1, round(p.width * k)), max(1, round(p.height * k))), Image.LANCZOS)
            can = Image.new('RGBA', (S, S), (0, 0, 0, 0)); can.paste(p, ((S - p.width) // 2, (S - p.height) // 2), p); out.append(can)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    interi = cut(os.path.join(G, 'minigioco_interi.png')); meta = cut(os.path.join(G, 'minigioco_meta.png'))
    for k in range(8):
        interi[k].save(os.path.join(OUT, f'frutto{k + 1}.webp'), quality=90); meta[k].save(os.path.join(OUT, f'meta{k + 1}.webp'), quality=90)
    interi[8].save(os.path.join(OUT, 'vespa.webp'), quality=90); meta[8].save(os.path.join(OUT, 'cesto.webp'), quality=90)
    Image.open(os.path.join(G, 'minigioco_sfondo.png')).convert('RGB').save(os.path.join(OUT, 'sfondo.webp'), quality=86)
    print('fatto:', sorted(os.listdir(OUT)))


if __name__ == '__main__':
    main()
