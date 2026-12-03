"""Premi a catena (3/12): disegni dell'utente con ChatGPT, solo ritaglio e misura (la grafica non si ritocca).
Uso (dalla cartella del repo): python3 v2/tools/premi.py
  v2/art/mondo1/griglie/premi.png (1536×1024, 4×2 su fondo trasparente: sopra 1 fulmine, 2 fulmini, barattolo piccolo, barattolo
  grande; sotto 1 moneta, pila di 3, mucchietto di 8, cestino di vimini)
→ v2/art/ui/premio_e1–4.webp e premio_m1–4.webp (512×512, al centro, con la loro ombra morbida).
Il foglio ha un velo quasi invisibile su tutto il fondo (alfa 1–11): si azzera, poi ogni icona si ritaglia stretta attorno a quello
che si vede (alfa ≥ 12, ombra compresa; le parti che sconfinano nella cella accanto restano con la loro icona) e si mette al centro del quadrato, tutte alla stessa scala (quella dell'icona più grande)."""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.join(HERE, '..', 'art')
SRC = os.path.join(ART, 'mondo1', 'griglie', 'premi.png'); OUT = os.path.join(ART, 'ui'); S = 512; VELO = 12


def main():
    from scipy import ndimage as ndi
    A = np.asarray(Image.open(SRC).convert('RGBA')).copy(); A[..., 3] = np.where(A[..., 3] < VELO, 0, A[..., 3])
    H, W = A.shape[:2]; cw, ch = W / 4, H / 2
    # le icone possono sconfinare nella cella accanto (il mucchietto, il cestino): ogni parte ben visibile (alfa > 40) va alla cella del
    # suo centro, e ogni punto più leggero (ombra, bordi) va con la parte visibile più vicina
    lab, n = ndi.label(A[..., 3] > 40); idx = np.arange(1, n + 1); area = ndi.sum(np.ones_like(lab), lab, idx); cen = ndi.center_of_mass(lab > 0, lab, idx)
    cella = np.full(n + 1, -1)
    for i in range(n):
        if area[i] >= 15: cella[i + 1] = min(1, int(cen[i][0] // ch)) * 4 + min(3, int(cen[i][1] // cw))
    lab[np.isin(lab, np.nonzero(cella < 0)[0])] = 0
    _, (iy, ix) = ndi.distance_transform_edt(lab == 0, return_indices=True); dove = cella[lab[iy, ix]]
    pezzi = []
    for c in range(8):
        sel = (dove == c) & (A[..., 3] > 0); ys, xs = np.nonzero(sel); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        pz = A[y0:y1, x0:x1].copy(); pz[..., 3] = np.where(sel[y0:y1, x0:x1], pz[..., 3], 0); pezzi.append(Image.fromarray(pz))
    k = S * .92 / max(max(p.size) for p in pezzi)                       # stessa scala per tutte: la più grande al 92%
    for i, p in enumerate(pezzi):
        p = p.resize((max(1, round(p.width * k)), max(1, round(p.height * k))), Image.LANCZOS)
        can = Image.new('RGBA', (S, S), (0, 0, 0, 0)); can.alpha_composite(p, ((S - p.width) // 2, (S - p.height) // 2))
        can.save(os.path.join(OUT, f"premio_{'em'[i // 4]}{i % 4 + 1}.webp"), quality=90)
    print('fatto: premio_e1–4, premio_m1–4')


if __name__ == '__main__':
    main()
