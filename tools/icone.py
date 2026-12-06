"""Icone e schermate d'avvio dall'icona dell'utente (6/12/2026, rifatto per «Stelladrop»).
Uso: python3 tools/icone.py percorso/icona.png   (quadrata, almeno 1024 px, sfondo pieno fino ai bordi)
- iPhone/iPad: AppIcon 1024 (iOS arrotonda da solo) e splash 2732 verde con l'icona al 30%
- sito: icon-512, icon-192, apple-touch-icon (180)
- Android: ic_launcher (quadrato arrotondato), ic_launcher_round (cerchio), ic_launcher_foreground (icona adattiva:
  l'icona a 60 dp su 108, con intorno il suo cielo e il suo prato sfumati, così il nome non viene tagliato) e splash verdi."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = Image.open(sys.argv[1]).convert('RGB')
W = src.width
GREEN = (143, 207, 106)                                               # #8fcf6a, colore di avvio dell'app
fit = lambda n: src.resize((n, n), Image.LANCZOS)


def rounded(n, rad=0.18):
    m = Image.new('L', (n * 4, n * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, n * 4 - 1, n * 4 - 1), radius=int(n * 4 * rad), fill=255)
    return m.resize((n, n), Image.LANCZOS)


def circle(n):
    m = Image.new('L', (n * 4, n * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, n * 4 - 1, n * 4 - 1), fill=255)
    return m.resize((n, n), Image.LANCZOS)


def save(img, rel):
    p = os.path.join(R, rel); img.save(p, optimize=True); print(rel, img.size)


# iOS e sito
save(fit(1024), 'ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png')
save(fit(512), 'icon-512.png'); save(fit(192), 'icon-192.png'); save(fit(180), 'apple-touch-icon.png')


def splash(w, h):
    s = Image.new('RGB', (w, h), GREEN); n = round(min(w, h) * 0.3)
    s.paste(fit(n), ((w - n) // 2, (h - n) // 2), rounded(n)); return s


for f in ['splash-2732x2732.png', 'splash-2732x2732-1.png', 'splash-2732x2732-2.png']:
    save(splash(2732, 2732), 'ios/App/App/Assets.xcassets/Splash.imageset/' + f)

# Android
RES = 'android/app/src/main/res/'
DPI = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
a = np.asarray(src).astype(float)
EDGE = np.concatenate([a[:, : W // 12], a[:, -W // 12:]], 1).mean(1)        # colore dei bordi riga per riga: cielo, orizzonte, prato


def foreground(n):
    k = round(n * 60 / 108); off = (n - k) / 2
    rows = np.clip(((np.arange(n) - off) / k * W).astype(int), 0, W - 1)
    bg = Image.fromarray(EDGE[rows][:, None, :].repeat(n, 1).astype('uint8')).filter(ImageFilter.GaussianBlur(n / 80))
    ic = fit(k); m = Image.new('L', (k, k), 0); e = max(2, k // 14)
    ImageDraw.Draw(m).rectangle((e, e, k - 1 - e, k - 1 - e), fill=255); m = m.filter(ImageFilter.GaussianBlur(e / 1.6))
    bg.paste(ic, (round(off), round(off)), m); return bg


for d, f in DPI.items():
    n = round(48 * f)
    ic = Image.new('RGBA', (n, n), (0, 0, 0, 0)); ic.paste(fit(n), (0, 0), rounded(n)); save(ic, f'{RES}mipmap-{d}/ic_launcher.png')
    rd = Image.new('RGBA', (n, n), (0, 0, 0, 0)); rd.paste(fit(n), (0, 0), circle(n)); save(rd, f'{RES}mipmap-{d}/ic_launcher_round.png')
    save(foreground(round(108 * f)), f'{RES}mipmap-{d}/ic_launcher_foreground.png')
SPL = {'drawable': (480, 320)}
for d, f in [('mdpi', 1), ('hdpi', 1.5), ('xhdpi', 2), ('xxhdpi', 3), ('xxxhdpi', 4)]:
    pw, ph = {'mdpi': (320, 480), 'hdpi': (480, 800), 'xhdpi': (720, 1280), 'xxhdpi': (960, 1600), 'xxxhdpi': (1280, 1920)}[d]
    SPL['drawable-port-' + d] = (pw, ph); SPL['drawable-land-' + d] = (ph, pw)
for d, (w, h) in SPL.items():
    save(splash(w, h), f'{RES}{d}/splash.png')
