#!/usr/bin/env python3
"""Maschere delle 24 missioni della Home di ogni mondo (un disegno solo, 8 zone, 3 missioni per zona).

Regola dell'utente (1/12): si parte dalla mappa FINALE (il "dopo") e il "prima" si fa TOGLIENDO (acqua, fiori…) con lo strumento di
modifica di ChatGPT; cambiano solo gli oggetti delle missioni, tutto il resto resta uguale.

Metodo "confronto": il "dopo" si scopre solo dove cambia la cosa di quella missione. Le parti che cambiano si trovano confrontando
prima e dopo; ogni parte va alla missione di cui contiene un punto (SEMI, in pixel del disegno 1024×1536). Una parte con dentro
punti di missioni diverse (alberi che si toccano, panni e vasche) si divide: ogni pixel va al punto più vicino.
Le parti senza punti non vanno a nessuno (ritocchi del disegno: cambiano solo a mondo finito), tranne quelle dentro l'area di una
missione (AREE: un poligono; serve per le foglie sparse di "Pulire la piazza" e "Lavare il selciato"), che vanno a quella missione.
TOCCHI = posti da toccare in più (i pozzi: nel disegno cambia solo il secchio, ma si tocca anche il pozzo).

Uso, dalla cartella del repo:
    python3 v2/tools/giardino.py [1|2|3] [--anteprima] [--scrivi]
Mondo 1 (Giardino delle stelle): legge v2/art/mondo1/griglie/stelle_prima.png e stelle_dopo.png, scrive in v2/art/mondo1/giardino/
stelle_prima.webp, stelle_dopo.webp e m01.png … m24.png (bianco con trasparenza, 512×768).
Mondo 2 (Borgo delle fontane): legge v2/art/mondo2/griglie/borgo_prima.png e borgo_dopo.png, scrive in v2/art/mondo2/borgo/.
Mondo 3 (Villaggio di mattoni): legge v2/art/mondo3/griglie/villaggio_prima.png e villaggio_dopo.png (1025×1535), scrive in
v2/art/mondo3/villaggio/. Qui le parti si dividono con i poligoni di POLI3 (vedi sotto).
Stampa spots, need, boxes e hits da mettere in art/mondoN.js (con --scrivi li mette da solo nel file).
Con --anteprima scrive anche /tmp/giardino_anteprima.png (le 24 maschere colorate e numerate).

Storia: fino al 30/11 il Borgo usava il metodo "oggetti" (ellissi per missione, ogni punto all'oggetto più vicino) perché il suo
"dopo" cambiava dappertutto; con le mappe nuove dell'1/12 non serve più (vedi la storia di git).
"""
import os, re, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ART = os.path.join(REPO, 'v2', 'art')
W, H = 512, 768

