#!/usr/bin/env python3
"""Maschere delle 24 missioni della Home di ogni mondo (29/11 sera: un disegno solo, 8 zone, 3 missioni per zona).

Mondo 1, Giardino delle stelle (metodo "confronto"):

Il "dopo" (fatto dall'utente con ChatGPT modificando il "prima") si scopre solo dove cambia la cosa di quella missione.
Le parti che cambiano si trovano confrontando prima e dopo; ogni parte va alla missione di cui contiene un punto (SEMI qui sotto,
in pixel del disegno 1024×1536). Una parte con dentro punti di missioni diverse (alberi che si toccano) si divide: ogni pixel va
al punto più vicino. Una parte senza punti (foglie sparse) va alla missione del punto più vicino al suo centro.

Mondo 2, Borgo delle fontane (metodo "oggetti", 30/11): il "dopo" cambia quasi dappertutto (da secco a verde), quindi il confronto
non basta. Per ogni missione ci sono i suoi oggetti (OGGETTI2: ellissi x, y, rx, ry in pixel del disegno, grandi abbastanza da coprire
l'oggetto sia nel prima sia nel dopo); ogni punto del disegno va alla missione dell'oggetto più vicino, così ogni missione scopre i suoi
oggetti e il pezzo di borgo intorno, e finita la zona tutta la zona è nuova. hits = gli oggetti (dove si tocca).

Uso, dalla cartella del repo:
    /home/claude/bvenv/bin/python v2/tools/giardino.py [2] [--anteprima]
Mondo 1 (senza numero): legge v2/art/mondo1/griglie/stelle_prima.png e stelle_dopo.png, scrive v2/art/mondo1/giardino/stelle_prima.webp,
stelle_dopo.webp e m01.png … m24.png (bianco con trasparenza, 512×768), e stampa spots, need, boxes e hits da mettere in art/mondo1.js.
Mondo 2: legge v2/art/mondo2/griglie/borgo_prima.png e borgo_dopo.png, scrive in v2/art/mondo2/borgo/ e stampa i dati per art/mondo2.js.
Con --anteprima scrive anche /tmp/giardino_anteprima.png (le 24 maschere colorate e numerate).
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(REPO, 'v2', 'art', 'mondo1', 'griglie')
OUT = os.path.join(REPO, 'v2', 'art', 'mondo1', 'giardino')
W, H = 512, 768

# missione k = (livello − 1) × 3 + c; c = 0: 3 pezzi del gradino G−2, 1: 2 del G−1, 2: 1 del G (l'obiettivo)
SEMI = {
    # 1 L'ingresso
    0: [(473, 1141), (630, 1163), (797, 1186),                                   # Pulire il vialetto: le 3 fioriere
        (434, 1266), (346, 1166), (598, 1283), (325, 1279), (436, 1366), (713, 1360), (724, 1332), (790, 1346),
        (275, 1371), (64, 1259), (30, 1335), (85, 1388)],                         # … e le foglie sul vialetto e sul prato
    1: [(193, 1445), (818, 1446)],                                                # Fiori al cancelletto
    2: [(174, 1286)],                                                             # L'aiuola dell'ingresso
    # 2 Il vialetto
    3: [(407, 1023), (508, 989), (607, 978)],                                     # Vasi lungo il vialetto
    4: [(734, 1048), (857, 1074)],                                                # Piante alla panchina
    5: [(160, 1078)],                                                             # La siepe bassa
    # 3 Le aiuole
    6: [(196, 773), (459, 805), (141, 945)],                                      # Le aiuole piccole
    7: [(64, 863)],                                                               # Il bordo delle aiuole
    8: [(314, 885)],                                                              # L'aiuola grande
    # 4 Il prato
    9: [(720, 515), (818, 515), (930, 514), (417, 691)],                          # Intorno al prato
    10: [(798, 741), (886, 758)],                                                 # Cespugli al dondolo
    11: [(632, 700), (610, 620)],                                                 # L'alberello del prato
    # 5 Il frutteto
    12: [(235, 560), (320, 555), (409, 558)],                                     # La siepe del frutteto
    13: [(261, 463), (354, 463)],                                                 # Il filare di alberelli
    14: [(120, 470), (150, 520), (135, 490)],                                     # L'albero in fiore
    # 6 Lo stagno
    15: [(480, 385), (540, 420)],                                                 # Alberelli sulla riva
    16: [(615, 369), (800, 345)],                                                 # Alberi al ponticello
    17: [(905, 250), (900, 330)],                                                 # Il grande albero dello stagno
    # 7 La casetta
    18: [(320, 255), (500, 245), (565, 245)],                                     # Il viale in fiore
    19: [(118, 327)],                                                             # Grandi alberi per l'ombra
    20: [(420, 215), (430, 290)],                                                 # La casetta sull'albero
    # 8 La radura delle stelle
    21: [(460, 35), (660, 35)],                                                   # I grandi alberi della radura
    22: [(400, 90), (395, 150), (745, 110)],                                      # Casette per gli amici del bosco
    23: [(565, 80), (565, 135)],                                                  # L'albero delle stelle
}


# Mondo 2: oggetti di ogni missione, dal basso (la porta) in alto (la piazza delle stelle), nei nomi di art/mondo2.js
OGGETTI2 = {   # sul "dopo" V2 dell'utente (30/11 sera, meno fiori, fatto modificando il "prima": gli oggetti stanno negli stessi posti)
    # 1 La porta del borgo
    0: [(212, 1235, 108, 95), (255, 1345, 55, 20), (725, 1328, 55, 24)],                # Lavare il selciato: la fontanella e il selciato
    1: [(825, 1260, 62, 70)],                                                             # Annaffiare i vasi: il vaso grande col secchio
    2: [(548, 1255, 115, 48)],                                                            # Riempire l'abbeveratoio (coi pesci)
    # 2 Il lavatoio
    3: [(758, 1003, 75, 32)],                                                             # Sciacquare i panni
    4: [(742, 1060, 118, 40), (512, 1040, 73, 40), (610, 1137, 190, 36)],                 # Riempire le vasche: lavatoio, vaschetta, vasca lunga
    5: [(378, 1055, 95, 45)],                                                             # L'orto del lavatoio
    # 3 La piazzetta
    6: [(215, 860, 65, 75), (470, 960, 60, 24)],                                          # Pulire la piazza: la fontanella e il selciato
    7: [(550, 868, 47, 43)],                                                              # Le aiuole della piazza: il vaso col secchio
    8: [(402, 875, 82, 48)],                                                              # La fontanella della piazza
    # 4 Il cortile
    9: [(540, 693, 50, 22), (785, 660, 45, 25), (902, 658, 52, 30)],                      # I vasi sui balconi
    10: [(605, 752, 32, 38), (835, 782, 32, 35)],                                         # i 2 vasi del cortile
    11: [(700, 708, 42, 45)],                                                             # la fontanella sul muro
    # 5 Il mulino
    12: [(190, 630, 55, 32), (110, 700, 60, 55)],                                         # Il canale del mulino
    13: [(451, 572, 62, 30), (562, 548, 53, 30)],                                         # Le vasche dei pesci
    14: [(285, 535, 75, 62)],                                                             # la ruota del mulino
    # 6 Il chiostro
    15: [(470, 360, 30, 60), (915, 365, 28, 60)],                                         # il verde sulle colonne
    16: [(560, 397, 32, 42), (840, 398, 32, 43)],                                         # i 2 vasi del chiostro
    17: [(700, 410, 90, 42)],                                                             # La vasca degli uccellini (con le ninfee)
    # 7 Il belvedere
    18: [(338, 252, 82, 32)],                                                             # la vasca lunga
    19: [(465, 235, 33, 35)],                                                             # il vaso fiorito
    20: [(172, 200, 48, 60)],                                                             # la fontanella del belvedere
    # 8 La piazza delle stelle
    21: [(715, 225, 60, 20), (850, 200, 45, 22)],                                         # il verde lungo la terrazza
    22: [(472, 122, 38, 35), (827, 122, 38, 35)],                                         # Le fontane gemelle
    23: [(635, 85, 80, 75)],                                                              # La Fontana delle stelle
}


def oggetti(sp, sd, out, nome, ogg):
    """Metodo "oggetti" (mondo 2): ogni punto alla missione dell'oggetto più vicino, a metà risoluzione."""
    prima = Image.open(os.path.join(sp)).convert('RGB'); dopo = Image.open(os.path.join(sd)).convert('RGB')
    FW, FH = prima.size; s = W / FW
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.zeros((24, H, W))
    for k in range(24):
        inside = np.zeros((H, W), bool)
        for x, y, rx, ry in ogg[k]:
            inside |= ((xx - x * s) / (rx * s)) ** 2 + ((yy - y * s) / (ry * s)) ** 2 <= 1
        dist[k] = nd.distance_transform_edt(~inside)
    owner = dist.argmin(0)
    os.makedirs(out, exist_ok=True)
    prima.save(os.path.join(out, nome + '_prima.webp'), quality=84, method=6)
    dopo.save(os.path.join(out, nome + '_dopo.webp'), quality=84, method=6)
    spots, need, boxes, hits = [], [], [], []
    for k in range(24):
        mk = owner == k
        alpha = np.clip(nd.gaussian_filter(mk.astype(float), 6) * 2, 0, 1)      # bordo morbido: con la vicina fatta, somma piena
        rgba = Image.new('RGBA', (W, H), (255, 255, 255, 0)); rgba.putalpha(Image.fromarray((alpha * 255).astype(np.uint8)))
        rgba.save(os.path.join(out, f'm{k + 1:02d}.png'), optimize=True)
        ys, xs = np.nonzero(alpha > .05)
        boxes.append([int(xs.min() / s), int(ys.min() / s), int(xs.max() / s), int(ys.max() / s)])
        o = ogg[k]
        x0 = min(x - rx for x, y, rx, ry in o); x1 = max(x + rx for x, y, rx, ry in o)
        y0 = min(y - ry for x, y, rx, ry in o); y1 = max(y + ry for x, y, rx, ry in o)
        spots.append([(x0 + x1) // 2, (y0 + y1) // 2, (x1 - x0) // 2, (y1 - y0) // 2])
        hits.append(sorted([list(h) for h in o], key=lambda h: (h[1], h[0])))
        x, y, rx, ry = o[0]; need.append([x, int(y - ry * .4)])
    return dopo, owner, spots, need, boxes, hits


def main():
    if '2' in sys.argv[1:]:
        g = os.path.join(REPO, 'v2', 'art', 'mondo2', 'griglie')
        dopo, owner, spots, need, boxes, hits = oggetti(os.path.join(g, 'borgo_prima.png'), os.path.join(g, 'borgo_dopo.png'),
                                                        os.path.join(REPO, 'v2', 'art', 'mondo2', 'borgo'), 'borgo', OGGETTI2)
        stampa(dopo, owner, spots, need, boxes, hits)
        return
    prima = Image.open(os.path.join(SRC, 'stelle_prima.png')).convert('RGB')
    dopo = Image.open(os.path.join(SRC, 'stelle_dopo.png')).convert('RGB')
    a, b = np.asarray(prima).astype(float), np.asarray(dopo).astype(float)
    d = nd.gaussian_filter(np.abs(a - b).sum(2), 3)
    m = d > 70
    m = nd.binary_opening(m, iterations=2); m = nd.binary_closing(m, iterations=6); m = nd.binary_fill_holes(m)
    lab, n = nd.label(m)
    sizes = nd.sum(m, lab, range(1, n + 1))
    seeds = [(k, x, y) for k, pts in SEMI.items() for x, y in pts]
    owner = np.full(m.shape, -1, int)
    core = np.zeros((24,) + m.shape, bool)                       # parti con dentro un punto: il posto da toccare
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    for c in range(1, n + 1):
        if sizes[c - 1] < 300:
            continue
        reg = lab == c
        inside = [(k, x, y) for k, x, y in seeds if reg[y, x]]
        ks = sorted({k for k, _, _ in inside})
        if len(ks) == 1:
            owner[reg] = ks[0]; core[ks[0]] |= reg
        elif ks:                                                   # parte condivisa: ogni pixel al punto più vicino
            ys, xs = np.nonzero(reg)
            dd = np.stack([(xs - x) ** 2 + (ys - y) ** 2 for _, x, y in inside])
            win = np.array([k for k, _, _ in inside])[dd.argmin(0)]
            owner[ys, xs] = win
            for k in ks:
                sel = win == k; core[k][ys[sel], xs[sel]] = True
        else:                                                      # senza punti: alla missione del punto più vicino
            cy, cx = nd.center_of_mass(reg)
            k = min(seeds, key=lambda s: (s[1] - cx) ** 2 + (s[2] - cy) ** 2)[0]
            owner[reg] = k
    os.makedirs(OUT, exist_ok=True)
    prima.save(os.path.join(OUT, 'stelle_prima.webp'), quality=84, method=6)
    dopo.save(os.path.join(OUT, 'stelle_dopo.webp'), quality=84, method=6)
    spots, need, boxes, hits, miss = [], [], [], [], []
    for k in range(24):
        mk = owner == k
        if not mk.any():
            miss.append(k); spots.append([0, 0, 1, 1]); need.append([0, 0]); boxes.append([0, 0, 1, 1]); hits.append([]); continue
        mk = nd.binary_dilation(mk, iterations=6)
        alpha = np.clip(nd.gaussian_filter(mk.astype(float), 4) * 1.6, 0, 1)
        im = Image.fromarray((alpha * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
        rgba = Image.new('RGBA', (W, H), (255, 255, 255, 0)); rgba.putalpha(im)
        rgba.save(os.path.join(OUT, f'm{k + 1:02d}.png'), optimize=True)
        ys, xs = np.nonzero(mk); boxes.append([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
        cm = core[k] if core[k].any() else mk
        ys, xs = np.nonzero(cm)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        spots.append([int((x0 + x1) // 2), int((y0 + y1) // 2), int((x1 - x0) // 2), int((y1 - y0) // 2)])
        ol, on = nd.label(cm); hk = []; main = None                 # un posto da toccare per ogni oggetto della missione (non le foglie)
        x0s, y0s = SEMI[k][0]
        for j, sl in enumerate(nd.find_objects(ol), 1):
            h = [(sl[1].start + sl[1].stop) // 2, (sl[0].start + sl[0].stop) // 2, (sl[1].stop - sl[1].start) // 2, (sl[0].stop - sl[0].start) // 2]
            if ol[y0s, x0s] == j: main = h
            if (ol[sl] == j).sum() >= 1500: hk.append(h)
        hk.sort(key=lambda h: (h[1], h[0])); hits.append(hk)
        bx, by, brx, bry = main or hk[0]                            # il fumetto sopra l'oggetto del primo punto
        need.append([int(bx), int(by - bry * .4)])
    if miss:
        print('ATTENZIONE: missioni senza parti che cambiano:', [k + 1 for k in miss])
    stampa(dopo, owner, spots, need, boxes, hits)


def stampa(dopo, owner, spots, need, boxes, hits):
    print('spots:', json.dumps(spots).replace(' ', ''))
    print('need:', json.dumps(need).replace(' ', ''))
    print('boxes:', json.dumps(boxes).replace(' ', ''))
    print('hits:', json.dumps(hits).replace(' ', ''))
    if '--anteprima' in sys.argv:
        rng = np.random.RandomState(3); col = (rng.rand(24, 3) * 200 + 55).astype(np.uint8)
        ov = np.asarray(dopo).copy()
        if owner.shape != ov.shape[:2]:
            owner = np.asarray(Image.fromarray(owner.astype(np.uint8)).resize((ov.shape[1], ov.shape[0]), Image.NEAREST)).astype(int)
        for k in range(24):
            sel = owner == k; ov[sel] = (ov[sel] * .35 + col[k] * .65).astype(np.uint8)
        im = Image.fromarray(ov); dr = ImageDraw.Draw(im)
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
        for k in range(24):
            for x, y, rx, ry in hits[k]:
                dr.ellipse([x - rx, y - ry, x + rx, y + ry], outline=tuple(int(v) for v in col[k]), width=4)
                dr.text((x - 14, y - 18), str(k + 1), fill=(255, 255, 255), font=f, stroke_width=4, stroke_fill=(0, 0, 0))
            dr.ellipse([need[k][0] - 7, need[k][1] - 7, need[k][0] + 7, need[k][1] + 7], fill=(255, 255, 255), outline=(0, 0, 0), width=2)
        im.save('/tmp/giardino_anteprima.png')


if __name__ == '__main__':
    main()
