"""Simulatore del mondo 1 (29/11 sera): fusione a 2, una catena sola (le piante), tabellone 5 colonne × 6 righe.
Uso, dalla cartella del repo:  python3 v2/tools/livelli.py
  → per ogni tabellone: tocchi sulla cesta, zona del giardino a cui si è arrivati, come si è fatto l'obiettivo; poi le missioni.
Le ricette (RICETTE) devono essere uguali a ART[1].levels in v2/art/mondo1.js (lo controllano i test).

Come va avanti il mondo (decisioni dell'utente del 29/11 sera, tardi):
- "i tabelloni e gli oggetti vanno avanti in autonomia, sarà il giocatore a decidere quando completare il giardino":
  tabellone N, obiettivo il gradino G = 4 + N; creato l'obiettivo, tutti i pezzi liberi (obiettivo compreso) passano al tabellone
  dopo, quelli nel cespuglio si perdono. L'obiettivo si fa con l'ultimo pezzo nascosto (G − 1, nella casella più lontana dalla cesta).
- Giardino: 8 zone in ordine, 3 missioni per zona (3 pezzi del gradino G−2, 2 del G−1, 1 del G, con G = 4 + zona), consegnate
  quando il giocatore vuole. Dopo l'ultimo tabellone si continua su quello fino a finire il giardino.
- Cespuglio dal 50% al 75% del tabellone: in fondo il pezzo G−1, gli altri di gradini vari dal Seme a G−4.
- Compostiera nella casella in basso a destra (tolta e rimessa il 29/11 tardi "per sicurezza"): il giocatore la usa solo se il
  tabellone è pieno e non c'è niente da fondere (compost = quante volte; col giocatore tipo deve restare 0).
Giocatore tipo: consegna appena può; libera le caselle del cespuglio quando ha il pezzo uguale; fonde le coppie dal gradino più basso
senza toccare i pezzi che servono alle missioni della zona; altrimenti tocca la cesta (un seme nella casella libera più vicina)."""
import math, random