# missione k = (zona − 1) × 3 + c; c = 0: 3 pezzi del gradino G−2, 1: 2 del G−1, 2: 1 del G (l'obiettivo)
# Mondo 1, mappa dell'1/12 (stessi oggetti di prima, spostati un po'; le casette sull'albero ora sono 2)
SEMI1 = {
    # 1 L'ingresso
    0: [(474, 1131), (631, 1154), (799, 1178)],                                  # Le piantine nelle cassette (fino all'1/12 «Pulire il vialetto»)
    1: [(196, 1443), (815, 1443), (31, 1389)],                                    # Fiori al cancelletto (e il fiore sul bordo a sinistra)
    2: [(171, 1284)],                                                             # L'aiuola dell'ingresso
    # 2 Il vialetto
    3: [(375, 980), (447, 970), (516, 941)],                                      # Vasi lungo il vialetto
    4: [(752, 915), (715, 990), (983, 1011)],                                     # Piante alla panchina
    5: [(169, 1076), (80, 1120), (280, 1040)],                                    # La siepe bassa
    # 3 Le aiuole
    6: [(197, 772), (458, 805), (143, 942)],                                      # Le aiuole piccole
    7: [(68, 825), (65, 895)],                                                    # Il bordo delle aiuole
    8: [(315, 883)],                                                              # L'aiuola grande
    # 4 Il prato
    9: [(719, 509), (821, 502), (930, 507), (414, 696)],                          # Intorno al prato: i 3 cespuglietti sotto lo stagno e quello sul prato
    10: [(758, 670), (982, 754)],                                                 # Cespugli al dondolo
    11: [(635, 690), (610, 612), (630, 740)],                                     # L'alberello del prato (e il ciuffo sopra)
    # 5 Il frutteto
    12: [(235, 560), (321, 559), (410, 556)],                                     # La siepe del frutteto
    13: [(263, 455), (354, 454)],                                                 # Il filare di alberelli
    14: [(135, 470), (150, 520), (120, 545), (180, 495), (90, 500)],              # L'albero in fiore
    # 6 Lo stagno
    15: [(477, 380)],                                                             # Alberelli sulla riva
    16: [(583, 350), (583, 400), (780, 280), (780, 315), (760, 290), (800, 290)], # Alberi al ponticello: quello rosa e quello bianco
    17: [(905, 260), (905, 320), (905, 350), (860, 290), (950, 290), (838, 240)],  # Il grande albero dello stagno
    # 7 La casetta
    18: [(335, 185), (336, 225), (310, 195), (365, 195), (482, 205), (483, 250), (455, 215), (510, 215),
         (403, 245), (403, 285), (378, 250), (430, 250)],                         # Il viale in fiore: i 3 alberi
    19: [(117, 325)],                                                             # Grandi alberi per l'ombra
    20: [(395, 90), (395, 130), (400, 165), (360, 120), (435, 120)],              # La casetta sull'albero (quella a sinistra)
    # 8 La radura delle stelle
    21: [(460, 30), (460, 60), (660, 25), (665, 55)],                             # I grandi alberi della radura
    22: [(745, 90), (745, 130), (738, 165), (700, 120), (790, 120)],              # Casette per gli amici del bosco (quella a destra)
    23: [(565, 50), (565, 100), (565, 150), (510, 150), (630, 150), (520, 80), (610, 80)],   # L'albero delle stelle
}

# Mondo 2, mappa dell'1/12: dal basso (la porta) in alto (la piazza delle stelle), nei nomi di art/mondo2.js
SEMI2 = {
    # 1 La porta del borgo
    0: [(506, 1359), (312, 1431), (682, 1412)],                                   # Lavare il selciato: le 3 chiazze (e le foglie: AREE2)
    1: [(115, 1279), (214, 1312)],                                                # Annaffiare i vasi
    2: [(837, 1311)],                                                             # Riempire l'abbeveratoio
    # 2 Il lavatoio
    3: [(615, 952), (655, 955), (693, 955), (730, 955), (770, 952)],              # Sciacquare i panni
    4: [(650, 998), (745, 1000)],                                                 # Riempire le vasche
    5: [(915, 1023)],                                                             # L'orto del lavatoio
    # 3 La piazzetta
    6: [(300, 1004), (414, 963), (181, 1001), (210, 893), (195, 917), (178, 930), (143, 947), (142, 975),
        (410, 947), (408, 965), (377, 985), (425, 990)],                         # Pulire la piazza: le foglie (AREE2; alcune toccano fontana e aiuole)
    7: [(365, 915), (340, 915), (390, 915), (395, 925), (144, 1037), (160, 1012), (175, 1022)],   # Le aiuole della piazza
    8: [(258, 905), (258, 945), (205, 950), (310, 950), (228, 897), (288, 897), (215, 932), (300, 932), (258, 972), (258, 870)],   # La fontanella della piazza
    # 4 Il cortile
    9: [(696, 620), (802, 621), (903, 620)],                                      # I vasi sui balconi
    10: [(654, 737), (925, 745)],                                                 # Fontanelle sul muretto
    11: [(779, 791)],                                                             # Il laghetto del cortile
    # 5 Il mulino
    12: [(391, 535), (295, 625), (345, 650), (405, 672), (428, 705), (422, 738), (251, 835), (27, 826)],   # Il canale del mulino: cascata e canale
    13: [(223, 673), (315, 700), (290, 705), (340, 690), (365, 705)],             # Le vasche dei pesci
    14: [(126, 748)],                                                             # Il pozzo del mugnaio: il secchio
    # 6 Il chiostro
    15: [(703, 401), (875, 402), (794, 475)],                                     # Le aiuole d'acqua: le 3 vasche tonde con le ninfee
    16: [(636, 458), (972, 457)],                                                 # I pozzi del chiostro: i secchi
    17: [(787, 391)],                                                             # La vasca degli uccellini
    # 7 Il belvedere
    18: [(52, 323), (100, 297), (148, 283)],                                      # Le vasche del belvedere
    19: [(377, 325), (456, 285)],                                                 # I pozzi del sentiero: i secchi
    20: [(232, 301), (202, 259)],                                                 # La grande fontana
    # 8 La piazza delle stelle
    21: [(507, 169), (775, 170), (647, 203)],                                     # Le vasche delle stelle
    22: [(804, 85), (479, 81)],                                                   # Le fontane gemelle (il fumetto sulla prima: quella di destra)
    23: [(642, 84)],                                                              # La Fontana delle stelle
}
AREE2 = {
    0: [(30, 1338), (1000, 1338), (1015, 1525), (10, 1525)],                      # il selciato davanti alla porta
    6: [(0, 990), (25, 885), (120, 868), (210, 858), (330, 862), (440, 898), (472, 960), (466, 1050), (432, 1102), (200, 1112), (40, 1092)],   # la piazzetta
}
TOCCHI2 = {
    6: [(250, 1045, 150, 42)],                                                    # la piazzetta: il selciato in basso
    14: [(75, 690, 48, 62)],                                                      # il pozzo del mugnaio
    16: [(615, 410, 36, 50), (960, 415, 36, 50)],                                 # i 2 pozzi del chiostro
    19: [(345, 275, 36, 50), (435, 235, 36, 50)],                                 # i 2 pozzi del sentiero
}

