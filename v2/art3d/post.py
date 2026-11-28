"""Rifinitura delle icone 3D: inquadratura uguale per tutte, ombra morbida sotto, alone per i pezzi «delle stelle».
Uso: python post.py RAW_DIR OUT_DIR [SIZE]"""
import sys, os, json, math, glob
from PIL import Image, ImageFilter, ImageDraw, ImageChops

def finish(raw, opts, S=512):
    im = Image.open(raw).convert('RGBA')
    a = im.split()[3]; bb = a.point(lambda v: 255 if v > 8 else 0).getbbox()
    im = im.crop(bb); w, h = im.size
    k = min(0.80 * S / w, 0.76 * S / h); im = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS); w, h = im.size
    x, bottom = (S - w) // 2, round(0.885 * S); y = bottom - h
    out = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    if opts.get('glow'):
        g = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
        col = tuple(int(opts['glow'].lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
        cx, cy, r = S / 2, y + h * 0.42, max(w, h) * 0.52
        for i in range(30, 0, -1):
            rr = r * i / 30; d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col + (int(150 * (1 - i / 30) ** 1.4),))
        out.alpha_composite(g.filter(ImageFilter.GaussianBlur(S * 0.03)))
    sh = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    sw = w * 0.42; shh = max(6, S * 0.045)
    d.ellipse((S / 2 - sw, bottom - shh * 0.75, S / 2 + sw, bottom + shh * 0.75), fill=(40, 26, 14, 115))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(S * 0.018)))
    out.alpha_composite(im, (x, y))
    if opts.get('sparkles'):
        d = ImageDraw.Draw(out)
        for fx, fy, s in [(0.13, 0.2, 0.045), (0.88, 0.16, 0.05), (0.86, 0.7, 0.035), (0.12, 0.66, 0.03)]:
            cx, cy, r = fx * S, fy * S, s * S; q = r * 0.22
            pts = [(cx, cy - r), (cx + q, cy - q), (cx + r, cy), (cx + q, cy + q), (cx, cy + r), (cx - q, cy + q), (cx - r, cy), (cx - q, cy - q)]
            d.polygon(pts, fill=(255, 250, 215, 235))
    return out

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; S = int(sys.argv[3]) if len(sys.argv) > 3 else 512
    os.makedirs(dst, exist_ok=True)
    for raw in sorted(glob.glob(os.path.join(src, '*.raw.png'))):
        k = os.path.basename(raw).split('.')[0]
        js = os.path.join(src, k + '.json'); opts = json.load(open(js)) if os.path.exists(js) else {}
        img = finish(raw, opts, S)
        img.save(os.path.join(dst, k + '.webp'), 'WEBP', quality=88, method=6)
        img.save(os.path.join(dst, k + '.png'))
        print('ok', k, os.path.getsize(os.path.join(dst, k + '.webp')))
