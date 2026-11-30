#!/usr/bin/env python3
"""Lettres accentuées en DEMI-LARGEUR : le moteur mesure la largeur des glyphes de la police
« hankaku » (cases ASCII de 16x32 px) dans les pixels, alors que les cases « zenkaku » ont une largeur
fixe (32 px) -> trous autour des accents. On redessine donc les accents dans des cases ASCII inutilisées
(# & [ ] " = ~ * $ @ \\ _ | ; DEL 0x80 `) des polices hankaku.dds, sd/hankaku.dds, sd/hankaka.dds,
sd/hankakb.dds. Pur Python (pas de PIL). La table HANKAKU est dans codes.py.
usage : python3 hankaku.py [entrée font.par] [sortie font.par] [--png dossier]"""
import sys, os, struct, math
import par
from codes import HANKAKU

TEX = ['hankaku.dds', 'sd/hankaku.dds', 'sd/hankaka.dds', 'sd/hankakb.dds']
W, H, CW, CH = 256, 512, 16, 32
SS = 4

# ---------- DXT5 ----------
def alpha_pal(a0, a1):
    if a0 > a1: return [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
    return [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]

def decode(d):
    out = bytearray(W * H); o = 128
    for by in range(0, H, 4):
        for bx in range(0, W, 4):
            pal = alpha_pal(d[o], d[o + 1]); bits = int.from_bytes(d[o + 2:o + 8], 'little')
            for i in range(16): out[(by + i // 4) * W + bx + i % 4] = pal[(bits >> (3 * i)) & 7]
            o += 16
    return out

def encode_block(px):
    a0, a1 = max(px), min(px)
    if a0 == a1:
        return bytes([a0, a0]) + b'\0' * 6
    pal = alpha_pal(a0, a1); bits = 0
    for i, v in enumerate(px):
        k = min(range(8), key=lambda j: abs(pal[j] - v)); bits |= k << (3 * i)
    return bytes([a0, a1]) + bits.to_bytes(6, 'little')

WHITE = b'\xff\xff\xff\xff\x00\x00\x00\x00'

def write_cell(d, code, glyph):
    k = code - 0x20; cx, cy = (k % 16) * CW, (k // 16) * CH
    nbx = W // 4
    for by in range(CH // 4):
        for bx in range(CW // 4):
            px = [glyph[(by * 4 + i // 4) * CW + bx * 4 + i % 4] for i in range(16)]
            bi = ((cy // 4) + by) * nbx + (cx // 4) + bx
            o = 128 + 16 * bi
            d[o:o + 8] = encode_block(px)
            if max(px) == 0:
                d[o + 8:o + 16] = b'\0' * 8                      # bloc vide : noir (comme l'original)
            else:                                                # blanc sur l'encre, noir ailleurs
                idx = 0
                for i, v in enumerate(px):
                    if v == 0: idx |= 1 << (2 * i)
                d[o + 8:o + 16] = b'\xff\xff\x00\x00' + idx.to_bytes(4, 'little')

def cell(a, code):
    k = code - 0x20; cx, cy = (k % 16) * CW, (k // 16) * CH
    return [a[(cy + y) * W + cx + x] for y in range(CH) for x in range(CW)]

def bbox(g, thr=80):
    pts = [(i % CW, i // CW) for i, v in enumerate(g) if v > thr]
    if not pts: return None
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)

# ---------- dessin anticrénelé ----------
def seg_dist(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / L))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))

def render(shapes):
    """shapes : liste de ('seg', x0,y0,x1,y1, demi-épaisseur) / ('dot', x,y,r) en pixels -> alpha 0..255"""
    out = [0] * (CW * CH)
    for y in range(CH):
        for x in range(CW):
            n = 0
            for sy in range(SS):
                for sx in range(SS):
                    px, py = x + (sx + .5) / SS, y + (sy + .5) / SS
                    for s in shapes:
                        if s[0] == 'seg' and seg_dist(px, py, *s[1:5]) <= s[5]: n += 1; break
                        if s[0] == 'dot' and math.hypot(px - s[1], py - s[2]) <= s[3]: n += 1; break
            out[y * CW + x] = 255 * n // (SS * SS)
    return out

def lighter(*gs): return [max(v) for v in zip(*gs)]

def shift_scale(g, y0, y1, ny0, ny1, sx=1.0, dx=0):
    """déplace les lignes y0..y1 vers ny0..ny1 (et échelle horizontale sx autour du centre + dx)"""
    out = [0] * (CW * CH)
    for ny in range(ny0, ny1 + 1):
        fy = y0 + (ny - ny0 + .5) * (y1 - y0 + 1) / (ny1 - ny0 + 1) - .5
        for nx in range(CW):
            fx = (nx - dx - CW / 2 + .5) / sx + CW / 2 - .5
            # bilinéaire
            x0, yy0 = int(math.floor(fx)), int(math.floor(fy)); tx, ty = fx - x0, fy - yy0
            v = 0
            for (xx, yy, w) in ((x0, yy0, (1 - tx) * (1 - ty)), (x0 + 1, yy0, tx * (1 - ty)),
                                (x0, yy0 + 1, (1 - tx) * ty), (x0 + 1, yy0 + 1, tx * ty)):
                if 0 <= xx < CW and y0 <= yy <= y1: v += w * g[yy * CW + xx]
            out[ny * CW + nx] = min(255, int(v + .5))
    return out

def stem(a):
    """épaisseur du trait (fût du l) en pixels"""
    g = cell(a, ord('l')); b = bbox(g)
    y = (b[2] + b[3]) // 2
    return max(1.4, sum(v for v in g[y * CW:(y + 1) * CW]) / 255)

def make_glyph(a, ch):
    t = stem(a) / 2 * 0.95
    import unicodedata
    if ch in '«»':
        e = cell(a, ord('e')); be = bbox(e)
        ym = (be[2] + be[3]) / 2 + .5; hh = 2.6
        sh = []
        for x in (4.5, 9.5):
            if ch == '«': sh += [('seg', x + 2.2, ym - hh, x, ym, t), ('seg', x, ym, x + 2.2, ym + hh, t)]
            else: sh += [('seg', x - .2, ym - hh, x + 2, ym, t), ('seg', x + 2, ym, x - .2, ym + hh, t)]
        return render(sh)
    if ch in 'œ':
        o, e = cell(a, ord('o')), cell(a, ord('e')); bo, be = bbox(o), bbox(e)
        wo, we = bo[1] - bo[0] + 1, be[1] - be[0] + 1
        s = min(1.0, 14.0 / (wo + we - 2))
        # recadre o à gauche, e à droite
        go = shift_scale(o, 0, CH - 1, 0, CH - 1, s, dx=1 + (wo * s) / 2 - (bo[0] + bo[1] + 1) / 2 * s - (CW / 2) * (1 - s) - 0)
        ge = shift_scale(e, 0, CH - 1, 0, CH - 1, s, dx=0)
        # placement explicite : o occupe [1, 1+wo*s), e commence à 1+wo*s-1
        def place(g, b, x_left):
            out = [0] * (CW * CH)
            sc = shift_scale(g, 0, CH - 1, 0, CH - 1, s, dx=0)
            bb = bbox(sc) or b
            off = int(round(x_left - bb[0]))
            for y in range(CH):
                for x in range(CW):
                    xx = x - off
                    if 0 <= xx < CW: out[y * CW + x] = sc[y * CW + xx]
            return out
        p1 = place(o, bo, 1); b1 = bbox(p1)
        p2 = place(e, be, b1[1] - 1)
        return lighter(p1, p2)
    base, acc = unicodedata.normalize('NFD', ch)[0], unicodedata.normalize('NFD', ch)[1:]
    g = cell(a, ord(base)); b = bbox(g)
    if base == 'i':   # i sans point : on efface tout ce qui est au-dessus de la hauteur d'x
        xh = bbox(cell(a, ord('x')))[2]
        g = [0 if (i // CW) < xh - 1 else v for i, v in enumerate(g)]; b = bbox(g)
    cx = (b[0] + b[1] + 1) / 2
    if base == 'i': cx = b[0] + (b[1] - b[0] + 1) / 2 - (0.5 if b[1] - b[0] > 3 else 0)
    cap = base.isupper()
    top = b[2]
    if cap and acc != '̧':
        # majuscule : on la tasse vers le bas pour laisser 5-6 px à l'accent
        ny0 = 7
        g = shift_scale(g, b[2], b[3], ny0, b[3]); top = ny0
    sh = []
    y1 = top - 2.0          # bas de l'accent
    y0 = max(0.8, y1 - (4.2 if not cap else 4.0))   # haut de l'accent
    if acc == '́':   # aigu
        sh = [('seg', cx - 1.3, y1, cx + 1.8, y0, t)]
    elif acc == '̀':  # grave
        sh = [('seg', cx - 1.8, y0, cx + 1.3, y1, t)]
    elif acc == '̂':  # circonflexe
        w = 3.0 if not cap else 3.4
        sh = [('seg', cx - w, y1, cx, y0, t), ('seg', cx, y0, cx + w, y1, t)]
    elif acc == '̈':  # tréma
        r = max(1.15, t * 1.15); ym = (y0 + y1) / 2 + .6
        sh = [('dot', cx - 2.6, ym, r), ('dot', cx + 2.6, ym, r)]
    elif acc == '̧':  # cédille
        yb = b[3] + .5
        sh = [('seg', cx, yb - .5, cx - .3, yb + 1.6, t * .9), ('seg', cx - .3, yb + 1.6, cx + 1.6, yb + 2.6, t * .9),
              ('seg', cx + 1.6, yb + 2.6, cx - 1.4, yb + 4.0, t * .9)]
    return lighter(g, render(sh))

def png(path, w, h, px):
    import zlib
    raw = b''.join(b'\0' + bytes(px[y * w:(y + 1) * w]) for y in range(h))
    def chunk(t, data): c = struct.pack('>I', len(data)) + t + data; return c + struct.pack('>I', zlib.crc32(t + data))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))

def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    src = args[0] if args else 'font.par'; dst = args[1] if len(args) > 1 else 'font.par'
    pngdir = sys.argv[sys.argv.index('--png') + 1] if '--png' in sys.argv else None
    p = par.Par(open(src, 'rb').read())
    rep = {}
    for n in TEX:
        d = bytearray(p.read(p.paths.index(n)))
        a = decode(d)
        for ch, code in HANKAKU.items():
            write_cell(d, code, make_glyph(a, ch))
        rep[n] = bytes(d)
        if pngdir:
            png(os.path.join(pngdir, n.replace('/', '_') + '.png'), W, H, decode(d))
    open(dst, 'wb').write(par.rebuild(p, rep))
    print('%d glyphes x %d polices -> %s' % (len(HANKAKU), len(TEX), dst))

if __name__ == '__main__':
    main()