# Mondo 3, mappa del 2/12 (1025×1535): il "prima" è il paesaggio vuoto (sentieri, ruscello, alberi, rocce), scelta finale dell'utente
# ("parti dalla mappa vuota, senza fondamenta"; la prova coi cantieri è griglie/villaggio_prima_cantieri.png), il "dopo" il villaggio costruito, quindi cambia tutto ciò che è
# costruito e alcune cose si toccano (mura, casa e torre; colonne e casette in cima). Qui ogni missione ha i suoi POLIGONI: i punti
# che cambiano dentro il poligono vanno a quella missione, nell'ordine della lista (chi viene prima si prende i punti contesi).
# I SEMI servono solo a dire qual è l'oggetto principale (dove va il fumetto).
R = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
POLI3 = [
    # 1 La fornace
    (1, [(478, 1298), (632, 1298), (632, 1375), (692, 1375), (692, 1450), (610, 1450), (610, 1412), (478, 1412)]),    # Il bancale dei mattoni (e il vaso accanto)
    (2, R(690, 1232, 942, 1432)),                                                                                    # La tettoia del deposito
    (0, [(30, 1095), (200, 1095), (200, 1198), (335, 1184), (462, 1258), (462, 1390), (420, 1392), (420, 1448), (180, 1448), (30, 1432)]),   # La fornace (col fumo e i due vasi)
    # 2 L'orto
    (5, [(518, 1136), (558, 1136), (558, 1148), (625, 1148), (625, 1136), (660, 1136), (660, 1222), (518, 1222)]),   # L'ingresso dell'orto: i due pilastri e il cancelletto (prima delle aiuole: i pilastri stanno davanti a quella di mezzo)
    (3, [(342, 1074), (494, 1074), (494, 1152), (292, 1152), (292, 1125)]), (3, R(498, 1074, 668, 1150)),
    (3, [(688, 1074), (852, 1074), (876, 1120), (876, 1152), (688, 1152)]),                                          # I bordi delle aiuole: le 3 aiuole (senza i pali del recinto accanto)
    (4, [(245, 1085), (350, 1032), (600, 1028), (830, 1032), (925, 1085), (930, 1160), (890, 1215), (660, 1226), (520, 1226), (300, 1215), (250, 1160)]),   # Il recinto dell'orto
    # 3 Il ruscello
    (8, [(170, 875), (270, 845), (315, 850), (440, 885), (440, 958), (425, 960), (425, 975), (420, 1000), (385, 1015), (335, 1012), (330, 985), (200, 985), (190, 955), (172, 950)]),   # Il ponticello
    (6, [(425, 960), (440, 958), (440, 880), (1025, 825), (1025, 930), (960, 935), (900, 975), (600, 1005), (455, 1002), (425, 997)]),   # Gli argini del ruscello: il tratto lungo, a destra del ponte
    (7, [(0, 930), (170, 935), (172, 952), (190, 957), (200, 987), (330, 987), (335, 1014), (345, 1030), (100, 1100), (0, 1060)]),      # Gli argini della curva: a sinistra del ponte
    # 4 La casetta e 5 Il forno del pane. Regola dell'utente (2/12): "non puoi dividermi le case, ogni costruzione deve essere fine a se stessa":
    # la casetta è una missione sola, col tetto e col portico (prima era divisa in pareti, tetto e portico); le 3 aiuole rotonde vanno una per missione
    (9, R(275, 552, 392, 656)),                                                                                      # L'aiuola di lavanda
    (10, R(640, 670, 888, 845)),                                                                                     # Il pergolato
    (11, [(8, 704), (92, 621), (146, 625), (146, 576), (200, 576), (200, 629), (234, 629), (294, 674), (300, 668), (380, 706), (380, 822), (262, 838), (262, 875), (0, 875), (0, 704)]),   # La casetta, intera: tetto, pareti e portico
    (12, R(405, 555, 530, 656)),                                                                                     # L'aiuola delle ortensie
    (13, R(540, 548, 660, 656)),                                                                                     # L'aiuola dei girasoli
    (14, R(655, 462, 1012, 670)),                                                                                    # Il forno a legna
    # 6 Il mercato
    (15, R(322, 330, 502, 490)), (15, R(502, 326, 648, 448)), (15, R(648, 328, 792, 458)),                           # Le botteghe: le 3 bancarelle (e i vasi vicini)
    (17, R(792, 312, 1005, 476)),                                                                                    # Il portone del mercato
    (16, R(55, 300, 322, 490)),                                                                                      # I portici
    # 8 La porta delle stelle
    (21, R(385, 126, 502, 190)), (21, R(512, 118, 690, 190)), (21, R(696, 126, 814, 190)),                           # Le aiuole delle stelle
    (23, R(476, 0, 757, 118)),                                                                                       # Il Cancello delle stelle, con le colonne e i muretti ai lati (prima delle case: le colonne stanno davanti)
    (22, [(360, 26), (476, 26), (476, 122), (400, 122), (385, 100), (360, 95)]), (22, [(757, 26), (850, 26), (850, 95), (820, 100), (805, 122), (757, 122)]),   # Le case nuove
    # 7 Le mura
    (19, [(210, 208), (270, 160), (282, 136), (384, 138), (478, 204), (478, 336), (250, 336), (228, 320), (222, 215)]),   # La casa del sindaco
    (20, [(852, 84), (1005, 84), (1005, 320), (866, 320), (866, 160), (852, 150)]),                                  # La torre
    (18, R(60, 80, 880, 322)),                                                                                       # Le mura del villaggio: tutto il resto
]
SEMI3 = {0: [(250, 1340)], 1: [(555, 1355)], 2: [(815, 1335)], 3: [(395, 1110), (582, 1110), (780, 1110)], 4: [(600, 1045)], 5: [(590, 1180)],
         6: [(700, 885)], 7: [(90, 990)], 8: [(280, 915)], 9: [(333, 625)], 10: [(760, 740)], 11: [(120, 790)],
         12: [(468, 625)], 13: [(600, 625)], 14: [(840, 580)], 15: [(430, 400), (575, 390), (720, 395)], 16: [(180, 385)], 17: [(890, 395)],
         18: [(570, 255)], 19: [(350, 240)], 20: [(925, 200)], 21: [(600, 155), (440, 158), (755, 158)], 22: [(430, 85), (795, 85)], 23: [(612, 60)]}

