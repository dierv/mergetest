"""Ritaglia le tessere-ostacolo (coprente e trasparente) da un'immagine con due tessere affiancate.
Uso: python tessere.py IMMAGINE.png OUT_DIR  → tessera.webp, tessera_vetro.webp (512×512, bordo a bordo, senza ombra).
Nella trasparente il centro diventa una velatura uniforme (verde del mondo, opacità VELO) al posto di quella irregolare."""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

S, VELO = 512, 0.28

def square(arr):
    a = arr[..., 3] > 40; ys, xs = np.nonzero(a)
    crop = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = crop.shape[:2]; n = max(h, w)
    out = np.zeros((n, n, 4), np.uint8); out[(n - h) // 2:(n - h) // 2 + h, (n - w) // 2:(n - w) // 2 + w] = crop
    return Image.fromarray(out, 'RGBA').resize((S, S), Image.LANCZOS)

def glass(img):
    A = np.asarray(img).astype(float); al = A[..., 3]
    inner = (al > 20) & (al < 215)                         # il centro semitrasparente
    lab, _ = ndi.label(inner); c = lab[S // 2, S // 2]
    m = ndi.binary_fill_holes(lab == c) if c else inner
    m = ndi.binary_opening(m, iterations=2)
    soft = ndi.gaussian_filter(m.astype(float), 1.2)        # bordo morbido verso la cornice
    col = A[m][:, :3].mean(0)                              # verde medio del centro
    y = np.linspace(0, 1, S)[:, None]
    tint = np.clip(col[None, None, :] * (1.15 - 0.25 * y[..., None]), 0, 255)   # un filo più chiaro in alto
    A[..., :3] = A[..., :3] * (1 - soft[..., None]) + tint * soft[..., None]
    A[..., 3] = al * (1 - soft) + 255 * VELO * soft
    return Image.fromarray(A.clip(0, 255).astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    arr = np.asarray(Image.open(src).convert('RGBA')); mid = arr.shape[1] // 2
    piena = square(arr[:, :mid]); vetro = glass(square(arr[:, mid:]))
    for nm, im in (('tessera', piena), ('tessera_vetro', vetro)):
        fn = os.path.join(dst, nm + '.webp'); im.save(fn, 'WEBP', quality=88, method=6); print(nm, os.path.getsize(fn))
