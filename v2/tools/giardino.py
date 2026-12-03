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
Mondo 3 (Villaggio di mattoni): legge v2/art/mondo3/griglie/villaggio_prima.png e villaggio_dopo.png (1024×1536), scrive in
v2/art/mondo3/villaggio/. Qui le parti si
dividono con i poligoni di POLI3 (vedi sotto).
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

# Mondo 3, mappa del 2/12 sera (1024×1536), rifatta da capo col metodo del Giardino: prima la mappa FINALE (24 costruzioni di mattoni,
# 3 per sezione, staccate: nessuna copre un pezzo di un'altra), poi il "prima" fatto TOGLIENDO le costruzioni (prato al loro posto,
# niente fondamenta). La mappa di prima (orto, mura, case divise) è in griglie/villaggio_prima_v2.png e villaggio_dopo_v2.png.
# Ogni missione è UNA costruzione intera ("ogni costruzione deve essere fine a se stessa"): un poligono per costruzione. I punti che
# cambiano dentro il poligono vanno a quella missione, nell'ordine della lista: dove due costruzioni si toccano viene prima quella
# davanti (più in basso nel disegno), che compare anche prima nel gioco, così chi sta dietro non resta mai con un buco.
# Con le prime maschere (rettangoli) i pezzi delle costruzioni vicine finivano nella missione sbagliata (l'utente, viste le tappe: "si
# vede un pezzo di una costruzione dietro", "mi hai tagliato il camino"): ora i poligoni servono solo a dire dov'è il cuore di ogni
# costruzione e la sagoma esatta la trova sagome() (vedi sotto). I SEMI non servono più per il mondo 3.
R = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
POLI3 = [
    # 1 La fornace
    (2, [(592, 1312), (792, 1312), (792, 1229), (872, 1229), (872, 1338), (908, 1378), (908, 1508), (592, 1508)]),   # La fornace (col camino, davanti al fienile)
    (0, R(75, 1362, 250, 1482)),                                                                                     # Il bancale dei mattoni
    (1, R(226, 1295, 572, 1508)),                                                                                    # Il deposito
    # 2 La fattoria
    (3, R(143, 1118, 332, 1272)),                                                                                    # Il pollaio
    (4, R(366, 1048, 484, 1274)),                                                                                    # La colombaia (davanti al ponticello)
    (5, R(496, 1094, 864, 1276)),                                                                                    # Il fienile
    # 3 Il ruscello
    (8, R(686, 922, 914, 1092)),                                                                                     # Il mulino ad acqua (davanti alla casetta)
    (6, R(62, 960, 214, 1074)),                                                                                      # La panchina
    (7, R(276, 898, 550, 1102)),                                                                                     # Il ponticello
    # 4 La casetta
    (9, R(118, 745, 252, 918)),                                                                                      # Il barbecue
    (10, R(303, 758, 550, 912)),                                                                                     # Il capanno degli attrezzi
    (11, R(610, 718, 934, 936)),                                                                                     # La casetta
    # 5 Il forno del pane
    (14, R(573, 546, 924, 744)),                                                                                     # Il forno a legna (davanti alla loggia)
    (12, R(136, 582, 324, 750)),                                                                                     # Il banco del pane
    (13, R(353, 562, 564, 750)),                                                                                     # Il granaio
    # 6 Il mercato
    (15, R(76, 418, 304, 570)),                                                                                      # La bottega (col vaso accanto)
    (16, R(286, 424, 594, 562)),                                                                                     # I portici
    (17, R(620, 360, 944, 574)),                                                                                     # La loggia del mercato (davanti alla torre)
    # 7 Le mura
    (18, R(183, 252, 300, 400)),                                                                                     # La garitta
    (19, R(298, 208, 564, 404)),                                                                                     # La casa del sindaco
    (20, R(610, 228, 750, 404)),                                                                                     # La torre
    # 8 La porta delle stelle
    (21, R(158, 75, 262, 230)),                                                                                      # La lanterna delle stelle
    (22, R(262, 38, 452, 214)),                                                                                      # L'osservatorio
    (23, R(500, 0, 870, 210)),                                                                                       # Il Cancello delle stelle
]
# Pezzi che sono sicuramente di una costruzione (misurati a mano sul disegno finale, zoom con griglia di 10 px), dove da sola la sagoma
# sbagliava: colori uguali alla costruzione accanto (il cappello di pietra del camino della fornace tocca la base di pietra del fienile:
# "mi hai tagliato il camino"), sfere dorate in cima ai tetti (sembrano fiori gialli), porte e cupole che toccano il prato, il vaso con la
# pianta della bottega, l'interno illuminato e i cesti della loggia. Si prendono solo i punti che cambiano fra prima e dopo.
TUTTO = lambda poly: ('tutto', poly)                                   # anche i punti che non cambiano (colore uguale al sentiero dietro)
FORZA3 = {
    2: [R(795, 1230, 868, 1250)],                                                    # il cappello del camino della fornace
    4: [R(413, 1050, 439, 1080)],                                                    # la sfera in cima alla colombaia
    5: [R(768, 1236, 793, 1262)],                                                    # la base del fienile e la sua ombra, accanto al camino ("la base del fienile ha un buco")
    7: [R(525, 935, 550, 962),                                                       # il ponticello: dove scende sul sentiero a destra
        [(398, 1046), (402, 1028), (415, 1010), (440, 1000), (470, 998), (495, 1008), (506, 1024), (510, 1038), (470, 1042), (430, 1044)]],   # e l'ombra sull'acqua sotto l'arco
    9: [TUTTO(R(158, 750, 220, 766))],                                               # il cappello del camino del barbecue, rosa come il sentiero ("tagliato lungo la strada")
    10: [R(356, 818, 424, 900)],                                                     # la porta del capanno
    11: [R(810, 780, 872, 914), R(840, 724, 866, 740)],                              # l'edera sull'angolo della casetta e l'angolo del colmo
    13: [R(495, 690, 530, 746)],                                                     # la scala di legno del granaio (gialla come i fiori)
    15: [R(255, 500, 300, 558), R(300, 514, 304, 546)],                                                     # il vaso con la pianta accanto alla bottega
    17: [[(726, 404), (748, 383), (753, 383), (753, 440), (733, 440), (733, 410), (726, 409)],   # il lato sinistro del campanile ("manca un pezzo di muro della campana")
         R(648, 475, 712, 552), R(730, 475, 788, 552), R(808, 475, 868, 552),        # dentro gli archi della loggia (luce e cesti)
         R(640, 540, 700, 570), R(700, 540, 729, 557), R(733, 540, 790, 546), R(788, 540, 830, 557), R(830, 540, 930, 572)],   # la base della loggia, attorno alla cupola e al camino del forno
    14: [R(734, 552, 788, 568)],                                                     # il camino in cima alla cupola del forno (dopo la loggia: vince lui)
    18: [R(232, 250, 252, 272)],                                                     # la sfera in cima alla garitta
    19: [TUTTO([(418, 233), (419, 225), (424, 220), (431, 219), (436, 222), (439, 228), (439, 233)])],   # la punta del tetto della casa del sindaco
    20: [[(612, 393), (737, 393), (728, 402), (612, 402)]],                          # la base di pietra della torre (accanto ai fiori bianchi), fino al campanile della loggia che le sta davanti
    21: [R(199, 80, 226, 104)],                                                      # la sfera in cima alla lanterna
    22: [[(285, 117), (288, 88), (303, 62), (330, 48), (360, 44), (392, 50), (412, 68), (424, 95), (427, 117)],   # la cupola dell'osservatorio
         R(395, 44, 447, 100), R(368, 150, 418, 207), [(276, 190), (283, 186), (300, 184), (300, 208), (290, 206), (280, 202), (276, 199)]],   # il cannocchiale, la porta e l'angolo sinistro della base (solo la pietra)
    23: [R(548, 0, 575, 26), R(793, 0, 820, 26)],                                    # le sfere in cima alle torri del Cancello
}
# Pezzi che non sono di nessuna costruzione anche se le stanno vicino (misurati a mano): i fiori rosa fra la bottega e i portici
# ("sulla destra ci sono alcune chiazze di fiori fantasma")
ESCLUDI3 = [R(282, 468, 304, 499),                                     # i fiori rosa fra la bottega e i portici
            R(262, 118, 279, 188)]                                      # il cespuglio scuro a sinistra dell'osservatorio
