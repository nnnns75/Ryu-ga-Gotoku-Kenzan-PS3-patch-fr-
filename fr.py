#!/usr/bin/env python3
"""Patch FR de Ryu ga Gotoku Kenzan! (portage PC) -- extraction et construction.

  python3 fr.py extract              -> textes_en.json   (texte anglais à traduire)
  python3 fr.py build traduction.json -> mod « patch-fr » dans le dossier des mods du launcher

Ne modifie jamais les fichiers du jeu ni du patch anglais : le mod est un dossier à part,
que le launcher applique par-dessus (onglet Mods, case à cocher).
"""
import os, sys, json, re, struct, shutil, time, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from par import Par, rebuild as par_rebuild
from strfile import find_strings, find_pointers, is_english, inject as str_inject
from tblfmt import Tbl
import msgfmt

ROOT = os.path.expanduser('~/.local/share/kenzan-port')
TR = os.path.join(ROOT, 'translation', 'USRDIR')
MODS = os.path.join(ROOT, 'mods')
MODNAME = 'patch-fr'

from codes import CODES, HANKAKU   # lettres accentuées -> codes Shift-JIS libres (police zenkaku)
SUBST = {'\u2019': "'", '\u2018': "'", '\u201c': '«', '\u201d': '»', '\u2026': '...', '\u2013': '-',
         '\u2014': '-', '\u00a0': ' ', '\u202f': ' ', '\u0178': 'Y'}

RESERVE = {chr(v) for v in HANKAKU.values() if v < 0x80}   # ces octets ASCII affichent désormais un accent

JRE = re.compile(r'<J:([0-9a-f]{2}|[0-9a-f]{4})>')   # caractère japonais d'origine (両, 文, ♪, 極...)

def enc(s):
    out = bytearray(); pos = 0
    for m in JRE.finditer(s):
        out += _enc(s[pos:m.start()]) + bytes.fromhex(m.group(1)); pos = m.end()
    return bytes(out + _enc(s[pos:]))

def _enc(s):
    out = bytearray()
    for ch in s:
        ch = SUBST.get(ch, ch)
        for c in ch:
            if c in HANKAKU: out.append(HANKAKU[c])          # demi-largeur (hankaku.py)
            elif c in CODES: out += bytes([CODES[c] >> 8, CODES[c] & 0xFF])
            elif ord(c) < 0x80: out.append(ord(c))
            else:
                b = unicodedata.normalize('NFD', c)[0]
                out.append(ord(b) if ord(b) < 0x80 else ord('?'))
    return bytes(out)

def dec(b):
    out, i = [], 0
    while i < len(b):
        c = b[i]
        if c < 0x80: out.append(chr(c)); i += 1
        elif (0x81 <= c <= 0x9f or 0xe0 <= c <= 0xfc) and i + 1 < len(b):
            out.append('<J:%02x%02x>' % (c, b[i + 1])); i += 2
        else: out.append('<J:%02x>' % c); i += 1
    return ''.join(out)