MONDI = {
    1: dict(cart='mondo1', prima='stelle_prima.png', dopo='stelle_dopo.png', out='giardino', nome='stelle', semi=SEMI1, aree={}, tocchi={}),
    2: dict(cart='mondo2', prima='borgo_prima.png', dopo='borgo_dopo.png', out='borgo', nome='borgo', semi=SEMI2, aree=AREE2, tocchi=TOCCHI2),
    3: dict(cart='mondo3', prima='villaggio_prima.png', dopo='villaggio_dopo.png', out='villaggio', nome='villaggio', semi=SEMI3, aree={}, tocchi={}, poli=POLI3, soglia=110),
}
RMIN = 30          # un posto da toccare non è mai più piccolo di così (raggio, in pixel del disegno)


def confronto(M):
    src = os.path.join(ART, M['cart'], 'griglie'); out = os.path.join(ART, M['cart'], M['out']); semi, aree, tocchi = M['semi'], M['aree'], M['tocchi']
    prima = Image.open(os.path.join(src, M['prima'])).convert('RGB'); dopo = Image.open(os.path.join(src, M['dopo'])).convert('RGB')
    a, b = np.asarray(prima).astype(float), np.asarray(dopo).astype(float)
    d = nd.gaussian_filter(np.abs(a - b).sum(2), 3)
    m = d > M.get('soglia', 70)
    m = nd.binary_opening(m, iterations=2); m = nd.binary_closing(m, iterations=6); m = nd.binary_fill_holes(m)
    lab, n = nd.label(m)
    sizes = nd.sum(m, lab, range(1, n + 1))
    # un punto appena fuori dalla sua parte si sposta sul pixel più vicino che cambia (al massimo 15 px), altrimenti si segnala
    near = nd.distance_transform_edt(~m, return_indices=True)
    seeds = []
    for k, pts in semi.items():
        for x, y in pts:
            if not m[y, x]:
                if near[0][y, x] <= 15: y, x = int(near[1][0][y, x]), int(near[1][1][y, x])
                else: print(f'ATTENZIONE: missione {k + 1}, il punto ({x}, {y}) non è su una parte che cambia')
            seeds.append((k, x, y))
    area = np.full(m.shape, -1, int)                               # poligoni delle missioni "a zona"
    for k, poly in aree.items():
        im = Image.new('L', (m.shape[1], m.shape[0]), 0); ImageDraw.Draw(im).polygon(poly, fill=255); area[np.asarray(im) > 0] = k
    owner = np.full(m.shape, -1, int)
    core = np.zeros((24,) + m.shape, bool)                       # parti con dentro un punto: il posto da toccare
    for k, poly in M.get('poli', []):                              # poligoni delle missioni, in ordine: i punti che cambiano dentro il poligono
        im = Image.new('L', (m.shape[1], m.shape[0]), 0); ImageDraw.Draw(im).polygon(poly, fill=255)
        dentro = np.asarray(im) > 0; sel = dentro & m & (owner < 0)
        sel = nd.binary_fill_holes(nd.binary_closing(sel, iterations=5)) & dentro & (owner < 0)      # un oggetto resta intero anche dove somiglia al prato (fiori, foglie)
        owner[sel] = k; core[k] |= sel
    lost = []
    for c in range(1, n + 1):
        reg = (lab == c) & (owner < 0)
        if not reg.any(): continue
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
        else:                                                      # senza punti: solo se sta nell'area di una missione
            cy, cx = nd.center_of_mass(reg); k = area[int(cy), int(cx)]
            if k >= 0: owner[reg] = k
            elif reg.sum() >= 300: lost.append((int(cx), int(cy), int(reg.sum())))
    if lost:
        print('parti che cambiano senza missione (restano del "prima" fino a mondo finito):', lost)
    os.makedirs(out, exist_ok=True)
    prima.save(os.path.join(out, M['nome'] + '_prima.webp'), quality=84, method=6)
    dopo.save(os.path.join(out, M['nome'] + '_dopo.webp'), quality=84, method=6)
    spots, need, boxes, hits, miss = [], [], [], [], []
    for k in range(24):
        mk = owner == k
        if not mk.any():
            miss.append(k); spots.append([0, 0, 1, 1]); need.append([0, 0]); boxes.append([0, 0, 1, 1]); hits.append([]); continue
        mk = nd.binary_dilation(mk, iterations=6) & ~((owner >= 0) & (owner != k))     # mai sopra la parte di un'altra missione
        alpha = np.clip(nd.gaussian_filter(mk.astype(float), 4) * 1.6, 0, 1)
        im = Image.fromarray((alpha * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
        rgba = Image.new('RGBA', (W, H), (255, 255, 255, 0)); rgba.putalpha(im)
        rgba.save(os.path.join(out, f'm{k + 1:02d}.png'), optimize=True)
        ys, xs = np.nonzero(mk); boxes.append([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
        cm = core[k] if core[k].any() else mk
        ys, xs = np.nonzero(cm)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        spots.append([int((x0 + x1) // 2), int((y0 + y1) // 2), int((x1 - x0) // 2), int((y1 - y0) // 2)])
        ol, on = nd.label(cm); hk = []; main = None                 # un posto da toccare per ogni oggetto della missione
        x0s, y0s = next((x, y) for kk, x, y in seeds if kk == k)
        big = max(1, max((ol[sl] == j).sum() for j, sl in enumerate(nd.find_objects(ol), 1)))
        for j, sl in enumerate(nd.find_objects(ol), 1):
            px = (ol[sl] == j).sum()
            if px < 250 and px < big and ol[y0s, x0s] != j: continue                   # briciole di una parte divisa
            h = [(sl[1].start + sl[1].stop) // 2, (sl[0].start + sl[0].stop) // 2, max(RMIN, (sl[1].stop - sl[1].start) // 2), max(RMIN, (sl[0].stop - sl[0].start) // 2)]
            if ol[y0s, x0s] == j: main = h
            hk.append(h)
        hk += [list(t) for t in tocchi.get(k, [])]
        hk.sort(key=lambda h: (h[1], h[0])); hits.append(hk)
        bx, by, brx, bry = main or hk[0]                            # il fumetto sopra l'oggetto del primo punto
        need.append([int(bx), int(by - bry * .4)])
    if miss:
        print('ATTENZIONE: missioni senza parti che cambiano:', [k + 1 for k in miss])
    return dopo, owner, spots, need, boxes, hits


def scrivi(M, dati):
    """Mette spots, need, boxes e hits nel catalogo del mondo (art/mondoN.js), al posto di quelli che ci sono."""
    p = os.path.join(ART, M['cart'] + '.js'); s = open(p, encoding='utf-8').read()
    for nome, v in dati.items():
        s, n = re.subn(r'\b' + nome + r': \[\[[\d,\[\]]*\]\]', lambda _: nome + ': ' + json.dumps(v).replace(' ', ''), s, count=1)   # numeri, virgole e quadre, senza spazi
        if n != 1: sys.exit(f'{p}: non trovo «{nome}: [[…]]»')
    open(p, 'w', encoding='utf-8').write(s); print('scritto', p)


def main():
    w = next((int(x) for x in sys.argv[1:] if x in ('1', '2', '3')), 1); M = MONDI[w]
    dopo, owner, spots, need, boxes, hits = confronto(M)
    dati = dict(spots=spots, need=need, boxes=boxes, hits=hits)
    for nome, v in dati.items(): print(nome + ':', json.dumps(v).replace(' ', ''))
    if '--scrivi' in sys.argv: scrivi(M, dati)
    if '--anteprima' in sys.argv:
        rng = np.random.RandomState(3); col = (rng.rand(24, 3) * 200 + 55).astype(np.uint8)
        ov = np.asarray(dopo).copy()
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
