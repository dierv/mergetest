"""Prove di tools/modera.py (togli un nome segnalato, 10/12/2026) con un database finto.
Uso: python3 v3/test/test_modera.py"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import modera as M

N = BAD = 0


def ok(c, msg):
    global N, BAD
    N += 1
    if not c:
        BAD += 1
        print('NO  ', msg)


class Db:
    def __init__(self, data):
        self.d = data

    def node(self, path):
        d = self.d
        for k in path.split('/'):
            if not isinstance(d, dict) or k not in d:
                return None
            d = d[k]
        return d

    def get(self, path, **q):
        v = self.node(path)
        if q.get('shallow') and isinstance(v, dict):
            return {k: True for k in v}
        return v

    def patch(self, path, body):
        for rel, val in body.items():
            ks = (path + '/' + rel).split('/')
            d = self.d
            for k in ks[:-1]:
                d = d.setdefault(k, {})
            if val is None:
                d.pop(ks[-1], None)
            else:
                d[ks[-1]] = val


def fresh():
    return Db({'v2': {
        'names': {'brutto nome': 'u9', 'giulia': 'u1'},
        'players': {'u9': {'name': 'Brutto Nome'}, 'u1': {'name': 'Giulia'}},
        'weeks': {'w2649': {'u9': {'pts': 5}, 'u1': {'pts': 3}}, 'w2650': {'u9': {'pts': 7}}},
    }})


db = fresh()
ok(M.name_key('  Brutto   Nome ') == 'brutto nome', 'chiave del nome come nella pagina')
msg = M.run(db, 'Brutto Nome', dry=True)
ok(msg.startswith('farei') and db.get('v2/players/u9'), '--prova: non scrive niente: ' + msg)
msg = M.run(db, ' brutto  NOME ')
ok(db.get('v2/names/brutto nome') == '#bloccato', 'il nome resta preso da «#bloccato»: nessuno lo può riprendere')
ok(db.get('v2/players/u9') is None and db.get('v2/players/u1'), 'via dalla classifica generale (gli altri restano)')
ok(db.get('v2/weeks/w2649/u9') is None and db.get('v2/weeks/w2650/u9') is None and db.get('v2/weeks/w2649/u1'), 'via dal torneo, tutte le settimane')
ok('u9' not in msg and 'Brutto' not in msg and 'brutto' not in msg, 'nel log niente nome né uid: ' + msg)
ok(M.run(db, 'Brutto Nome') == 'nome già tolto', 'una seconda volta: già tolto')
ok('non trovato' in M.run(db, 'Nessuno'), 'nome che non c\'è: non trovato')
ok(M.run(db, '') == 'nome vuoto' and M.run(db, 'a/b') == 'nome non valido', 'nome vuoto o con caratteri non validi')
print(f'{N - BAD} su {N} prove vanno' if BAD else f'tutte {N} le prove vanno')
sys.exit(1 if BAD else 0)