N, ROWS = 5, 6                                             # tabellone 5 colonne × 6 righe; casella i = riga × N + colonna
SIZE = N * ROWS; BIN = SIZE - 1                           # la casella in basso a destra è la compostiera
GEN = (ROWS + .3, (N - 1) / 2)
NONE, GLASS, COVER, TBIN, CHEST = 0, 1, 2, 3, 4            # TBIN: la compostiera (non conta come casella libera); CHEST: premio fuori dal cespuglio, da incassare (fino al 2/12: forziere)
dist = lambda i: math.hypot(i // N - GEN[0], i % N - GEN[1])
ORDER = sorted([i for i in range(SIZE) if i != BIN], key=lambda i: (dist(i), i))   # dalla più vicina alla cesta

# Ricette dei tabelloni: (caselle del cespuglio, [(gradino, quanti), ...]). In fondo sempre 1 solo pezzo del gradino G−1 (l'obiettivo si fa
# con lui); gli altri mescolati a caso (mix). 29/11 notte, l'utente: "il cespuglio viene consumato troppo [in fretta], inoltre è fatto a step
# uniformi invece che avere sotto oggetti casuali… lasciando il tempo per finire il mondo simile" → "che si apra più piano": dal 3º tabellone
# sotto ci sono pezzi da G−6 a G−3 (niente semi, ognuno chiede un pezzo da costruire) e la cesta dà più spesso il Seme (spawn); tabelloni
# 1 e 2 come prima (semi e germogli).
# 1/12, mondi più lunghi (l'utente: "io inizierei a ridurre gli oggetti nascosti, proposta B. però non fare solo 100 semi, deve esserci
# comunque una progressione ma più lenta"), poi lo stesso giorno, dopo aver ricominciato da capo: "sono già alla fase 8 con 149 energie e
# ho appena iniziato… il tabellone deve aiutarti ma non togliere l'uso delle energie… io completo il livello senza nemmeno scoprire 50% del
# tabellone… (tutto quello coperto dal tabellone) × 2 = penultimo oggetto (circa)".
# Il difetto: in fondo al cespuglio c'era il pezzo G−1, e l'altro G−1 arriva dal tabellone prima (l'obiettivo appena fatto passa al
# tabellone dopo): chi gioca solo i tabelloni, senza giardino, li passava tutti e 8 con 3 tocchi (world(garden=False)).
# REGOLA DI ADESSO: tutto quello che sta sotto il cespuglio (contato dopo aver tolto i pezzi dove ci sono i premi) vale circa metà del
# penultimo oggetto, cioè 2^(G−3) semi: 4, 8, 16, 32, 64, 128, 256, 512. Niente più pezzo G−1 in fondo (da solo varrebbe il doppio di tutto
# il resto): il secondo penultimo si fa metà col cespuglio e metà con le cariche. Nei tabelloni 1 e 2 il cespuglio copre almeno metà
# tabellone anche con soli semi, quindi vale più della regola (16 e 14 semi contro 4 e 8). I pezzi restano mescolati su 2–4 gradini che
# salgono coi tabelloni (il più alto: 2, 1, 2, 3, 4, 5, 6, 7); nel 1º restano dei Germogli perché la guida fa liberare un Germoglio.
# Il pulsante torna a 8:4:2:1 (il 16:4:2:1 serviva ad allungare il mondo, ora lo allunga il cespuglio più povero).
# Dall'1/12 sera (2) le missioni si chiudono da sole (consegna automatica, vedi World): giardino e tabelloni vanno insieme e l'obiettivo
# non passa più al tabellone dopo. Tocchi: 28, 74, 121, 237, 378, 748, 1.201, 2.352 = ~5.140 (prima, giocando solo i tabelloni: 5, 3, 9, 24,
# 41, 89, 102, 219). Durata con tools/durata.py: 15 giorni con una visita al giorno, 9 con due, 6 giocando spesso.
RICETTE = [
    (15, [(1, 12), (2, 3)]),
    (16, [(1, 16)]),
    (17, [(1, 15), (2, 2)]),
    (18, [(1, 6), (2, 8), (3, 4)]),
    (19, [(1, 3), (2, 6), (3, 6), (4, 4)]),
    (20, [(2, 4), (3, 6), (4, 6), (5, 4)]),
    (21, [(3, 5), (4, 6), (5, 6), (6, 4)]),
    (22, [(4, 6), (5, 6), (6, 6), (7, 4)]),
]


def missioni(z):
    """le 3 missioni della zona z del giardino: (gradino, quanti)"""
    G = 4 + z
    return [(G - 2, 3), (G - 1, 2), (G, 1)]


def hidden_of(recipe):
    out = []
    for g, n in recipe[1]:
        out += [g] * n
    return sorted(out)


def nb(i):
    r, c = divmod(i, N)
    return [rr * N + cc for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if 0 <= rr < ROWS and 0 <= cc < N]


def frontier(t):
    for i in range(SIZE):
        if t[i] == COVER and any(t[k] in (NONE, CHEST) for k in nb(i)):
            t[i] = GLASS


def settle(t, chests):
    """premi raggiunti (prima forzieri): escono dal cespuglio da soli (30/11, l'utente: "quando c'è lo scrigno, liberalo del tutto dal
    cespuglio, rimuovi automaticamente la parte trasparente") e il cespuglio fitto accanto diventa rado, come nel gioco (settle in
    index.html, dove la casella torna libera col premio sopra)"""
    while True:
        frontier(t)
        em = [i for i in chests if t[i] == GLASS]
        if not em:
            return
        for i in em:
            t[i] = CHEST


SPAWN_W = [8, 4, 2, 1]                                     # probabilità di Seme, Germoglio, Piantina, Fiore (si usano i primi)
# Premi a catena al posto dei forzieri (2/12 sera, l'utente): nei posti dei forzieri premi 1× (carica, moneta, carica), dal pulsante il 4% delle
# volte un premio 1× (70% carica, 30% moneta). Il giocatore tipo li incassa appena li vede (1 carica o 1 moneta), senza fonderli.
PREMIO_P, PREMIO_E = .04, .7


def spawn(board, rng):
    """oggetto dalla cesta (29/11 tardi, l'utente): tabelloni 1-2 solo il Seme, 3-4 Seme o Germoglio, 5-6 fino alla Piantina, 7-8 fino al
    Fiore; dal 29/11 notte il Seme più spesso (8 : 4 : 2 : 1), perché il cespuglio più ricco non accorci il mondo"""
    w = SPAWN_W[:min(4, math.ceil(board / 2))]; x = rng.random() * sum(w)
    for g, k in enumerate(w, 1):
        x -= k
        if x < 0:
            return g
    return len(w)


def mulberry32(a):
    """numeri a caso col seme, uguali a quelli del gioco (mulberry32 in JavaScript)"""
    a &= 0xFFFFFFFF
    def rnd():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (1 | a)) & 0xFFFFFFFF
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return rnd


