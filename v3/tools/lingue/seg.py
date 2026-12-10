"""Pezzi da tradurre: il testo fra i tag HTML che contiene lettere (i tag, i {n} fuori dal testo e gli spazi restano uguali)."""
import json, os, re, subprocess
EN = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'lingua_en.js')
TAG = re.compile(r'(<[^>]+>)')
LET = re.compile(r'[^\W\d_]', re.U)
def pieces(v):
    out = []
    for part in TAG.split(v):
        if not part or TAG.fullmatch(part): continue
        if LET.search(part): out.append(part.strip())
    return out
def rebuild(v, trs):
    """rimette le traduzioni nei pezzi di v (stesso ordine), con gli spazi di prima e dopo"""
    it = iter(trs); res = []
    for part in TAG.split(v):
        if part and not TAG.fullmatch(part) and LET.search(part):
            lead = part[:len(part) - len(part.lstrip())]; trail = part[len(part.rstrip()):]
            res.append(lead + next(it) + trail)
        else:
            res.append(part)
    rest = list(it); assert not rest, rest
    return ''.join(res)
def load():
    js = subprocess.run(['node', '-e', "global.window={};require(process.argv[1]);process.stdout.write(JSON.stringify(window))", EN], capture_output=True, text=True).stdout
    return json.loads(js)