SEMI3 = {0: [(160, 1435)], 1: [(400, 1420)], 2: [(750, 1430)], 3: [(240, 1200)], 4: [(425, 1170)], 5: [(680, 1200)],
         6: [(140, 1020)], 7: [(400, 1000)], 8: [(780, 1020)], 9: [(185, 850)], 10: [(425, 845)], 11: [(770, 840)],
         12: [(230, 680)], 13: [(460, 660)], 14: [(750, 660)], 15: [(180, 500)], 16: [(440, 500)], 17: [(780, 480)],
         18: [(240, 340)], 19: [(430, 320)], 20: [(680, 330)], 21: [(210, 165)], 22: [(360, 140)], 23: [(685, 120)]}

# Mondo 4, il Porto di legno (3/12; disegni dell'utente: griglie/porto_dopo.png la mappa finale, porto_prima.png fatta togliendo le 24
# costruzioni con lo strumento di modifica, allineata al pixel). Stesso metodo «sagome» del Villaggio, con due differenze: le costruzioni
# sono di legno ma anche colorate (cabine, faro a strisce, vele, tendine), quindi il cuore è tutto quello che cambia tranne acqua e
# verde; e c'è il mare, che il disegno ritoccato ha ridisegnato con onde un po' diverse: l'acqua che resta acqua è sfondo, come il prato.
# Missioni (in ordine): 1 cassette del pesce, 2 piattaforma di assi, 3 pontile · 4 catasta di assi, 5 banco del falegname, 6 cantiere ·
# 7 barchetta, 8 stendino delle reti, 9 casetta dei pescatori · 10 botti, 11 banchi del pesce, 12 tettoia del mercato · 13 cabine,
# 14 chiosco, 15 palafitta · 16 panche, 17 pergolato, 18 locanda · 19 scaletta, 20 torretta, 21 faro · 22 campana, 23 casa del capitano,
# 24 veliero. Davanti prima (più in basso nel disegno), come nel Villaggio: la prua della barchetta copre il palo dello stendino, quindi
# la barchetta viene prima (scambiate rispetto alla lista approvata, dove lo stendino era primo).
# Pontile, palafitta e veliero stanno nell'acqua: si portano dietro gli anelli d'onda e i riflessi lì attorno (in_acqua), col bordo morbido.
POLI4 = [
    (2, R(415, 1285, 795, 1536)),                                                    # Il pontile (con la fine della passerella che ci arriva)
    (1, [(198, 1382), (252, 1364), (406, 1318), (406, 1450), (198, 1450)]),          # La piattaforma di assi sulla sabbia: comincia sotto il bordo basso delle cassette
    (0, [(35, 1255), (248, 1255), (248, 1358), (200, 1378), (130, 1410), (35, 1410)]),   # Le cassette del pesce, fino al fianco destro della cassa dietro (x 240).
    # 3/12, l'utente: "la cassetta del pesce ha la base tagliata" (il fianco destro stava anche nel riquadro della piattaforma e andava a lei),
    # poi "hai peggiorato la situazione" (il riquadro chiuso a x 215 tagliava via il fianco): ora i due poligoni non hanno zone in comune.
    (4, R(570, 1083, 745, 1234)),                                                    # Il banco del falegname
    (3, R(403, 1118, 576, 1232)),                                                    # La catasta di assi
    (5, R(735, 998, 1018, 1232)),                                                    # Il cantiere delle barche
    (6, R(158, 992, 304, 1112)),                                                     # La barchetta a riva (davanti al palo dello stendino)
    (7, R(33, 920, 202, 1100)),                                                      # Lo stendino delle reti
    (8, R(286, 915, 497, 1104)),                                                     # La casetta dei pescatori
    (10, R(590, 843, 796, 955)),                                                     # I banchi del pesce
    (9, R(468, 820, 596, 938)),                                                      # Le botti
    (11, R(786, 810, 1006, 978)),                                                    # La tettoia del mercato
    (14, R(16, 615, 236, 828)),                                                      # La palafitta
    (12, R(282, 638, 527, 792)),                                                     # Le cabine
    (13, R(528, 615, 670, 790)),                                                     # Il chiosco dei gelati
    (15, R(476, 488, 612, 610)),                                                     # Le panche
    (16, R(576, 443, 746, 602)),                                                     # Il pergolato
    (17, [(770, 350), (1008, 350), (1008, 624), (770, 624), (770, 500), (740, 500), (740, 428), (770, 428)]),   # La locanda (con l'insegna)
    (18, R(96, 320, 273, 508)),                                                      # La scaletta
    (19, R(262, 290, 389, 500)),                                                     # La torretta di guardia
    (20, R(388, 238, 521, 494)),                                                     # Il faro
    (21, R(490, 76, 644, 268)),                                                      # La campana (con la fine della passerella sotto)
    (22, R(643, 12, 996, 292)),                                                      # La casa del capitano
    (23, R(16, 0, 400, 272)),                                                        # Il Veliero delle stelle (il molo davanti resta)
]
FORZA4 = {
    6: [R(186, 1050, 200, 1062)],                                                    # la prua della barchetta davanti al palo dello stendino (seme: il confine lo trova la sagoma)
    16: [R(593, 476, 612, 545), R(583, 478, 593, 512)],                              # le foglie del rampicante a sinistra del pergolato
}