def mix(hidden, board):
    """pezzi del cespuglio (29/11 notte, l'utente: "è fatto a step uniformi invece che avere sotto oggetti casuali"): uno dei più alti
    resta nella casella più lontana dalla cesta, gli altri mescolati a caso col seme del tabellone (sempre uguali per quel tabellone)"""
    h = sorted(hidden); rest, last = h[:-1], h[-1:]
    if board:
        rnd = mulberry32(board * 1000 + 7)
        for i in range(len(rest) - 1, 0, -1):
            j = int(rnd() * (i + 1)); rest[i], rest[j] = rest[j], rest[i]
    return rest + last


def chest_slots(n, board):
    """premi nel cespuglio, nei posti dei forzieri (30/11, l'utente: "fissando 2 3 forzieri sotto il cespuglio, che danno un premio calcolato,
    che non rompa il gioco"; dal 2/12 sera premi 1× a catena): al posto dei pezzi nelle posizioni fisse (indici nell'ordine delle caselle coperte, dalla più vicina alla cesta), 2 nei
    tabelloni 1-4 e 3 negli altri; mai nell'ultima casella (lì c'è il pezzo per l'obiettivo)"""
    if not board:
        return []
    fr = (.35, .7) if board <= 4 else (.25, .55, .8)
    return sorted({min(n - 2, max(0, math.floor(n * f + .5))) for f in fr})


def build(hidden, carry, board=0):
    """hidden: gradini nascosti; carry: gradini dei pezzi avanzati; board: numero del tabellone (per mescolare i pezzi; 0 = in ordine
    crescente dalla casella coperta più vicina alla più lontana)."""
    hidden = mix(hidden, board)
    covered = ORDER[len(ORDER) - len(hidden):]
    g = [0] * SIZE; t = [NONE] * SIZE; t[BIN] = TBIN
    slots = chest_slots(len(covered), board); chests = [covered[k] for k in slots]
    for k, (i, gr) in enumerate(zip(covered, hidden)):
        g[i] = 0 if k in slots else gr; t[i] = COVER        # dove c'è il premio niente pezzo
    settle(t, chests)
    free = [i for i in range(SIZE) if t[i] == NONE and g[i] == 0]   # dall'alto (1/12 sera: "gli oggetti, quando escono, devono andare nella prima casella libera in alto")
    carry = sorted(carry, reverse=True)                   # i più alti nelle prime caselle libere; quelli che non ci stanno in coda sul pulsante
    for i, gr in zip(free, carry):
        g[i] = gr
    return g, t, carry[len(free):], chests


