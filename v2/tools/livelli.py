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
NONE, GLASS, COVER, TBIN = 0, 1, 2, 3                      # TBIN: la compostiera (non conta come casella libera)
dist = lambda i: math.hypot(i // N - GEN[0], i % N - GEN[1])
ORDER = sorted([i for i in range(SIZE) if i != BIN], key=lambda i: (dist(i), i))   # dalla più vicina alla cesta

# Ricette dei tabelloni: (caselle del cespuglio, [(gradino, quanti), ...]). 29/11 tardi, l'utente: "non sto usando tutte le tessere
# per passare di livello, perché hanno un livello troppo alto… sotto terrei solo l'ultimo oggetto prima dell'obiettivo e tutti gli
# altri di svariati livelli sotto": in fondo 1 solo pezzo del gradino G−1, gli altri di gradini vari dal Seme a G−4 (almeno fino al
# Germoglio), dal più basso vicino alla cesta al più alto in fondo. Il cespuglio aiuta meno: il mondo è più lungo (scelta dell'utente).
RICETTE = [
    (15, [(1, 7), (2, 7), (4, 1)]),
    (16, [(1, 8), (2, 7), (5, 1)]),
    (17, [(1, 6), (2, 5), (3, 5), (6, 1)]),
    (18, [(1, 5), (2, 4), (3, 4), (4, 4), (7, 1)]),
    (19, [(1, 4), (2, 4), (3, 3), (4, 4), (5, 3), (8, 1)]),
    (20, [(1, 4), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3), (9, 1)]),
    (21, [(1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3), (7, 2), (10, 1)]),
    (22, [(1, 3), (2, 3), (3, 2), (4, 3), (5, 3), (6, 2), (7, 3), (8, 2), (11, 1)]),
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
        if t[i] == COVER and any(t[k] == NONE for k in nb(i)):
            t[i] = GLASS


def spawn(board, rng):
    """oggetto dalla cesta (29/11 tardi, l'utente): tabelloni 1-2 solo il Seme, 3-4 Seme o Germoglio, 5-6 fino alla Piantina, 7-8 fino al
    Fiore, tutti con la stessa probabilità"""
    return 1 + rng.randrange(min(4, math.ceil(board / 2)))


def build(hidden, carry):
    """hidden: gradini nascosti (in ordine crescente dalla casella coperta più vicina alla più lontana); carry: gradini dei pezzi avanzati."""
    hidden = sorted(hidden)
    covered = ORDER[len(ORDER) - len(hidden):]
    g = [0] * SIZE; t = [NONE] * SIZE; t[BIN] = TBIN
    for i, gr in zip(covered, hidden):
        g[i] = gr; t[i] = COVER
    frontier(t)
    free = [i for i in ORDER if t[i] == NONE and g[i] == 0]
    carry = sorted(carry, reverse=True)
    while len(carry) > len(free):                         # non ci stanno: si fondono le coppie, dal gradino più basso
        carry.sort()
        for k in range(len(carry) - 1):
            if carry[k] == carry[k + 1]:
                carry[k:k + 2] = [carry[k] + 1]; break
        else:
            carry = carry[1:]
    for i, gr in zip(free, sorted(carry, reverse=True)):
        g[i] = gr
    return g, t


class World:
    def __init__(self, reserve=True, seed=1):
        self.rng = random.Random(seed)                     # dalla cesta un oggetto a caso (vedi spawn)
        self.g = self.t = None; self.board = 0; self.area = 1; self.garden = [[True] * 3 for _ in range(8)]
        self.taps = 0; self.log = []; self.compost = 0; self.reserve = reserve; self.how = ''

    def start(self, hidden):
        carry = [self.g[i] for i in range(SIZE) if self.t[i] == NONE and self.g[i]] if self.g else []
        self.board += 1; self.g, self.t = build(hidden, carry); self.how = ''

    def step(self, last=False, cap=100000):
        """gioca il tabellone attuale fino all'obiettivo (con last: fino al giardino finito); restituisce i tocchi"""
        g, t = self.g, self.t; t0 = self.taps; G = 4 + self.board
        while True:
            free = [i for i in range(SIZE) if t[i] == NONE and g[i]]
            if not last and any(g[i] == G for i in free):
                return self.taps - t0
            if self.area > 8:
                return self.taps - t0
            cnt = {}
            for i in free:
                cnt[g[i]] = cnt.get(g[i], 0) + 1
            todo = [(c, m) for c, m in enumerate(missioni(self.area)) if self.garden[self.area - 1][c]]
            m = next(((c, mm) for c, mm in todo if cnt.get(mm[0], 0) >= mm[1]), None)      # 1) consegna
            if m:
                c, (gr, n) = m; k = n
                for i in free:
                    if k and g[i] == gr:
                        g[i] = 0; k -= 1
                self.garden[self.area - 1][c] = False; self.log.append((self.area, c, self.taps))
                if not any(self.garden[self.area - 1]):
                    self.area += 1
                continue
            need = {}
            for c, (gr, n) in todo:
                need[gr] = need.get(gr, 0) + n
            top = max([gr for c, (gr, n) in todo] + ([G] if not last else []))
            done = False                                                                   # 2) cespuglio rado
            for j in sorted([i for i in range(SIZE) if t[i] == GLASS], key=lambda i: (g[i], -dist(i))):
                if g[j] >= top:
                    continue
                src = [i for i in free if g[i] == g[j]]
                if src:
                    g[src[0]] = 0; g[j] += 1; t[j] = NONE; frontier(t); done = True
                    if g[j] == G and not self.how: self.how = 'nascosto'
                    break
            if done:
                continue
            res = need if self.reserve else {}
            pair = next((gr for gr in sorted(cnt) if gr < top and cnt[gr] - res.get(gr, 0) >= 2), None)   # 3) coppia
            if pair:
                l = [i for i in free if g[i] == pair]; g[l[0]] = 0; g[l[1]] += 1
                if g[l[1]] == G and not self.how: self.how = 'coppia'
                continue
            empty = [i for i in ORDER if t[i] == NONE and g[i] == 0]                       # 4) cesta
            if not empty:                                  # tabellone pieno e niente da fondere: un pezzo nella compostiera
                spare = [i for i in free if cnt[g[i]] > need.get(g[i], 0)]
                g[min(spare or free, key=lambda i: g[i])] = 0; self.compost += 1; continue
            g[empty[0]] = spawn(self.board, self.rng); self.taps += 1
            if self.taps - t0 > cap:
                return None


def world(recipes=None, reserve=True, verbose=True, seed=1):
    """restituisce (tocchi in tutto, [per tabellone: tocchi, zona raggiunta, come si è fatto l'obiettivo], missioni [(zona, c, tocco)])"""
    recipes = recipes or [hidden_of(r) for r in RICETTE]
    w = World(reserve, seed); out = []
    for L, hidden in enumerate(recipes, 1):
        w.start(hidden); T = w.step()
        out.append(dict(taps=T, area=w.area, how=w.how, compost=w.compost))
        if verbose:
            val = sum(2 ** (h - 1) for h in hidden)
            print(f"tabellone {L} (obiettivo {4 + L}º): coperte {len(hidden):2d}, nascosto {val:5d}, tocchi {T:4d}, obiettivo fatto con {w.how}, "
                  f"giardino arrivato alla zona {w.area}")
    tail = w.step(last=True)
    if verbose:
        print(f"dopo l'ultimo tabellone, per finire il giardino: {tail} tocchi")
        print('tocchi in tutto:', w.taps, '· missioni (zona, missione, tocco):', w.log)
    return w.taps, out, w.log


if __name__ == '__main__':
    world()
    print('\nGiocatore distratto (fonde tutto, non tiene da parte i pezzi delle missioni):')
    world(reserve=False)
