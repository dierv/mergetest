"""Togli un nome offensivo segnalato dai giocatori (10/12/2026, per Apple: regola 1.2 sui contenuti degli utenti).

Le segnalazioni («Segnala nome» toccando un giocatore in classifica, nel torneo o tra gli amici) si vedono in v3/analisi.html,
sezione «Nomi segnalati». Apple chiede di guardarle entro 24 ore. Per togliere un nome:
GitHub > Actions > «Togli un nome» > Run workflow, e scrivi il nome come si vede in classifica.

Cosa fa, come amministratore (account di servizio di Firebase, segreto FIREBASE_SA):
  v2/names/<nome>        = "#bloccato"   nessuno può più prendere quel nome
  v2/players/<uid>       tolto            sparisce dalla classifica generale
  v2/weeks/<sett>/<uid>  tolto            sparisce dal torneo (tutte le settimane)
Il gioco del giocatore, alla prossima apertura, vede il nome tolto e gli chiede di sceglierne un altro (nameCheck in v3/index.html).
Nei log (il repository è pubblico) niente nomi né uid.
Uso: FIREBASE_SA=… NOME='…' python3 tools/modera.py   (--prova: dice cosa farebbe, senza scrivere)
"""
import os, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BAN = '#bloccato'                 # NAME_BAN nella pagina


def name_key(n):
    """Come nameKey nella pagina: NFC, senza spazi ai lati, spazi singoli, minuscolo."""
    return ' '.join(unicodedata.normalize('NFC', str(n or '')).split()).lower()


def plan(db, name):
    """Le modifiche da fare (percorso → valore, None = togliere), più un messaggio per il log."""
    key = name_key(name)
    if not key:
        return None, 'nome vuoto'
    if any(c in key for c in '.#$[]/'):
        return None, 'nome non valido'
    uid = db.get(f'v2/names/{key}')
    if uid == BAN:
        return None, 'nome già tolto'
    if not isinstance(uid, str) or not uid:
        return None, 'nome non trovato (scrivilo come si vede in classifica)'
    weeks = db.get('v2/weeks', shallow=True) or {}
    up = {f'names/{key}': BAN, f'players/{uid}': None}
    for w in sorted(weeks):
        up[f'weeks/{w}/{uid}'] = None
    return up, f'nome tolto: classifica e {len(weeks)} settimane del torneo'


def run(db, name, dry=False):
    up, msg = plan(db, name)
    if up and not dry:
        db.patch('v2', up)
    return msg if not dry or not up else 'farei: ' + msg


def main():
    dry = '--prova' in sys.argv
    sa = os.environ.get('FIREBASE_SA', '').strip()
    name = os.environ.get('NOME', '')
    if not sa:
        print('Manca il segreto FIREBASE_SA')
        return 1
    import push_amici as PA                                   # stesso accesso al database delle notifiche
    print(run(PA.Rtdb(PA.Google(sa)), name, dry))
    return 0


if __name__ == '__main__':
    sys.exit(main())
