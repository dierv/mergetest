"""Scrive v3/lingua_{de,fr,es,pt,ja}.js dalle traduzioni (tr1–tr5) e dal vocabolario inglese di riferimento (dict_590.tsv, altri.tsv).
Controlla: stessi pezzi fra i tag dell'inglese, stessi {n}. Uso: python3 v3/tools/lingue/build.py (poi guarda.py per le schermate)
Per correggere una traduzione: cambiarla in tr1–tr5.py (per numero di frase, vedi dict_590.tsv) e rilanciare; non a mano nei lingua_xx.js."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from seg import TAG, LET, pieces
import tr1, tr2, tr3, tr4, tr5
LANGS = ['de', 'fr', 'es', 'pt', 'ja']
NAMES = {'de': 'tedesco', 'fr': 'francese', 'es': 'spagnolo', 'pt': 'portoghese (Brasile, anche per il Portogallo)', 'ja': 'giapponese'}
T = {}
for m in (tr1, tr2, tr3, tr4): 
    for k, v in m.T.items():
        assert k not in T, k
        T[k] = v
EXTRA = {   # chiavi nuove dopo dict_590 (chiave italiana)
    'mai': ('nie', 'jamais', 'nunca', 'nunca', 'なし'),
    '{0} g {1} h': ('{0} T {1} Std.', '{0} j {1} h', '{0} d {1} h', '{0} d {1} h', '{0}日{1}時間'),
    '{0} h {1} min': ('{0} Std. {1} Min.', '{0} h {1} min', '{0} h {1} min', '{0} h {1} min', '{0}時間{1}分'),
    # 10/12 sera: accesso con Apple quando l'account ha già una partita, ed eliminazione che chiede di confermare
    'Bentornato! Conferma ancora con Apple per entrare': ('Willkommen zurück! Bestätige noch einmal mit Apple, um dich anzumelden', 'Bon retour ! Confirme encore une fois avec Apple pour te connecter', '¡Hola de nuevo! Confirma otra vez con Apple para entrar', 'Que bom te ver de novo! Confirme mais uma vez com a Apple para entrar', 'おかえりなさい！もう一度Appleで確認してサインインしてください'),
    "Conferma con {0} per eliminare l'account": ('Bestätige mit {0}, um das Konto zu löschen', 'Confirme avec {0} pour supprimer le compte', 'Confirma con {0} para eliminar la cuenta', 'Confirme com {0} para excluir a conta', 'アカウントを削除するには{0}で確認してください'),
}
def rows(path, section=None):
    out, cur = [], None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('## '): cur = line[3:]; continue
        if not line: continue
        i, k, v = line.split('\t')
        if section is None or cur == section: out.append((int(i), json.loads(k), json.loads(v)))
    return out
REF = rows(os.path.join(HERE, 'dict_590.tsv'))
def other(sec): return rows(os.path.join(HERE, 'altri.tsv'), sec)
PH = re.compile(r'\{\d+\}')
WS = ' \n\t'
def fr_typo(s):
    parts = TAG.split(s); out = []
    for j, part in enumerate(parts):
        if part and not TAG.fullmatch(part):
            part = re.sub(r' ([!?;:»])', ' \\1', part)
            part = part.replace('« ', '« ')
            if j > 0 and part[:1] in '!?;:' and parts[j - 1].startswith('</'): part = ' ' + part
        out.append(part)
    return ''.join(out)
def rebuild(en, trs, lang):
    it = iter(trs); res = []
    for part in TAG.split(en):
        if part and not TAG.fullmatch(part) and LET.search(part):
            lead = part[:len(part) - len(part.lstrip(WS))]; trail = part[len(part.rstrip(WS)):]
            t = next(it)
            if t.startswith('⌫'): t, lead = t[1:], ''
            t = t.strip(WS)
            if lang == 'ja': lead = lead if '\n' in lead else ''; trail = trail if '\n' in trail else ''
            res.append(lead + t + trail)
        else:
            res.append(part)
    rest = list(it); assert not rest, rest
    out = ''.join(res)
    return fr_typo(out) if lang == 'fr' else out
errs = []
PHOLD = {'de': 'z. B. Alex', 'fr': 'Ex.\u00a0: Alex', 'es': 'Ej.: Alex', 'pt': 'Ex.: Alex', 'ja': '例：ゆうき'}   # nome d'esempio nel Profilo (dentro il tag, che la verifica lascia uguale all'inglese)
def check(where, en, got, lang):
    if sorted(PH.findall(en)) != sorted(PH.findall(got)): errs.append(f'{lang} {where}: {{n}} diversi: {PH.findall(en)} → {PH.findall(got)} | {got[:90]}')
    if TAG.findall(en) != TAG.findall(got): errs.append(f'{lang} {where}: tag diversi | {got[:90]}')
for L, lang in enumerate(LANGS):
    D, miss = {}, []
    for i, k, en in REF:
        n = len(pieces(en))
        if n == 0: continue
        tr = T.get(i)
        if tr is None: miss.append(i); continue
        v = tr[L]; v = v if isinstance(v, list) else [v]
        if len(v) != n: errs.append(f'{lang} {i}: {len(v)} pezzi, ne servono {n}: {v}'); continue
        got = rebuild(en, v, lang); check(i, en, got, lang); D[k] = got.replace('placeholder="E.g. Alex"', f'placeholder="{PHOLD[lang]}"')
    for k, tr in EXTRA.items():
        D[k] = fr_typo(tr[L]) if lang == 'fr' else tr[L]
    def table(sec, src):
        ref = other(sec); assert len(ref) == len(src), (sec, len(ref), len(src)); out = {}
        for (i, k, en), tr in zip(ref, src):
            v = tr[L]; v = fr_typo(v) if lang == 'fr' else v
            check(f'{sec} {i}', en, v, lang); out[k] = v
        return out
    H = table('V3_EN_HINTS', tr5.HINTS)
    PIE = {k: D[k] for i, k, en in REF if 21 <= i <= 32}
    PL = table('V3_EN_PLUR', tr5.PLUR); NM = table('V3_EN_NAMES', tr5.NAMES)
    PLA = table('V3_EN_PLACES', tr5.PLACES); TH = table('V3_EN_THEMES', tr5.THEMES)
    X = 'V3_' + lang.upper() + '_'
    js = f'/* Stelladrop — vocabolario {NAMES[lang]} (10/12/2026). Chiave = testo italiano esatto (con {{0}}, {{1}} al posto dei valori). Lo usa lingua.js;\n   le frasi che mancano (menu di prova) restano in inglese. Generato da v3/tools/lingue/build.py: le correzioni vanno fatte là (tr1–tr5.py). */\n'
    for name, obj in (('DICT', D), ('HINTS', H), ('PIECES', PIE), ('PLUR', PL), ('NAMES', NM), ('PLACES', PLA), ('THEMES', TH)):
        js += f'window.{X}{name} = ' + json.dumps(obj, ensure_ascii=False, indent=0) + ';\n'
    js += f'window.{X}FMT = ' + tr5.FMT[lang] + ';\n'
    open(os.path.join(V3, f'lingua_{lang}.js'), 'w', encoding='utf-8').write(js)
    print(lang, len(D), 'frasi,', len(H), 'suggerimenti,', len(NM), 'nomi;', 'in inglese:', len(miss), miss if lang == 'de' else '')
print('\n'.join(errs) if errs else 'nessun errore')