MONDI = {
    1: dict(cart='mondo1', prima='stelle_prima.png', dopo='stelle_dopo.png', out='giardino', nome='stelle', semi=SEMI1, aree={}, tocchi={}),
    2: dict(cart='mondo2', prima='borgo_prima.png', dopo='borgo_dopo.png', out='borgo', nome='borgo', semi=SEMI2, aree=AREE2, tocchi=TOCCHI2),
    3: dict(cart='mondo3', prima='villaggio_prima.png', dopo='villaggio_dopo.png', out='villaggio', nome='villaggio', semi=SEMI3, aree={}, tocchi={}, poli=POLI3, forza=FORZA3, escludi=ESCLUDI3, sagome=True),
    4: dict(cart='mondo4', prima='porto_prima.png', dopo='porto_dopo.png', out='porto', nome='porto', semi={}, aree={}, tocchi={}, poli=POLI4, forza=FORZA4, escludi=[], sagome=True,
            colori=True, acqua=True, verdi_ok={12, 16}, in_acqua={2, 14, 23}),   # verdi_ok: la cabina verde acqua, il rampicante del pergolato
}
EXTRA = {}         # mondo 4: per missione, l'acqua mossa attorno (maschera morbida, vedi sagome())
RMIN = 30          # un posto da toccare non è mai più piccolo di così (raggio, in pixel del disegno)


