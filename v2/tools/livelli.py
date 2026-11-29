"""Simulatore del mondo a livelli con le missioni (29/11 sera): fusione a 2, una catena sola (le piante), un tabellone per livello.
Uso, dalla cartella del repo:  python3 v2/tools/livelli.py
  → per ogni livello: tocchi sulla cesta, a che tocco si consegnano le 3 missioni, caselle aperte, valore perso nel cespuglio, avanzi.
Le ricette (RICETTE) e le missioni (MISSIONI) devono essere uguali a ART[1].levels in v2/art/mondo1.js (lo controllano i test).

Livello L, obiettivo G = 4 + L. Missioni (decisione dell'utente: 3 per livello, il livello finisce quando sono fatte, si consegnano
toccando la missione): 3 pezzi del gradino G−2, 2 del G−1, 1 del G (l'obiettivo, fatto con l'ultimo pezzo nascosto, G−1, nella casella
più lontana dalla cesta).
Giocatore tipo: consegna appena può; libera le caselle del cespuglio quando ha il pezzo uguale; fonde le coppie dal gradino più basso
senza toccare i pezzi che servono alle missioni; altrimenti tocca la cesta (un seme nella casella libera più vicina).
Finito il livello, i pezzi liberi passano al tabellone dopo; quelli nel cespuglio si perdono."""
import math

N, ROWS = 5, 6                                             # tabellone 5 colonne × 6 righe (29/11 sera); casella i = riga × N + colonna
SIZE = N * ROWS; BIN = SIZE - 1
GEN = (ROWS + .3, (N - 1) / 2)
NONE, GLASS, COVER, TBIN = 0, 1, 2, 3                      # TBIN: la compostiera (non conta come casella libera)
dist = lambda i: math.hypot(i // N - GEN[0], i % N - GEN[1])
ORDER = sorted([i for i in range(SIZE) if i != BIN], key=lambda i: (dist(i), i))   # dalla più vicina alla cesta

# Ricette del mondo 1 (tabellone 5×6, cespuglio dal 50% al 75% con anche i semi, richiesta dell'utente del 29/11 sera):
# (caselle del cespuglio, [(gradino, quanti), ...]); il gradino più alto (G−1) va nella casella più lontana.
RICETTE = [
    (15, [(1, 4), (2, 10), (4, 1)]),
    (20, [(1, 2), (2, 8), (3, 9), (5, 1)]),
    (20, [(1, 3), (3, 9), (4, 4), (5, 3), (6, 1)]),
    (22, [(1, 5), (4, 9), (5, 4), (6, 3), (7, 1)]),
    (22, [(1, 5), (5, 9), (6, 4), (7, 3), (8, 1)]),
    (22, [(1, 5), (6, 9), (7, 4), (8, 3), (9, 1)]),
    (22, [(1, 5), (7, 9), (8, 4), (9, 3), (10, 1)]),
    (22, [(1, 5), (8, 9), (9, 4), (10, 3), (11, 1)]),
]


def missioni(L):
    G = 4 + L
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


def play(g, t, missions, reserve=True, cap=100000):
    """reserve=False: giocatore distratto, fonde ogni coppia senza tenere da parte i pezzi delle missioni."""
    todo = list(missions); taps = merges = opened = compost = 0; log = []; how = ''
    G = max(m[0] for m in missions)
    while todo:
        free = [i for i in range(SIZE) if t[i] == NONE and g[i]]
        cnt = {}
        for i in free:
            cnt[g[i]] = cnt.get(g[i], 0) + 1
        m = next((m for m in todo if cnt.get(m[0], 0) >= m[1]), None)          # 1) consegna
        if m:
            k = m[1]
            for i in free:
                if k and g[i] == m[0]:
                    g[i] = 0; k -= 1
            todo.remove(m); log.append(taps); continue
        need = {}
        for gr, n in todo:
            need[gr] = need.get(gr, 0) + n
        top = max(gr for gr, n in todo)
        done = False                                                           # 2) cespuglio rado con un pezzo uguale libero
        for j in sorted([i for i in range(SIZE) if t[i] == GLASS], key=lambda i: (g[i], -dist(i))):
            if g[j] >= top:
                continue
            src = [i for i in free if g[i] == g[j]]
            if src:
                g[src[0]] = 0; g[j] += 1; t[j] = NONE; frontier(t); merges += 1; opened += 1; done = True
                if g[j] == G: how = 'nascosto'
                break
        if done:
            continue
        pair = next((gr for gr in sorted(cnt) if gr < top and cnt[gr] - (need.get(gr, 0) if reserve else 0) >= 2), None)   # 3) coppia
        if pair:
            l = [i for i in free if g[i] == pair]; g[l[0]] = 0; g[l[1]] += 1; merges += 1
            if g[l[1]] == G: how = 'coppia'
            continue
        empty = [i for i in ORDER if t[i] == NONE and g[i] == 0]                # 4) cesta
        if not empty:
            spare = [i for i in free if cnt[g[i]] > need.get(g[i], 0)]
            g[min(spare or free, key=lambda i: g[i])] = 0; compost += 1; continue
        g[empty[0]] = 1; taps += 1
        if taps > cap:
            break
    left = [g[i] for i in range(SIZE) if t[i] == NONE and g[i]]
    lost = sum(2 ** (g[i] - 1) for i in range(SIZE) if t[i] != NONE and g[i])
    return dict(taps=taps, merges=merges, opened=opened, compost=compost, left=left, lost=lost, log=log, todo=todo, how=how)


def world(recipes=None, reserve=True, verbose=True):
    recipes = recipes or [hidden_of(r) for r in RICETTE]
    carry = []; tot = 0; out = []
    for L, hidden in enumerate(recipes, 1):
        g, t = build(hidden, carry)
        r = play(g, t, missioni(L), reserve)
        carry = r['left']; tot += r['taps']; out.append(r)
        if verbose:
            val = sum(2 ** (h - 1) for h in hidden)
            print(f"livello {L} (obiettivo {4 + L}º): coperte {len(hidden):2d}, aperte {r['opened']:2d}, nascosto {val:5d} (perso {r['lost'] / val:4.0%}), "
                  f"tocchi {r['taps']:4d}, missioni ai tocchi {r['log']}, obiettivo fatto con {r['how']}, avanzi {sorted(carry, reverse=True)}")
    if verbose:
        print('tocchi in tutto:', tot)
    return tot, out


if __name__ == '__main__':
    world()
    print('\nGiocatore distratto (fonde tutto, non tiene da parte i pezzi delle missioni):')
    world(reserve=False)
