# Immagini della scheda in tedesco, francese, spagnolo, portoghese e giapponese: titolo in alto e schermata del gioco sotto,
# su cielo e prato come l'icona (stesso stile delle immagini italiane e inglesi del 6/12). Uso: python3 tools/scheda_immagini/componi.py de fr ...
# Escono iphone_ (1290×2796) e ipad_ (2048×2732) per tools/asc/scheda/, play_ (1080×1920) per tools/play/. Giapponese: Noto Sans CJK JP Black.
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, sys
NUN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Nunito-Black.ttf')
JP = ('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', 0)
RAW = '/tmp/scheda'
OUT = '/tmp/scheda/out'; os.makedirs(OUT, exist_ok=True)
N = ' '
# ordine delle 5 immagini: livello, puzzle, novità, livello vinto, Scalata. Nel giapponese «|» è dove si può andare a capo.
TIT = {
    'de': ['Verbinden und gewinnen!', 'Vervollständige die Puzzles', 'Immer neue Herausforderungen', '800 Level warten auf dich', 'Monatsaufstieg voller Belohnungen'],
    'fr': [f'Fusionne et gagne{N}!', 'Complète les puzzles', 'Toujours de nouveaux défis', '800 niveaux à réussir', "Gravis l'Ascension du mois"],
    'es': ['¡Fusiona y gana!', 'Completa los puzles', 'Siempre nuevos desafíos', '800 niveles por superar', 'Sube la Escalada del mes'],
    'pt': ['Junte e vença!', 'Complete os quebra-cabeças', 'Sempre novos desafios', '800 fases para vencer', 'Suba a Escalada do mês'],
    'ja': ['合体して|勝とう！', 'パズルを|完成させよう', '次々に|新しいチャレンジ', '800ステージに|挑戦', '今月のクライムを|のぼろう'],
}
SHOTS = ['livello', 'puzzle', 'novita', 'vinto', 'scalata']


def bg(w, h):
    im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
    stops = [(0, (63, 78, 214)), (.45, (96, 156, 240)), (.78, (150, 210, 120)), (1, (88, 170, 70))]
    for y in range(h):
        t = y / (h - 1)
        for k in range(len(stops) - 1):
            if stops[k][0] <= t <= stops[k + 1][0]:
                a, b = stops[k], stops[k + 1]; u = (t - a[0]) / (b[0] - a[0]); c = tuple(int(a[1][i] + (b[1][i] - a[1][i]) * u) for i in range(3)); break
        d.line([(0, y), (w, y)], fill=c)
    glow = Image.new('L', (w, h), 0); ImageDraw.Draw(glow).ellipse([w * .1, -h * .08, w * .9, h * .28], fill=150)
    im.paste(Image.new('RGB', (w, h), (255, 236, 150)), (0, 0), glow.filter(ImageFilter.GaussianBlur(w * .08)))
    return im


def font(lang, size):
    return ImageFont.truetype(JP[0], size, index=JP[1]) if lang == 'ja' else ImageFont.truetype(NUN, size)


def title(im, text, top, maxw, size, lang):
    d = ImageDraw.Draw(im)
    sep, glue = ('|', '') if lang == 'ja' else (' ', ' ')   # solo gli spazi normali: lo spazio fisso del francese tiene unito il «!»
    while True:
        f = font(lang, size); words = text.split(sep); lines = ['']
        for wd in words:
            t = (lines[-1] + glue + wd) if lines[-1] else wd
            if d.textlength(t, font=f) <= maxw: lines[-1] = t
            else: lines.append(wd)
        if len(lines) <= 2 and all(d.textlength(l, font=f) <= maxw for l in lines): break
        size -= 4
    y = top; sw = max(4, size // 9)
    for l in lines:
        w = d.textlength(l, font=f); x = (im.size[0] - w) / 2
        d.text((x, y + size * .08), l, font=f, fill=(40, 20, 60), stroke_width=sw, stroke_fill=(40, 20, 60))
        d.text((x, y), l, font=f, fill=(255, 214, 58), stroke_width=sw, stroke_fill=(110, 45, 10))
        y += int(size * (1.22 if lang == 'ja' else 1.12))
    return y, size


def frame(shot, w):
    h = int(shot.size[1] * w / shot.size[0]); s = shot.resize((w, h), Image.LANCZOS)
    r = int(w * .06); m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
    out = Image.new('RGBA', (w + 24, h + 24), (0, 0, 0, 0)); bd = Image.new('L', (w + 24, h + 24), 0)
    ImageDraw.Draw(bd).rounded_rectangle([0, 0, w + 23, h + 23], r + 12, fill=255)
    out.paste(Image.new('RGBA', (w + 24, h + 24), (255, 255, 255, 255)), (0, 0), bd); out.paste(s, (12, 12), m)
    return out


def make(raw, text, W, H, frac, lang):
    im = bg(W, H); ty, fs = title(im, text, int(H * .035), W * .9, int(W * .105), lang)
    shot = Image.open(raw).convert('RGB'); room = H - ty - int(H * .03)
    w = int(W * frac); h = int(shot.size[1] * w / shot.size[0])
    if h > room: w = int(w * room / h)
    fr = frame(shot, w)
    sh = Image.new('RGBA', fr.size, (0, 0, 0, 0)); sh.putalpha(fr.split()[3].point(lambda a: a * .35)); sh = sh.filter(ImageFilter.GaussianBlur(20))
    x = (W - fr.size[0]) // 2; y = ty + int(H * .012)
    im.paste(sh, (x + 10, y + 18), sh); im.paste(fr, (x, y), fr)
    return im, fs


langs = sys.argv[1:] or list(TIT)
for lang in langs:
    for k, (n, t) in enumerate(zip(SHOTS, TIT[lang]), 1):
        for kind, raw, W, H, frac in (('iphone', 'phone', 1290, 2796, .86), ('ipad', 'ipad', 2048, 2732, .80), ('play', 'phone', 1080, 1920, .70)):
            im, fs = make(f'{RAW}/raw_{lang}_{raw}_{n}.png', t, W, H, frac, lang)
            im.save(f'{OUT}/{kind}_{lang}_{k}.jpg', quality=90)
            if kind == 'iphone': print(lang, k, n, 'titolo', fs, 'px')
print(len(os.listdir(OUT)), 'file')
