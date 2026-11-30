"""Redessine en français les cartons de lieux/temps (picture/*.dds).
usage : PYTHONPATH=libs python3 images.py [apercu]  -> images_fr/bin/picture/*.dds"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser('~/.local/share/kenzan-port/translation/USRDIR/bin/picture')
OUT = os.path.join(HERE, 'images_fr/bin/picture')
FONT = os.path.join(HERE, 'polices/KaushanScript-Regular.ttf')
T = {
 'area_gakekaidou': ['Chemin de la falaise'],
 'area_kawakaidou': ['Chemin de la rivière'],
 'area_rindo': ['Chemin forestier'],
 'area_sandou': ['Chemin de montagne'],
 'area_tanbo': ['Chemin de campagne'],
 'time_1600_1020': ['Quelques jours plus tard', 'Nuit du 20 octobre', '1600'],
 'time_1600mimasaka': ["Début de l'été 1600", 'Province de Mimasaka'],
 'time_1605again': ['Quatre ans plus tard', '1605'],
 'time_1weekafter': ['Une semaine plus tard'],
 'time_1yearafter': ['Un an plus tard'],
 'time_again1605': ['1605'],
 'time_itiro_nagato': ['En route vers la', 'province de Nagato'],
 'time_jyunengo': ['Dix ans plus tard'],
 'time_nagato_simo': ['Quelques jours plus tard', 'Au large de la', 'province de Nagato'],
 'time_nextmorning': ['Le lendemain matin'],
 'time_sujitugo': ['Quelques jours plus tard'],
 'time_yamato': ['Village de Yagyu', 'Province de Yamato'],
 'time_yosioka': ['Quelques semaines plus tard', 'Dojo Yoshioka'],
}
def render(key, lines):
    src = Image.open(os.path.join(SRC, '2d_mn_%s.dds' % key)).convert('RGBA')
    W, H = src.size
    x0, y0, x1, y1 = src.getbbox()
    n = len(lines)
    lh = (y1 - y0) / n                     # hauteur d'une ligne d'origine
    size = int(lh * 0.95)
    while True:
        f = ImageFont.truetype(FONT, size)
        ws = [f.getbbox(l)[2] - f.getbbox(l)[0] for l in lines]
        if max(ws) <= W - 40 or size < 20: break
        size -= 2
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    stroke = max(2, size // 22)
    bw = max(ws)
    right = min(x1, W - 20)
    left = max(20, right - bw)
    for i, (l, w) in enumerate(zip(lines, ws)):
        bb = f.getbbox(l)
        x = left + (bw - w) / 2 - bb[0] if n > 1 else right - w - bb[0]
        y = y0 + i * lh + (lh - (bb[3] - bb[1])) / 2 - bb[1]
        d.text((x, y), l, font=f, fill=(255, 255, 255, 255), stroke_width=stroke, stroke_fill=(20, 20, 20, 255))
    sh = img.split()[3].filter(ImageFilter.GaussianBlur(4)).point(lambda a: a * 0.5)
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shadow.putalpha(sh)
    return Image.alpha_composite(shadow, img)

os.makedirs(OUT, exist_ok=True)
sheet = Image.new('RGBA', (2048, 300 * len(T)), (60, 60, 90, 255)) if 'apercu' in sys.argv else None
for i, (k, lines) in enumerate(T.items()):
    im = render(k, lines)
    im.save(os.path.join(OUT, '2d_mn_%s.dds' % k), pixel_format='DXT5')
    p = os.path.join(OUT, '2d_mn_%s.dds' % k)
    hdr = open(os.path.join(SRC, '2d_mn_%s.dds' % k), 'rb').read(128)
    body = open(p, 'rb').read()
    assert len(body) == os.path.getsize(os.path.join(SRC, '2d_mn_%s.dds' % k))
    open(p, 'wb').write(hdr + body[128:])      # en-tête d'origine (format identique)
    if sheet: sheet.alpha_composite(im.crop((0, 0, 2048, 300)), (0, i * 300))
if sheet:
    sheet.resize((1024, sheet.height // 2)).save(os.path.join(os.environ.get('TMPD', '/tmp'), 'apercu_images.png'))
print('%d images écrites dans %s' % (len(T), OUT))
