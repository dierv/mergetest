"""Immagini dei minigiochi (disegni dell'utente con ChatGPT).
Mondo 4, "Pesca i pesci" (3/12): python v2/tools/minigioco.py 4
  mondo4/griglie/minigioco_elementi.png (4×3 su fondo trasparente: 6 pesci rivolti a destra (pagliaccio arancione, giallo, palla azzurro,
  verde, rosa con le pinne a velo, viola con la lucina), granchio, scarpone con l'alga, secchio pieno di pesci, spruzzo a corona, schizzo
  di gocce, cerchio d'onda) e minigioco_sfondo.png (1024×1536: il mare dal pontile)
→ art/mondo4/minigioco/pesce1–6.webp, granchio, scarpone, secchio, spruzzo, schizzo, onda (256×256, al centro) e sfondo.webp.
  Come il mondo 3: il velo quasi invisibile del fondo (alfa 1–11) si azzera prima del ritaglio.
Mondo 3, "Acchiappa i mattoni" (3/12): python v2/tools/minigioco.py 3
  mondo3/griglie/minigioco_elementi.png (4×3 su fondo trasparente: 6 mattoni, mattone rovente senza fiamme (le anima il gioco), vaso di
  ceramica, carriola vuota, carriola piena, nuvola di polvere, cocci del vaso) e minigioco_sfondo.png (1024×1536)
→ art/mondo3/minigioco/mattone1–6.webp, rovente, vaso, carriola, carriola_piena, polvere, cocci (256×256, al centro) e sfondo.webp.
  Il foglio ha un velo quasi invisibile su tutto il fondo (alfa 1–11): si azzera prima del ritaglio; il bagliore del mattone rovente resta.
Mondo 2, "Scoppia le bolle" (30/11): python v2/tools/minigioco.py 2
  mondo2/griglie/minigioco_elementi.png (3×3: bolle azzurra, verde acqua, rosa, gialla, viola, arancione, medusa, riccio, secchio)
  mondo2/griglie/minigioco_scoppi.png   (3×2: le stesse bolle che scoppiano)
  mondo2/griglie/minigioco_sfondo.png e sfondo_gioco.png (1024×1536)
→ art/mondo2/minigioco/bolla1–6.webp, medusa, riccio, secchio, scoppio1–6.webp (256×256, centrati) e sfondo.webp, art/mondo2/sfondo_gioco.webp.
  Qui il ritaglio tiene tutta la trasparenza dentro il riquadro (il vetro delle bolle è quasi trasparente: non si toglie niente).
Mondo 1, "Taglia la frutta" (29/11 notte). Uso (dalla cartella del repo): python v2/tools/minigioco.py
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


def box(path, cols, rows):
    """Ogni cella: le parti che si vedono (alfa > 40) col centro nella cella, nel loro riquadro con la trasparenza originale intatta
    (tolte solo le parti delle celle vicine che sconfinano), in 256×256 al 92%."""
    im = Image.open(path).convert('RGBA'); A = np.asarray(im); H, W = A.shape[:2]
    mask = A[..., 3] > 40; lab, n = ndi.label(mask); idx = np.arange(1, n + 1)
    area = ndi.sum(mask, lab, idx); cen = ndi.center_of_mass(mask, lab, idx); cw, ch = W / cols, H / rows; cells = {}
    for i in range(n):
        if area[i] < 15: continue
        cy, cx = cen[i]; cells.setdefault((min(rows - 1, int(cy // ch)), min(cols - 1, int(cx // cw))), []).append(i + 1)
    out = []
    for r in range(rows):
        for c in range(cols):
            sel = np.isin(lab, cells[(r, c)]); ys, xs = np.where(sel)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            piece = A[y0:y1, x0:x1].copy(); other = (lab[y0:y1, x0:x1] > 0) & ~sel[y0:y1, x0:x1]
            piece[..., 3] = np.where(other, 0, piece[..., 3])
            p = Image.fromarray(piece); k = S * .92 / max(p.size)
            p = p.resize((max(1, round(p.width * k)), max(1, round(p.height * k))), Image.LANCZOS)
            can = Image.new('RGBA', (S, S), (0, 0, 0, 0)); can.alpha_composite(p, ((S - p.width) // 2, (S - p.height) // 2)); out.append(can)
    return out


def mondo2():
    A2 = os.path.join(HERE, '..', 'art', 'mondo2'); G2 = os.path.join(A2, 'griglie'); O2 = os.path.join(A2, 'minigioco')
    os.makedirs(O2, exist_ok=True)
    el = box(os.path.join(G2, 'minigioco_elementi.png'), 3, 3); sc = box(os.path.join(G2, 'minigioco_scoppi.png'), 3, 2)
    for k in range(6):
        el[k].save(os.path.join(O2, f'bolla{k + 1}.webp'), quality=90); sc[k].save(os.path.join(O2, f'scoppio{k + 1}.webp'), quality=90)
    for k, n in ((6, 'medusa'), (7, 'riccio'), (8, 'secchio')):
        el[k].save(os.path.join(O2, n + '.webp'), quality=90)
    Image.open(os.path.join(G2, 'minigioco_sfondo.png')).convert('RGB').save(os.path.join(O2, 'sfondo.webp'), quality=86)
    Image.open(os.path.join(G2, 'sfondo_gioco.png')).convert('RGB').save(os.path.join(A2, 'sfondo_gioco.webp'), quality=86)
    print('fatto:', sorted(os.listdir(O2)))


def mondo3():
    A3 = os.path.join(HERE, '..', 'art', 'mondo3'); G3 = os.path.join(A3, 'griglie'); O3 = os.path.join(A3, 'minigioco')
    os.makedirs(O3, exist_ok=True)
    src = os.path.join(G3, 'minigioco_elementi.png'); A = np.asarray(Image.open(src).convert('RGBA')).copy()
    A[..., 3] = np.where(A[..., 3] < 12, 0, A[..., 3]); tmp = os.path.join(O3, '_pulito.png'); Image.fromarray(A).save(tmp)
    el = box(tmp, 4, 3); os.remove(tmp)
    nomi = [f'mattone{k + 1}' for k in range(6)] + ['rovente', 'vaso', 'carriola', 'carriola_piena', 'polvere', 'cocci']
    for im, n in zip(el, nomi): im.save(os.path.join(O3, n + '.webp'), quality=90)
    Image.open(os.path.join(G3, 'minigioco_sfondo.png')).convert('RGB').save(os.path.join(O3, 'sfondo.webp'), quality=86)
    print('fatto:', sorted(os.listdir(O3)))


def mondo4():
    A4 = os.path.join(HERE, '..', 'art', 'mondo4'); G4 = os.path.join(A4, 'griglie'); O4 = os.path.join(A4, 'minigioco')
    os.makedirs(O4, exist_ok=True)
    src = os.path.join(G4, 'minigioco_elementi.png'); A = np.asarray(Image.open(src).convert('RGBA')).copy()
    A[..., 3] = np.where(A[..., 3] < 12, 0, A[..., 3]); tmp = os.path.join(O4, '_pulito.png'); Image.fromarray(A).save(tmp)
    el = box(tmp, 4, 3); os.remove(tmp)
    nomi = [f'pesce{k + 1}' for k in range(6)] + ['granchio', 'scarpone', 'secchio', 'spruzzo', 'schizzo', 'onda']
    for im, n in zip(el, nomi): im.save(os.path.join(O4, n + '.webp'), quality=90)
    Image.open(os.path.join(G4, 'minigioco_sfondo.png')).convert('RGB').save(os.path.join(O4, 'sfondo.webp'), quality=86)
    print('fatto:', sorted(os.listdir(O4)))


def main():
    import sys
    if '4' in sys.argv[1:]:
        return mondo4()
    if '3' in sys.argv[1:]:
        return mondo3()
    if '2' in sys.argv[1:]:
        return mondo2()
    os.makedirs(OUT, exist_ok=True)
    interi = cut(os.path.join(G, 'minigioco_interi.png')); meta = cut(os.path.join(G, 'minigioco_meta.png'))
    for k in range(8):
        interi[k].save(os.path.join(OUT, f'frutto{k + 1}.webp'), quality=90); meta[k].save(os.path.join(OUT, f'meta{k + 1}.webp'), quality=90)
    interi[8].save(os.path.join(OUT, 'vespa.webp'), quality=90); meta[8].save(os.path.join(OUT, 'cesto.webp'), quality=90)
    Image.open(os.path.join(G, 'minigioco_sfondo.png')).convert('RGB').save(os.path.join(OUT, 'sfondo.webp'), quality=86)
    print('fatto:', sorted(os.listdir(OUT)))


if __name__ == '__main__':
    main()
