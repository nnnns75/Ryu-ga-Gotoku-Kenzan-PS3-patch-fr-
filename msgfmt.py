#!/usr/bin/env python3
"""Format .msg de Ryu ga Gotoku Kenzan! (wdr.par) : lecture et réécriture.

En-tête (big-endian) :
  0x10 u32  liste des sections  -> [u32 ptr groupes, u16 nb groupes]
  0x30 u32  positions (caméra/acteurs), 0x34 u16 nb
  0x3C u32  table des noms, 0x40 u16 nb (pointeurs u32 vers des chaînes)
Groupe (12 o) : u16, u16, u8, u8, u16 nb_sous, u32 ptr_sous
Sous-entrée (16 o) : u32 base_texte, u32 ptr_messages, u16 nb_messages, u8, u8, u32
Message (12 o) : u16 longueur, u8 nb_props, u8, u32 ptr_texte, u32 ptr_props
Propriété (16 o) : u8 type, u8 sous-type, ...  (position du texte en +4 pour certains types)
"""
import struct

U32 = lambda d, o: struct.unpack_from('>I', d, o)[0]
U16 = lambda d, o: struct.unpack_from('>H', d, o)[0]

# (type, sous-type) dont le mot +4 est une position dans le texte
POS_TYPES = None   # rempli par l'analyse ; None = tous sauf exceptions
NO_POS = {(2, 0x0b)}  # couleur : pas de position en +4

class Msg:
    def __init__(self, d):
        self.d = d
        self.msgs = []       # dicts : rec, len, nprops, text, props(list of offsets)
        self.subs = []
        sl = U32(d, 0x10)
        gptr, ng = U32(d, sl), U16(d, sl + 4)
        for g in range(ng):
            go = gptr + 12 * g
            nsub, sptr = U16(d, go + 6), U32(d, go + 8)
            for s in range(nsub):
                so = sptr + 16 * s
                base, mptr, nm = U32(d, so), U32(d, so + 4), U16(d, so + 8)
                self.subs.append(so)
                for m in range(nm):
                    mo = mptr + 12 * m
                    ln, npr, tp, pp = U16(d, mo), d[mo + 2], U32(d, mo + 4), U32(d, mo + 8)
                    text = d[tp:tp + ln]
                    props = [pp + 16 * k for k in range(npr)]
                    self.msgs.append(dict(rec=mo, len=ln, text=text, tptr=tp, props=props))
        self.names_ptr, self.nnames = U32(d, 0x3C), U16(d, 0x40)
        self.names = [U32(d, self.names_ptr + 4 * i) for i in range(self.nnames)]

    def name(self, i):
        o = self.names[i]
        return self.d[o:self.d.index(b'\0', o)]

    def prop_positions(self, m):
        """[(offset_prop, position)] des propriétés qui portent une position"""
        out = []
        for po in m['props']:
            t, st = self.d[po], self.d[po + 1]
            if (t, st) in NO_POS: continue
            out.append((po, U32(self.d, po + 4)))
        return out


def position_types(stats_ok):
    """types dont le mot +4 est toujours <= longueur dans le corpus (calculé une fois)"""
    return stats_ok