def sagome(M, a, b):
    """Metodo "sagome" (mondo 3, 2/12 sera; l'utente, viste le tappe: "le sovrapposizioni devono essere precise perfette al millimetro,
    non fare un ovale, segui proprio tutta la maschera dell'oggetto"): ogni costruzione è la sua sagoma esatta nel disegno finale.
    Si parte dal cuore di ogni costruzione (mattoni e tegole che nel "prima" non c'erano, dentro il suo poligono di POLI3 e fuori dai
    poligoni delle altre), dal prato che non cambia e dalle piante che cambiano fuori dalle costruzioni (il disegno ritoccato ha
    ridisegnato qualche cespuglio: quelli non sono di nessuna missione, cambiano solo a mondo finito); da lì si allarga (watershed)
    fermandosi sui bordi del disegno finale: il confine fra due costruzioni che si toccano cade sul loro contorno vero, e così quello con
    il prato e con le piante. Niente allargamenti né sfumature larghe."""
    from skimage.segmentation import watershed
    from skimage.filters import sobel
    from skimage.color import rgb2hsv
    from skimage.morphology import convex_hull_image
    h, w = a.shape[:2]
    d = nd.gaussian_filter(np.abs(a - b).sum(2), 1.2)
    hsv = rgb2hsv(b / 255.); H, S, V = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
    brick = (((H <= 42) | (H >= 352)) & (S > .3) & (V > .28)) | ((H <= 45) & (S > .15) & (V > .5))   # mattoni, tegole, legno, pietra chiara
    polys = {}
    for k, poly in M['poli']:
        im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).polygon(poly, fill=255); polys[k] = polys.get(k, np.zeros((h, w), bool)) | (np.asarray(im) > 0)
    cnt = sum(p.astype(int) for p in polys.values())
    mark = np.zeros((h, w), int); hulls = np.zeros((h, w), bool)
    PRATO, PIANTE = 25, 26
    hsv_a = rgb2hsv(a / 255.); acqua = lambda h, s_, v: (h * 360 >= 165) & (h * 360 <= 215) & (s_ > .25) & (v > .35)
    if M.get('colori'): brick = ~acqua(H / 360, S, V) & ~((H >= 65) & (H <= 165) & (S > .25))   # legno e colori (cabine, faro, vele): tutto tranne acqua e verde
    for k, pm in polys.items():
        core = nd.binary_erosion((d > 110) & pm & (cnt == 1) & brick, iterations=2)
        lab, n = nd.label(core); sz = nd.sum(core, lab, range(1, n + 1))
        core &= np.isin(lab, [i + 1 for i, v in enumerate(sz) if v >= 40])   # niente briciole
        mark[core] = k + 1
    forzati = np.full((h, w), -1, int)
    for k, lst in M.get('forza', {}).items():                          # i pezzi misurati a mano vincono sui cuori delle costruzioni vicine
        for poly in lst:
            tutto = isinstance(poly, tuple) and poly[0] == 'tutto'; poly = poly[1] if tutto else poly
            im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).polygon(poly, fill=255); sel = (np.asarray(im) > 0) & ((d > 50) | tutto)
            mark[sel] = k + 1; forzati[sel] = k
    for k in polys: hulls |= convex_hull_image(mark == k + 1)          # dentro la costruzione (porte, persiane, edera) le piante non si segnano
    for poly in M.get('escludi', []):                                   # pezzi di prato o di piante misurati a mano: non sono di nessuno
        im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).polygon(poly, fill=255); mark[np.asarray(im) > 0] = PIANTE
    mark[nd.binary_erosion(d < 28, iterations=2) & (mark == 0)] = PRATO        # prato (o sfondo) che non cambia
    if M.get('acqua'):                                                  # acqua prima e dopo (onde ridisegnate): sfondo anche se cambia
        aq = acqua(hsv_a[..., 0], hsv_a[..., 1], hsv_a[..., 2]) & acqua(H / 360, S, V)
        mark[nd.binary_erosion(aq, iterations=2) & (mark == 0)] = PRATO
    def piccoli(m, mx):                                                 # solo le macchie piccole (fiori), non la cupola bianca o i vetri accesi
        lab, n = nd.label(m); sz = nd.sum(m, lab, range(1, n + 1)); return np.isin(lab, [i + 1 for i, v in enumerate(sz) if v < mx])
    verde = (H >= 65) & (H <= 170) & (S > .25); rosa = (H >= 270) & (H <= 350) & (S > .2)
    bianco = piccoli((S < .18) & (V > .8), 1500); giallo = piccoli((H > 42) & (H < 65) & (S > .4) & (V > .7), 600)
    veg = (d > 45) & (verde | rosa | bianco | giallo) & ~nd.binary_dilation(hulls, iterations=5)   # foglie e fiori: un cespuglio va tutto intero da una parte (non i colmi chiari dei tetti, appena fuori dal guscio)
    mark[nd.binary_erosion(veg, iterations=1) & (mark == 0)] = PIANTE        # piante ridisegnate fuori dalle costruzioni
    g = np.max([sobel(b[..., c] / 255.) for c in range(3)], axis=0)
    lab = watershed(nd.gaussian_filter(g, .8), mark)
    owner = np.full((h, w), -1, int)
    for k in polys:
        mk = lab == k + 1
        cl, n = nd.label(mk)                                            # solo i pezzi attaccati al cuore della costruzione
        keep = np.unique(cl[(mark == k + 1) & mk]); mk = np.isin(cl, keep[keep > 0])
        holes = nd.binary_fill_holes(mk) & ~mk; hl, hn = nd.label(holes)  # buchi: porte, persiane… sì; archi aperti sul prato no
        if hn:
            sz = nd.sum(holes, hl, range(1, hn + 1)); dm = nd.mean(d, hl, range(1, hn + 1))
            mk |= np.isin(hl, [i + 1 for i in range(hn) if sz[i] < 300 or dm[i] > 60])
        owner[mk & (owner < 0)] = k
    ombre = np.zeros((h, w), bool)
    # Ombra sotto le costruzioni alzate (pollaio, granaio sulle gambe): scura, nella metà bassa della costruzione, dentro il suo guscio
    for k in polys:
        mk = owner == k; ys = np.nonzero(mk)[0]
        if not len(ys): continue
        sotto = np.zeros_like(mk); sotto[int(ys.min() + (ys.max() - ys.min()) * .6):] = True
        col = (mk & sotto).any(axis=0)[None, :]                       # colonne dove la costruzione arriva nella metà bassa (non sotto un tetto che sporge)
        fra = np.maximum.accumulate(mk, axis=1) & np.maximum.accumulate(mk[:, ::-1], axis=1)[:, ::-1]   # fra due pezzi della costruzione nella stessa riga (fra le gambe)
        add = convex_hull_image(mk) & sotto & col & fra & (owner < 0) & (d > 50) & (V < .55)
        owner[add] = k; ombre[add] = True
    # Bordi chiari (colmi dei tetti, basi di pietra) del colore del sentiero o del prato dietro: il watershed a volte li dà al prato
    # ("si vede tagliato il colmo"). Si attaccano alla costruzione accanto i punti color mattone/pietra che cambiano, dentro il suo
    # poligono, un giro di pixel alla volta (mai le piante).
    cand = (owner < 0) & (d > 60) & (((((H <= 45) | (H >= 352)) & (S > .2) & (V > .3)) | (((H <= 45) | (H >= 340)) & (S > .06) & (V > .6))) & (lab != PIANTE)
                                     | (((H <= 35) | (H >= 355)) & (S > .4) & (V > .4)))    # rosso mattone e tegola: mai una pianta
    zona = {k: nd.binary_dilation(pm, iterations=20) for k, pm in polys.items()}   # il poligono, largo: i colmi possono sporgere
    for _ in range(8):
        for k in polys:
            g = nd.binary_dilation(owner == k) & cand & zona[k]
            owner[g] = k; cand &= ~g
    # Foglie verdi sul bordo della sagoma, attaccate al prato: sono il cespuglio dietro, non la costruzione (l'utente: "hanno dietro un
    # pezzo vecchio di cespuglio, rimuovilo"). Restano le cose verdi dentro la costruzione (persiane, porte) e i pezzi misurati a mano.
    verde = (H >= 65) & (H <= 170) & (S > .2)
    for k in polys:
        if k in M.get('verdi_ok', ()): continue
        g = (owner == k) & verde & (forzati != k) & ~ombre
        gl, gn = nd.label(g)
        if not gn: continue
        fuori = nd.binary_dilation(owner != k)
        tocca = np.unique(gl[fuori & g]); owner[np.isin(gl, tocca[tocca > 0])] = -1
    # Costruzioni nell'acqua (mondo 4): anelli d'onda, schiuma e riflessi attorno ai pali, dove nel "prima" c'era acqua. Non entrano in
    # owner (le sagome restano esatte): vanno nella maschera col bordo morbido (EXTRA, usato da confronto_sagome).
    EXTRA.clear()
    for k in M.get('in_acqua', ()):
        if k not in polys: continue
        EXTRA[k] = nd.binary_dilation(owner == k, iterations=14) & polys[k] & (owner < 0) & acqua(hsv_a[..., 0], hsv_a[..., 1], hsv_a[..., 2]) & (d > 35)
    # Briciole staccate dal corpo della costruzione (puntini di ombra o d'acqua rimasti soli): via, tranne i pezzi misurati a mano
    for k in polys:
        cl, n = nd.label(owner == k, structure=np.ones((3, 3)))
        if n < 2: continue
        sz = nd.sum(np.ones_like(cl), cl, range(1, n + 1))
        for i in range(n):
            if sz[i] < 150 and not (forzati[cl == i + 1] == k).any(): owner[cl == i + 1] = -1
    return owner


