#!/usr/bin/env python3
"""Lettres accentuées françaises dans la police pleine largeur « zenkaku8182 » (codes Shift-JIS
0x81xx / 0x82xx ; 16 colonnes de 32 px, 24 lignes de 512/24 px). Les lettres sont placées sur des
codes Shift-JIS inutilisés ; CODES est partagé avec l'encodeur de texte (fr.py)."""
import unicodedata
from PIL import Image, ImageDraw, ImageChops

from codes import LETTERS, FREE, CODES
ASCII_FW = lambda ch: 0x8260 + ord(ch) - 0x41 if ch.isupper() else 0x8281 + ord(ch) - 0x61

CW = 32
SS = 4

def cell_box(code):
    idx = ((code >> 8) - 0x81) * 192 + (code & 0xFF) - 0x40
    r, c = divmod(idx, 16)
    return (c * CW, int(r * 512 / 24 + 0.5), c * CW + CW, int((r + 1) * 512 / 24 + 0.5))

def get(a, code):
    return a.crop(cell_box(code))

def bbox_x(g):
    b = g.point(lambda v: 255 if v > 80 else 0).getbbox()
    return (b[0], b[2] - 1) if b else (10, 21)

def mask(h, fn):
    big = Image.new('L', (CW * SS, h * SS), 0)
    fn(ImageDraw.Draw(big), SS)
    return big.resize((CW, h), Image.LANCZOS)

def make(a):
    H = cell_box(0x8260)[3] - cell_box(0x8260)[1]
    w = int(2.0 * SS)
    out = {}
    for ch in LETTERS:
        cap = ch.isupper()
        if ch in 'œŒæÆ':
            p1, p2 = ('O', 'E') if ch == 'Œ' else ('o', 'e') if ch == 'œ' else ('A', 'E') if ch == 'Æ' else ('a', 'e')
            g1, g2 = get(a, ASCII_FW(p1)), get(a, ASCII_FW(p2))
            x10, x11 = bbox_x(g1); x20, x21 = bbox_x(g2)
            q1 = g1.crop((x10, 0, x11 + 1, H)); q2 = g2.crop((x20, 0, x21 + 1, H))
            tot = q1.width + q2.width - 2
            s = min(1.0, 28 / tot)
            q1 = q1.resize((max(1, round(q1.width * s)), H), Image.LANCZOS)
            q2 = q2.resize((max(1, round(q2.width * s)), H), Image.LANCZOS)
            m = Image.new('L', (CW, H), 0)
            x = (CW - (q1.width + q2.width - 2)) // 2
            m1 = Image.new('L', (CW, H), 0); m1.paste(q1, (x, 0))
            m2 = Image.new('L', (CW, H), 0); m2.paste(q2, (x + q1.width - 2, 0))
            out[ch] = ImageChops.lighter(m1, m2); continue
        base_ch = unicodedata.normalize('NFD', ch)[0]
        accent = unicodedata.normalize('NFD', ch)[1]
        base = get(a, ASCII_FW(base_ch))
        if base_ch == 'i':
            base = base.copy(); ImageDraw.Draw(base).rectangle([0, 0, CW, 5], fill=0)   # i sans point
        if cap and accent != '̧':
            body = base.crop((0, 1, CW, 18)).resize((CW, 13), Image.LANCZOS)
            base = Image.new('L', (CW, H), 0); base.paste(body, (0, 5))
        x0, x1 = bbox_x(base)
        cx = (x0 + x1 + 1) / 2
        if base_ch in 'i': cx = (x0 + x1 + 1) / 2
        top, bot = (0.6, 4.2) if cap else (1.2, 5.0)
        if accent == '́':      # aigu
            m = mask(H, lambda d, s: d.line([((cx - 1.6) * s, bot * s), ((cx + 2.2) * s, top * s)], fill=255, width=w))
        elif accent == '̀':    # grave
            m = mask(H, lambda d, s: d.line([((cx - 2.2) * s, top * s), ((cx + 1.6) * s, bot * s)], fill=255, width=w))
        elif accent == '̂':    # circonflexe
            m = mask(H, lambda d, s: d.line([((cx - 3.4) * s, bot * s), (cx * s, top * s), ((cx + 3.4) * s, bot * s)],
                                            fill=255, width=w, joint='curve'))
        elif accent == '̈':    # tréma
            yc = (top + bot) / 2
            def dots(d, s):
                for dx in (-3.2, 3.2):
                    d.ellipse([((cx + dx) - 1.4) * s, (yc - 1.4) * s, ((cx + dx) + 1.4) * s, (yc + 1.4) * s], fill=255)
            m = mask(H, dots)
        elif accent == '̧':    # cédille
            def hook(d, s):
                d.line([(cx * s, 16.5 * s), ((cx + 0.4) * s, 18.2 * s), ((cx + 2.4) * s, 19.0 * s),
                        ((cx + 0.8) * s, 20.6 * s), ((cx - 1.8) * s, 20.6 * s)], fill=255, width=int(1.6 * SS), joint='curve')
            m = mask(H, hook)
        out[ch] = ImageChops.lighter(base, m)
    return out

def apply(img):
    im = img.copy()
    a = im.split()[3]
    for ch, g in make(a).items():
        x0, y0, x1, y1 = cell_box(CODES[ch])
        tile = Image.new('RGBA', (x1 - x0, y1 - y0), (255, 255, 255, 0))
        tile.putalpha(g.crop((0, 0, x1 - x0, y1 - y0)))
        im.paste(tile, (x0, y0))
    return im