# Types dont le mot +4 est une position (toujours <= longueur du texte dans tout le corpus anglais),
# plus (1,0) = fin de message.
POS = {(1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (1, 6), (1, 7), (1, 8), (1, 11), (1, 12), (1, 17), (1, 24),
       (1, 25), (1, 26), (1, 40), (2, 1), (2, 2), (2, 6), (2, 7), (2, 8), (2, 10), (2, 12), (2, 14), (2, 18),
       (2, 19), (3, 0), (3, 1), (3, 2), (3, 3), (3, 4), (3, 5), (3, 7), (3, 9), (3, 10), (3, 11), (3, 13),
       (3, 14), (3, 15), (3, 16), (3, 18), (3, 19), (3, 20), (3, 21), (3, 23), (3, 27), (3, 28), (3, 30),
       (3, 32), (3, 33), (3, 34), (3, 35), (3, 36), (3, 37), (3, 38), (3, 42), (3, 66), (3, 68), (3, 71),
       (3, 73), (3, 74), (3, 75), (3, 76)}
# Propriétés qui délimitent un passage précis (couleur d'un mot...) : marquées {n} dans le texte à traduire
SPAN = {(2, 6), (2, 7), (2, 8), (2, 10)}


def _newlines(t):
    return [i for i, c in enumerate(t) if c == 10]


def vis(t):
    """décalages (octets) de chaque caractère visible : balises <...> ignorées, Shift-JIS = 1 caractère"""
    out, i, n = [], 0, len(t)
    while i < n:
        c = t[i]
        if c == 0x3C:
            j = t.find(b'>', i)
            if j != -1 and j - i < 64 and b'\n' not in t[i:j]:
                if t.startswith(b'<Sign:', i): out.append(i)     # icône de bouton = 1 caractère
                i = j + 1; continue
        out.append(i)
        i += 2 if (0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC) and i + 1 < n else 1
    return out


def flat(t):
    """texte visible, un octet par caractère (Shift-JIS -> 'X')"""
    v = vis(t)
    return bytes(t[o] if t[o] < 0x80 else 0x58 for o in v)


def remap(v, old, new, markers=None):
    """position v (en caractères visibles) dans le texte anglais old -> position dans new"""
    old, new = flat(old), flat(new)
    if old == new: return v
    L, N = len(old), len(new)
    if v == 0: return 0
    if v >= L: return N
    onl, nnl = _newlines(old), _newlines(new)
    if v in onl:
        k = onl.index(v)
        if k < len(nnl): return nnl[k]
    # proportionnel, dans la même ligne si possible, recalé après un espace ou une ponctuation
    line = sum(1 for p in onl if p < v)
    o0 = onl[line - 1] + 1 if line else 0
    o1 = onl[line] if line < len(onl) else L
    if line <= len(nnl):
        n0 = nnl[line - 1] + 1 if line else 0
        n1 = nnl[line] if line < len(nnl) else N
    else:
        n0, n1 = 0, N
        o0, o1 = 0, L
    x = n0 + round((v - o0) * (n1 - n0) / max(1, o1 - o0))
    x = max(n0, min(n1, x))
    # recaler sur une frontière de mot proche
    for dx in range(0, 6):
        for y in (x + dx, x - dx):
            if n0 <= y <= n1 and (y == n1 or y == n0 or new[y - 1:y] in (b' ', b'.', b',', b'!', b'?')):
                return y
    return x


def extract(d):
    """[(index, texte_avec_marqueurs)] ; noms : [(index, nom)]"""
    m = Msg(d)
    out = []
    for i, x in enumerate(m.msgs):
        spans = sorted({U32(d, po + 4) for po in x['props']
                        if (d[po], d[po + 1]) in SPAN and 0 < U32(d, po + 4) < len(vis(x['text']))}, reverse=True)
        t = x['text']
        vv = vis(t) + [len(t)]
        for k, p in enumerate(spans):
            o = vv[p] if p < len(vv) else len(t)
            t = t[:o] + b'{%d}' % p + t[o:]
        out.append((i, t))
    names = [(i, m.name(i)) for i in range(m.nnames)]
    return out, names


def rebuild(d, texts=None, names=None):
    """texts : {index_message: octets (avec marqueurs {p})} ; names : {index: octets}"""
    import re
    texts = texts or {}
    names = names or {}
    m = Msg(d)
    out = bytearray(d)
    t0 = min(x['tptr'] for x in m.msgs)
    # 1. texte de chaque message, dans l'ordre d'origine des pointeurs
    order = sorted(range(len(m.msgs)), key=lambda i: m.msgs[i]['tptr'])
    blob = bytearray()
    newptr, final = {}, {}
    seen = {}
    for i in order:
        x = m.msgs[i]
        if i in texts:
            raw = texts[i]
            marks = {}
            def take(mo):
                marks[int(mo.group(1))] = None
                return b'\0MARK' + mo.group(1) + b'\0'
            parts = re.split(rb'\{(\d+)\}', raw)
            t = bytearray(); mpos = {}
            for k, p in enumerate(parts):
                if k % 2: mpos[int(p)] = len(t)
                else: t += p
            t = bytes(t)
            vv = vis(t)
            mpos = {k: sum(1 for o in vv if o < b) for k, b in mpos.items()}
        else:
            t, mpos = x['text'], {}
        final[i] = (t, mpos)
        key = x['tptr']
        if key in seen and i not in texts and seen[key][1] == t:
            newptr[i] = seen[key][0]; continue
        newptr[i] = t0 + len(blob)
        seen[key] = (newptr[i], t)
        blob += t + b'\0'
    # fin du bloc de texte d'origine (jusqu'à la table des noms)
    old_end = m.names_ptr if m.nnames else len(d)
    tail_gap = d[max(x['tptr'] + x['len'] for x in m.msgs):old_end]   # nuls + alignement
    pad = len(tail_gap) - 1
    blob += b'\0' * max(0, pad)
    while (t0 + len(blob)) % 4 != old_end % 4: blob += b'\0'
    new_names_ptr = t0 + len(blob)
    # 2. table des noms + chaînes
    nt = bytearray(4 * m.nnames)
    strs = bytearray()
    base = new_names_ptr + 4 * m.nnames
    first = m.names[0] if m.nnames else 0
    for i in range(m.nnames):
        s = names.get(i, m.name(i))
        struct.pack_into('>I', nt, 4 * i, base + len(strs))
        strs += s + b'\0'
    old_tail = d[m.names[-1] + len(m.name(m.nnames - 1)) + 1:] if m.nnames else b''
    out = out[:t0] + blob + nt + strs + old_tail
    if m.nnames:
        struct.pack_into('>I', out, 0x3C, new_names_ptr)
    # 3. enregistrements des messages et positions
    for i, x in enumerate(m.msgs):
        t, mpos = final[i]
        struct.pack_into('>H', out, x['rec'], len(t))
        struct.pack_into('>I', out, x['rec'] + 4, newptr[i])
        if i in texts:
            for po in x['props']:
                k = (d[po], d[po + 1])
                v = U32(d, po + 4)
                if k == (1, 14):          # u16 haut = drapeaux, u16 bas = nb de caractères visibles
                    nv = (v & 0xffff0000) | remap(v & 0xffff, x['text'], t)
                elif k in SPAN and v in mpos:
                    nv = mpos[v]
                elif k in POS:
                    nv = remap(v, x['text'], t)
                else:
                    continue
                struct.pack_into('>I', out, po + 4, nv)
    return bytes(out)