def ascii_text(b):
    """texte anglais : ASCII, éventuellement avec quelques caractères japonais (symboles, monnaie)"""
    try: b.decode('ascii'); return True
    except UnicodeDecodeError:
        n = sum(1 for x in b if x >= 0x80)
        return re.search(rb'[A-Za-z]{3}[ ,.!?]+[A-Za-z]{2}', b) is not None and n <= max(4, len(b) // 8)

# ---------------------------------------------------------------- quels fichiers
def targets():
    out = []
    def add(rel):
        if os.path.isfile(os.path.join(TR, rel)): out.append(rel)
    add('bin/wdr_par/wdr.par')
    add('bin/pausepar/pause.par')
    for sub in ('bin/scenario', 'bin/item/shop', 'bin/kame', 'bin/enemy_dispose'):
        p = os.path.join(TR, sub)
        if os.path.isdir(p):
            for n in sorted(os.listdir(p)):
                if n.endswith(('.bin', '.par')): out.append(sub + '/' + n)
    add('bin/armspar/arms.par')
    add('bin/yact/yactplaydata.par')
    add('bin/minigame/karuta/karuta_fuda.bin')
    p = os.path.join(TR, 'bin/minigame/shogi')
    if os.path.isdir(p):
        for n in sorted(os.listdir(p)):
            if n.endswith('.bin'): out.append('bin/minigame/shogi/' + n)
    p = os.path.join(TR, 'bin/auth')
    if os.path.isdir(p):
        for n in sorted(os.listdir(p)):
            f = 'bin/auth/%s/%s.par' % (n, n)
            if os.path.isfile(os.path.join(TR, f)): out.append(f)
    return out

# ---------------------------------------------------------------- cases de sous-titres (Auth.bin)
CELL = re.compile(rb'(?:[\x20-\x7e\n\t]|[\x81-\x9f\xe0-\xfc][\x40-\xfc]|[\xa1-\xdf])+')
KANA = re.compile(r'<J:(?:82|83|8[89a-f]|9|e)[0-9a-f]+>')   # hiragana, katakana, kanji

def auth_cells(d):
    """[(position, octets)] : case de 256 o précédée de [u32 LE début, u32 LE fin, 8 o nuls]"""
    out = []
    for s in range(16, len(d) - 255, 4):
        if d[s - 8:s] != b'\0' * 8 or not d[s]: continue
        a, b = struct.unpack_from('<II', d, s - 16)
        if not a < b < 200000: continue
        t = d[s:s + 256].split(b'\0', 1)[0]
        if d[s + len(t):s + 256].strip(b'\0') or not CELL.fullmatch(t): continue
        out.append((s, t))
    return out

def english_cell(t):
    """sous-titre de la piste anglaise (la piste japonaise et les cartons <pic> sont exclus)"""
    x = dec(t)
    return (not KANA.search(x) and not x.startswith('<pic>') and '/bin/' not in x
            and re.search('[A-Za-z]', JRE.sub('', x)) is not None)

# ---------------------------------------------------------------- un fichier « feuille »
def kind_of(inner, d):
    if inner.endswith('.msg'): return 'msg'
    if d[:4] == b'\x20\x07\x03\x19': return 'tbl'
    if d[:4] == b'AUTH': return 'auth'
    if inner.endswith('.bin'): return 'str'
    return None

def leaf_extract(inner, d):
    k = kind_of(inner, d)
    items = []
    if k == 'msg':
        try: msgs, names = msgfmt.extract(d)
        except Exception: return []
        for i, t in msgs:
            if ascii_text(t) and re.search(rb'[A-Za-z]', t): items.append(('msg:%d' % i, dec(t), None))
        for i, n in names:
            if ascii_text(n) and is_english(n + b' x') and b'_' not in n and n[:1].isupper():
                items.append(('name:%d' % i, dec(n), None))
    elif k == 'tbl':
        t = Tbl(d)
        for c, col in enumerate(t.cols):
            for j, s in enumerate(col.get('strs', [])):
                if is_english(s) or (ascii_text(s) and ' ' in dec(s).strip() and re.search(rb'[a-z]', s)):
                    items.append(('tbl:%d:%d' % (c, j), dec(s), None))
    elif k == 'auth':
        found = {s: e for s, e in find_strings(d) if is_english(d[s:e])}
        # is_english écarte les mots seuls (« Yes. », « Musashi... ») : les cases les rattrapent
        found.update({s: s + len(t) for s, t in auth_cells(d) if english_cell(t)})
        for s, e in sorted(found.items()):
            free = next((i for i in range(e, min(len(d), s + 256)) if d[i]), min(len(d), s + 256))
            items.append(('auth:%d' % s, dec(d[s:e]), free - s - 1))
    elif k == 'str':
        st = find_strings(d)
        ptrs = find_pointers(d, st)
        for s, e in st:
            if is_english(d[s:e]):
                items.append(('str:%d' % s, dec(d[s:e]), None if s in ptrs else e - s))
    return items

def leaf_build(inner, d, tr):
    """tr : {loc: texte FR}"""
    k = kind_of(inner, d)
    if k == 'msg':
        texts = {int(l[4:]): enc(v) for l, v in tr.items() if l.startswith('msg:')}
        names = {int(l[5:]): enc(v) for l, v in tr.items() if l.startswith('name:')}
        return msgfmt.rebuild(d, texts, names)
    if k == 'tbl':
        ch = {}
        for l, v in tr.items():
            _, c, j = l.split(':'); ch[(int(c), int(j))] = enc(v)
        return Tbl(d).build(ch)
    if k == 'auth':
        out = bytearray(d)
        for l, v in tr.items():
            s = int(l[5:]); e = d.index(b'\0', s)
            free = next((i for i in range(e, min(len(d), s + 256)) if d[i]), min(len(d), s + 256))
            b = enc(v)[:free - s - 1]
            out[s:free] = b + b'\0' * (free - s - len(b))
        return bytes(out)
    if k == 'str':
        ch = {int(l[4:]): enc(v) for l, v in tr.items()}
        st = find_strings(d)
        ends = dict(st); ptrs = find_pointers(d, st)
        for s in list(ch):
            if s not in ptrs and len(ch[s]) > ends[s] - s:
                ch[s] = ch[s][:ends[s] - s]          # trop long sans pointeur : tronqué
        out, rep = str_inject(d, ch, st)
        return out
    return d

# ---------------------------------------------------------------- archives imbriquées
def walk_extract(data, rel, prefix, items, depth=0):
    if data[:4] == b'PARC':
        p = Par(data)
        for k in range(p.nfile):
            name = p.paths[k]
            if name.lower().endswith(('.dds', '.gmd', '.cmt', '.hkx', '.pib', '.gmt', '.txt')): continue
            if p.files[k]['usize'] > 4 << 20 and not name.endswith('.par'): continue
            walk_extract(p.read(k), rel, prefix + [name], items, depth + 1)
    else:
        inner = '/'.join(prefix)
        for loc, en, mx in leaf_extract(inner or rel, data):
            e = {'id': '%s|%s|%s' % (rel, inner, loc), 'en': en}
            if mx is not None: e['max'] = mx
            items.append(e)

def walk_build(data, prefix, tree):
    """tree : {chemin interne: {loc: fr}} ; renvoie les nouveaux octets ou None si inchangé"""
    if data[:4] == b'PARC':
        p = Par(data)
        rep = {}
        for k in range(p.nfile):
            name = p.paths[k]
            sub = '/'.join(prefix + [name])
            if not any(t == sub or t.startswith(sub + '/') for t in tree): continue
            new = walk_build(p.read(k), prefix + [name], tree)
            if new is not None: rep[name] = new
        return par_rebuild(p, rep) if rep else None
    inner = '/'.join(prefix)
    if inner not in tree: return None
    return leaf_build(inner, data, tree[inner])

# ---------------------------------------------------------------- commandes
def cmd_extract(out):
    items = []
    tg = targets()
    t0 = time.time()
    for n, rel in enumerate(tg, 1):
        sys.stderr.write('\r[%d/%d] %-60s' % (n, len(tg), rel[-60:])); sys.stderr.flush()
        with open(os.path.join(TR, rel), 'rb') as f: data = f.read()
        walk_extract(data, rel, [], items)
    sys.stderr.write('\n')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=0)
    print('%d textes extraits dans %s (%d s)' % (len(items), out, time.time() - t0))

