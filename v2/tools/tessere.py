"""Ritaglia le tessere-ostacolo (coprente e trasparente) da un'immagine con due tessere affiancate.
Uso: python tessere.py IMMAGINE.png OUT_DIR  → tessera.webp, tessera_vetro.webp (512×512, bordo a bordo, senza ombra).
Le tessere restano come l'originale: nella trasparente il centro velato di ChatGPT non si tocca
(decisione dell'utente: il pezzo sotto "deve vedersi appena")."""
import sys, os
import numpy as np
from PIL import Image

S = 512

def square(arr):
    a = arr[..., 3] > 40; ys, xs = np.nonzero(a)
    crop = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = crop.shape[:2]; n = max(h, w)
    out = np.zeros((n, n, 4), np.uint8); out[(n - h) // 2:(n - h) // 2 + h, (n - w) // 2:(n - w) // 2 + w] = crop
    return Image.fromarray(out, 'RGBA').resize((S, S), Image.LANCZOS)

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    arr = np.asarray(Image.open(src).convert('RGBA')); mid = arr.shape[1] // 2
    piena = square(arr[:, :mid]); vetro = square(arr[:, mid:])
    for nm, im in (('tessera', piena), ('tessera_vetro', vetro)):
        fn = os.path.join(dst, nm + '.webp'); im.save(fn, 'WEBP', quality=88, method=6); print(nm, os.path.getsize(fn))