class World:
    """Tabelloni e giardino insieme, con la CONSEGNA AUTOMATICA (1/12 sera, l'utente: "le missioni si chiudono obbligatoriamente: appena
    creo il fiore, il fiore vola nella missione che diventa 1/3… l'ultimo, da 0/1, chiude la missione e va al livello successivo"): ogni
    pezzo libero che serve a una missione della zona di adesso lascia subito il tabellone; a zona piena si passa alla zona dopo; il
    tabellone finisce quando il suo obiettivo arriva nella terza missione (non passa al tabellone dopo). Uguale al gioco (deliver)."""
    def __init__(self, seed=1):
        self.rng = random.Random(seed)                     # dalla cesta un oggetto a caso (vedi spawn)
        self.g = self.t = None; self.board = 0; self.area = 1; self.prog = [0, 0, 0]   # prog: pezzi già arrivati nelle 3 missioni della zona
        self.taps = 0; self.log = []; self.compost = 0; self.queue = []   # queue: oggetti in coda sul pulsante
        self.chests = {}                                   # premi ancora nel cespuglio: casella → 'E' (carica) o 'M' (moneta)
        # diario per tools/durata.py (non cambia il gioco): ev = (tocchi fatti, cosa, valore); frac[k] = quanta parte del cespuglio è aperta al tocco k
        self.ev = []; self.frac = []; self.found = set(); self.cov0 = 1

    def clear_bush(self):
        """a fine tabellone il cespuglio rimasto si toglie: i suoi pezzi restano e passano al tabellone dopo (29/11 notte, l'utente)"""
        if self.t:
            for i in range(SIZE):
                if self.t[i] in (COVER, GLASS, CHEST): self.t[i] = NONE
        for i, kind in self.chests.items(): self.ev.append((self.taps, 'premio', kind))   # i premi rimasti passano al tabellone dopo e il giocatore li incassa subito
        self.chests = {}

    def start(self, hidden):
        self.clear_bush()
        carry = ([self.g[i] for i in range(SIZE) if self.t[i] == NONE and self.g[i]] if self.g else []) + self.queue
        self.board += 1; self.g, self.t, self.queue, ch = build(hidden, carry, self.board); self.chests = {i: 'EM'[k % 2] for k, i in enumerate(ch)}
        self.cov0 = max(1, sum(1 for x in self.t if x in (COVER, GLASS)))

    def deliver(self):
        """consegna automatica; restituisce True se la zona finita era quella del tabellone (obiettivo consegnato: tabellone finito)"""
        g, t = self.g, self.t; goal = False
        while self.area <= 8:
            ms = missioni(self.area); took = False
            for i in ORDER:
                if t[i] != NONE or not g[i]: continue
                for c, (gr, n) in enumerate(ms):
                    if self.prog[c] < n and g[i] == gr:
                        g[i] = 0; self.prog[c] += 1; took = True
                        if self.prog[c] == n:
                            self.log.append((self.area, c, self.taps)); self.ev.append((self.taps, 'missione', gr))
                        break
            if all(self.prog[c] >= n for c, (gr, n) in enumerate(ms)):
                goal = goal or self.area == self.board
                self.area += 1; self.prog = [0, 0, 0]
                if goal: return True                       # prima il tabellone dopo, poi le consegne della zona nuova (come nel gioco)
                continue
            if not took: break
        return goal

    def step(self, last=False, cap=100000):
        """gioca il tabellone attuale fino all'obiettivo (con last: fino al giardino finito); restituisce i tocchi"""
        g, t = self.g, self.t; t0 = self.taps; G = 4 + self.board
        while True:
            op = [i for i in self.chests if t[i] in (GLASS, CHEST)]   # 0) un premio raggiunto si incassa (tocco gratis)
            if op:
                for i in op: t[i] = NONE; self.ev.append((self.taps, 'premio', self.chests.pop(i)))
                frontier(t); continue
            for i in range(SIZE):
                if t[i] == NONE and g[i] and g[i] not in self.found: self.found.add(g[i]); self.ev.append((self.taps, 'nuovo', g[i]))
            if self.deliver() and not last:                # 1) consegna automatica; l'obiettivo nella terza missione chiude il tabellone
                return self.taps - t0
            free = [i for i in range(SIZE) if t[i] == NONE and g[i]]
            if not last and any(g[i] == G for i in free):  # giardino rimasto indietro (salvataggi di prima): l'obiettivo resta e chiude il tabellone
                return self.taps - t0
            if self.area > 8:
                return self.taps - t0
            cnt = {}
            for i in free:
                cnt[g[i]] = cnt.get(g[i], 0) + 1
            top = max([gr for c, (gr, n) in enumerate(missioni(self.area)) if self.prog[c] < n] + ([G] if not last else []))
            done = False                                                                   # 2) cespuglio rado
            for j in sorted([i for i in range(SIZE) if t[i] == GLASS], key=lambda i: (g[i], -dist(i))):
                if g[j] >= top:
                    continue
                src = [i for i in free if g[i] == g[j]]
                if src:
                    g[src[0]] = 0; g[j] += 1; t[j] = NONE; frontier(t); done = True
                    break
            if done:
                continue
            pair = next((gr for gr in sorted(cnt) if gr < top and cnt[gr] >= 2), None)       # 3) coppia (la più bassa)
            if pair is None and not any(t[i] == NONE and g[i] == 0 for i in ORDER):       # tabellone pieno: fonde una coppia qualsiasi per fare posto
                pair = next((gr for gr in sorted(cnt) if gr < 12 and cnt[gr] >= 2), None)
            if pair:
                l = [i for i in free if g[i] == pair]; g[l[0]] = 0; g[l[1]] += 1
                continue
            empty = [i for i in range(SIZE) if t[i] == NONE and g[i] == 0]                 # 4) pulsante: l'oggetto va nella prima casella libera dall'alto
            if not empty:                                  # tabellone pieno e niente da fondere: un pezzo nella compostiera
                g[min(free, key=lambda i: g[i])] = 0; self.compost += 1; continue
            if self.queue:                                 # prima gli oggetti in coda, gratis
                g[empty[0]] = self.queue.pop(0); continue
            self.frac.append(1 - sum(1 for x in t if x in (COVER, GLASS)) / self.cov0)
            self.taps += 1
            if self.rng.random() < PREMIO_P:               # dal pulsante un premio 1× (4%): si incassa subito, la casella resta libera
                self.ev.append((self.taps, 'premio', 'E' if self.rng.random() < PREMIO_E else 'M'))
            else:
                g[empty[0]] = spawn(self.board, self.rng)
            if self.taps - t0 > cap:
                return None