def cmd_build(trfile):
    with open(trfile, encoding='utf-8') as f: entries = json.load(f)
    by = {}
    for e in entries:
        if not e.get('fr'): continue
        rel, inner, loc = e['id'].split('|', 2)
        by.setdefault(rel, {}).setdefault(inner, {})[loc] = e['fr']
    dest = os.path.join(MODS, MODNAME)
    tmp = dest + '.tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    n = 0
    for i, (rel, tree) in enumerate(sorted(by.items()), 1):
        sys.stderr.write('\r[%d/%d] %-60s' % (i, len(by), rel[-60:])); sys.stderr.flush()
        src = os.path.join(TR, rel)
        if not os.path.isfile(src):
            sys.stderr.write('\n  absent, ignoré : %s\n' % rel); continue
        with open(src, 'rb') as f: data = f.read()
        if data[:4] == b'PARC':
            new = walk_build(data, [], tree)
        else:
            new = leaf_build(rel, data, tree.get('', {}))
        if new is None: continue
        out = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'wb') as f: f.write(new)
        n += sum(len(v) for v in tree.values())
    sys.stderr.write('\n')
    font = os.path.join(HERE, 'font.par')
    if os.path.isfile(font):
        os.makedirs(os.path.join(tmp, 'bin/fontpar'), exist_ok=True)
        shutil.copy(font, os.path.join(tmp, 'bin/fontpar/font.par'))
    img = os.path.join(HERE, 'images_fr')
    if os.path.isdir(img):
        shutil.copytree(img, tmp, dirs_exist_ok=True)
    with open(os.path.join(tmp, 'LISEZMOI.txt'), 'w', encoding='utf-8') as f:
        f.write('Patch FR non officiel de Ryu ga Gotoku Kenzan! -- construit le %s\n' % time.strftime('%Y-%m-%d %H:%M'))
    shutil.rmtree(dest, ignore_errors=True)
    os.rename(tmp, dest)
    print('%d textes français installés dans %s' % (n, dest))

if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == 'extract':
        cmd_extract(sys.argv[2] if len(sys.argv) > 2 else 'textes_en.json')
    elif len(sys.argv) >= 3 and sys.argv[1] == 'build':
        cmd_build(sys.argv[2])
    else:
        print(__doc__)
