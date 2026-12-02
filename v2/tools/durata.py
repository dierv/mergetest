#!/usr/bin/env python3
"""Quanti giorni dura un mondo (1/12, l'utente: "fai un check dei mondi, la durata a mondo è rispettata? o sono più veloci rispetto
all'ultima volta?"). Obiettivo dell'utente (29/11): "1 settimana giocando spesso, 2 con una visita al giorno".

Prende i tocchi sul pulsante dal simulatore (livelli.py: giocatore tipo, tutti i tabelloni e le 24 missioni) e li mette nel tempo:
ogni tocco costa 1 carica; le cariche arrivano da
  - ricarica: una ogni 4:00 a inizio tabellone → 2:30 a cespuglio aperto, fino a 200 (BASE_RATE, MIN_RATE, MAX_E in index.html);
  - dentro il tabellone: premi a catena (dal 2/12 sera: 1 carica o 1 moneta nei posti dei forzieri e nel 4% degli oggetti dal pulsante)
    e pezzi nuovi (gradini dispari: cariche = gradino);
  - minigioco: un giro gratis ogni 2 ore (MG_WAIT); cariche per giro secondo la bravura (prove del 29/11: principiante ~12, medio ~46, bravo ~86);
  - compiti del giorno: in media 18 cariche e 17 monete dai 3 compiti, più il forziere del giorno (30 cariche, 10 monete);
    (dall'1/12 sera tutte le monete regalate sono un decimo di prima: i prezzi dello shop no)
  - shop a prezzi veri: +20 cariche per 60 monete, al massimo 3 al giorno (le monete arrivano da missioni, tabelloni, premi, compiti).
Non contati: gemme (a pagamento), compostiera, poteri (non creano pezzi).

Uso, dalla cartella del repo:  python3 v2/tools/durata.py
"""
import statistics as st
import livelli as LV

MAX_E, START_E, BASE_RATE, MIN_RATE = 200, 100, 240, 150
MG_WAIT_H = 2
DAILY_E, DAILY_C = 18 + 30, 17 + 10                        # compiti (in media) + forziere del giorno
SHOP_E, SHOP_C, SHOP_N = 20, 60, 3
TAP_S = 2                                                  # secondi di gioco per ogni tocco (fusioni comprese)
VISITE = {'una visita al giorno': [20], 'due visite al giorno': [8, 20], 'gioca spesso (7 volte al giorno)': [8, 10.5, 13, 15.5, 18, 20.5, 23]}


def partita(seed=1):
    """tocchi del mondo: per ogni tocco quanta parte del cespuglio è aperta, e i premi che arrivano dopo k tocchi (cariche, monete)"""
    LV.world(verbose=False, seed=seed); w = LV.world.last; premi = {}
    for k, cosa, v in w.ev:
        e = c = 0
        if cosa == 'premio': e, c = (1, 0) if v == 'E' else (0, 1)
        elif cosa == 'nuovo': e, c = (v, 0) if v % 2 else (0, v)
        elif cosa == 'missione': c = v
        elif cosa == 'tabellone': c = 4 + v
        a = premi.setdefault(k, [0, 0]); a[0] += e; a[1] += c
    return w.frac, premi


def giorni(frac, premi, ore, mg=0, compiti=False, shop=False, start=START_E):
    """in che giorno si finisce il mondo (1 = il primo giorno) e quante cariche sono arrivate da ogni parte"""
    T = len(frac); k = 0; e = start; monete = 0; t = ore[0]; ultimo = t; mg_da = -1e9; giorno = -1; presi = set()
    da = dict(inizio=start, ricarica=0, tabellone=0, minigioco=0, compiti=0, shop=0)
    def premio():
        nonlocal e, monete
        if k in premi and k not in presi: presi.add(k); e += premi[k][0]; monete += premi[k][1]; da['tabellone'] += premi[k][0]
    while True:
        if e < MAX_E:
            r = min(MAX_E - e, (t - ultimo) * 3600 / (BASE_RATE - (BASE_RATE - MIN_RATE) * frac[min(k, T - 1)])); e += r; da['ricarica'] += r
        ultimo = t
        if int(t // 24) != giorno: giorno = int(t // 24); comprati = 0; oggi = 0; fatti = False
        if mg and t >= mg_da: e += mg; da['minigioco'] += mg; mg_da = t + MG_WAIT_H
        while k < T:
            premio()
            if e < 1:
                if shop and comprati < SHOP_N and monete >= SHOP_C: monete -= SHOP_C; e += SHOP_E; da['shop'] += SHOP_E; comprati += 1; continue
                break
            e -= 1; k += 1; oggi += 1; t += TAP_S / 3600
            if compiti and not fatti and oggi >= 60: fatti = True; e += DAILY_E; monete += DAILY_C; da['compiti'] += DAILY_E
        if k >= T: return giorno + 1, da
        d = int(t // 24); t = next((d * 24 + h for h in ore if d * 24 + h > t + 1e-6), (d + 1) * 24 + ore[0])


def main():
    partite = [partita(s) for s in range(1, 21)]
    print(f'tocchi per finire un mondo (20 partite): {int(st.median(len(f) for f, p in partite))} (da {min(len(f) for f, p in partite)} a {max(len(f) for f, p in partite)})')
    casi = [('solo ricarica e premi del tabellone', dict()), ('+ minigioco (medio, 46 a giro)', dict(mg=46)), ('+ compiti del giorno', dict(mg=46, compiti=True)),
            ('+ shop con le monete (+20 × 3)', dict(mg=46, compiti=True, shop=True)), ('tutto, minigioco da bravo (86 a giro)', dict(mg=86, compiti=True, shop=True))]
    for nome, ore in VISITE.items():
        print(f'\n{nome}:')
        for caso, o in casi:
            g = [giorni(f, p, ore, **o) for f, p in partite]; da = g[0][1]; tot = sum(da.values())
            print(f'  {caso:42s} finisce il giorno {st.median(x[0] for x in g):4.1f}   (cariche: ' + ', '.join(f'{k} {v / tot * 100:.0f}%' for k, v in da.items() if v) + ')')
    f, p = partite[0]
    print('\nmondi 2 e 3 (si arriva senza le 100 cariche di partenza), tutto compreso, minigioco medio:',
          {n: giorni(f, p, ore, mg=46, compiti=True, shop=True, start=0)[0] for n, ore in VISITE.items()})


if __name__ == '__main__':
    main()