def world(recipes=None, verbose=True, seed=1):
    """restituisce (tocchi in tutto, [per tabellone: tocchi, zona raggiunta, quanta parte del cespuglio aperta], missioni [(zona, c, tocco)])"""
    recipes = recipes or [hidden_of(r) for r in RICETTE]
    w = World(seed); out = []
    for L, hidden in enumerate(recipes, 1):
        w.start(hidden); T = w.step(); w.ev.append((w.taps, 'tabellone', L))
        out.append(dict(taps=T, area=w.area, compost=w.compost, open=w.frac[-1] if w.frac else 0))   # open: quanta parte del cespuglio era aperta all'ultimo tocco
        if verbose:
            val = sum(2 ** (h - 1) for h in hidden)
            print(f"tabellone {L} (obiettivo {4 + L}º): coperte {len(hidden):2d}, nascosto {val:5d}, tocchi {T:4d}, cespuglio aperto {out[-1]['open']:.0%}, "
                  f"giardino arrivato alla zona {w.area}")
    w.clear_bush(); tail = w.step(last=True)
    if verbose:
        print(f"dopo l'ultimo tabellone, per finire il giardino: {tail} tocchi")
        print('tocchi in tutto:', w.taps, '· missioni (zona, missione, tocco):', w.log)
    world.last = w                                         # per tools/durata.py: il diario dell'ultima partita
    return w.taps, out, w.log


if __name__ == '__main__':
    world()
