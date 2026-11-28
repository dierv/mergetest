"""Ritaglia una griglia di icone (es. 4×3 da ChatGPT, sfondo trasparente) in icone singole 512×512.
Uso: python taglia_griglia.py GRIGLIA.png PREFISSO OUT_DIR [colonne righe]
     → OUT_DIR/PREFISSO1.webp … PREFISSO12.webp (ordine: da sinistra a destra, dall'alto in basso).
Ogni oggetto (con i suoi pezzi staccati: brillantini, gocce) viene inquadrato allo stesso modo:
stessa larghezza/altezza massima, appoggiato alla stessa altezza, con una piccola ombra morbida sotto."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

S = 512

def cut(path, cols=4, rows=3):
    im = Image.open(path).convert('RGBA'); A = np.asarray(im).copy()
    H, W = A.shape[:2]; al = A[..., 3].astype(float)
    mask = al > 40
    lab, n = ndi.label(mask)
    if n == 0: raise SystemExit('nessun oggetto trovato')
    idx = np.arange(1, n + 1)
    area = ndi.sum(mask, lab, idx); cen = ndi.center_of_mass(mask, lab, idx); boxes = ndi.find_objects(lab)
    cw, ch = W / cols, H / rows
    # oggetto principale di ogni cella = componente più grande col baricentro nella cella
    main = {}
    for i in range(n):
        cy, cx = cen[i]; cell = (min(rows - 1, int(cy // ch)), min(cols - 1, int(cx // cw)))
        if cell not in main or area[i] > area[main[cell]]: main[cell] = i
    if len(main) != cols * rows: raise SystemExit(f'trovati {len(main)} oggetti invece di {cols * rows}')
    def bdist(a, b):
        (ya, xa), (yb, xb) = boxes[a], boxes[b]
        dy = max(0, ya.start - yb.stop, yb.start - ya.stop); dx = max(0, xa.start - xb.stop, xb.start - xa.stop)
        return (dx * dx + dy * dy) ** 0.5
    owner = {}
    for i in range(n):
        if area[i] < 15: continue
        owner[i] = min(main, key=lambda c: (0 if main[c] == i else bdist(i, main[c]) + 1e-3 * abs(area[main[c]])))
    out = []
    for r in range(rows):
        for c in range(cols):
            mine = [i for i, cell in owner.items() if cell == (r, c)]
            sel = np.isin(lab, [i + 1 for i in mine])
            sel = ndi.binary_dilation(sel, iterations=8)            # tiene i bordi morbidi
            a = np.where(sel, al, 0.0)
            a = np.clip((a - 30) * 255.0 / (250 - 30), 0, 255)      # via la foschia, opaco pieno dentro
            ys, xs = np.nonzero(a > 8)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            piece = A[y0:y1, x0:x1].copy(); piece[..., 3] = a[y0:y1, x0:x1].astype(np.uint8)
            out.append(Image.fromarray(piece, 'RGBA'))
    return out

def place(obj):
    w, h = obj.size; k = min(0.86 * S / w, 0.84 * S / h)
    obj = obj.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS); w, h = obj.size
    bottom = round(0.93 * S); x, y = (S - w) // 2, bottom - h
    can = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    sh = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    sw, sh_h = w * 0.40, S * 0.035
    d.ellipse((S / 2 - sw, bottom - sh_h * 0.9, S / 2 + sw, bottom + sh_h * 0.6), fill=(45, 30, 20, 70))
    can.alpha_composite(sh.filter(ImageFilter.GaussianBlur(S * 0.016)))
    can.alpha_composite(obj, (x, y))
    return can

if __name__ == '__main__':
    path, pre, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    cols, rows = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (4, 3)
    os.makedirs(dst, exist_ok=True)
    for k, obj in enumerate(cut(path, cols, rows), 1):
        img = place(obj); fn = os.path.join(dst, f'{pre}{k}.webp')
        img.save(fn, 'WEBP', quality=86, method=6)
        print(f'{pre}{k}', obj.size, os.path.getsize(fn))