def confronto(M):
    src = os.path.join(ART, M['cart'], 'griglie'); out = os.path.join(ART, M['cart'], M['out']); semi, aree, tocchi = M['semi'], M['aree'], M['tocchi']
    prima = Image.open(os.path.join(src, M['prima'])).convert('RGB'); dopo = Image.open(os.path.join(src, M['dopo'])).convert('RGB')
    a, b = np.asarray(prima).astype(float), np.asarray(dopo).astype(float)
    if M.get('sagome'): return confronto_sagome(M, prima, dopo, a, b, out, semi, tocchi)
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


def confronto_sagome(M, prima, dopo, a, b, out, semi, tocchi):
    owner = sagome(M, a, b); h, w = owner.shape
    os.makedirs(out, exist_ok=True)
    prima.save(os.path.join(out, M['nome'] + '_prima.webp'), quality=90, method=6)
    dopo.save(os.path.join(out, M['nome'] + '_dopo.webp'), quality=90, method=6)
    spots, need, boxes, hits = [], [], [], []
    for k in range(24):
        mk = owner == k
        if not mk.any(): sys.exit(f'missione {k + 1}: nessuna sagoma')
        alpha = np.clip(nd.gaussian_filter(mk.astype(float), .6), 0, 1)                   # solo l'antialias del contorno
        if k in EXTRA:                                                                     # l'acqua mossa attorno: bordo morbido, mai sulle altre missioni
            alpha = np.maximum(alpha, np.clip(nd.gaussian_filter(EXTRA[k].astype(float), 2.5) * 1.4, 0, 1) * ((owner < 0) | (owner == k)))
        rgba = Image.new('RGBA', (w, h), (255, 255, 255, 0)); rgba.putalpha(Image.fromarray((alpha * 255).astype(np.uint8)))
        rgba.save(os.path.join(out, f'm{k + 1:02d}.png'), optimize=True)
        ys, xs = np.nonzero(mk); x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
        boxes.append([x0, y0, x1, y1]); spots.append([(x0 + x1) // 2, (y0 + y1) // 2, (x1 - x0) // 2, (y1 - y0) // 2])
        ol, on = nd.label(mk); hk = []                                                     # un posto da toccare per pezzo grande
        for j, sl in enumerate(nd.find_objects(ol), 1):
            if (ol[sl] == j).sum() < 600: continue
            hk.append([(sl[1].start + sl[1].stop) // 2, (sl[0].start + sl[0].stop) // 2, max(RMIN, (sl[1].stop - sl[1].start) // 2), max(RMIN, (sl[0].stop - sl[0].start) // 2)])
        hk += [list(t) for t in tocchi.get(k, [])]
        hk.sort(key=lambda t: -t[2] * t[3]); hits.append(hk)
        bx, by, brx, bry = hk[0]; need.append([int(bx), int(by - bry * .4)])
    return dopo, owner, spots, need, boxes, hits


def scrivi(M, dati):
    """Mette spots, need, boxes e hits nel catalogo del mondo (art/mondoN.js), al posto di quelli che ci sono."""
    p = os.path.join(ART, M['cart'] + '.js'); s = open(p, encoding='utf-8').read()
    for nome, v in dati.items():
        s, n = re.subn(r'\b' + nome + r': \[\[[\d,\[\]]*\]\]', lambda _: nome + ': ' + json.dumps(v).replace(' ', ''), s, count=1)   # numeri, virgole e quadre, senza spazi
        if n != 1: sys.exit(f'{p}: non trovo «{nome}: [[…]]»')
    open(p, 'w', encoding='utf-8').write(s); print('scritto', p)


def main():
    w = next((int(x) for x in sys.argv[1:] if x in ('1', '2', '3', '4')), 1); M = MONDI[w]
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
