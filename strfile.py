#!/usr/bin/env python3
"""Textes d'un fichier binaire du jeu : repérage, pointeurs, réinjection.

Chaînes = suites d'octets « texte » terminées par 0. Pointeurs = mots big-endian 32 bits, alignés
sur 4, hors des chaînes, dont la valeur est le début d'une chaîne.
Réinjection : une traduction plus courte (ou égale) est écrite sur place ; une plus longue est
ajoutée en fin de fichier et ses pointeurs sont corrigés. Sans pointeur connu, elle est refusée.
"""
import re, struct

TEXTCHARS = set(range(0x20, 0x7F)) | {0x0A, 0x09} | set(range(0xA1, 0xE0))

def is_sjis_lead(b): return 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF

def find_strings(d, minlen=2):
    """[(début, fin_sans_nul)] ; texte ASCII/accents ou Shift-JIS, terminé par NUL"""
    out = []
    i, n = 0, len(d)
    while i < n:
        j = i
        while j < n:
            c = d[j]
            if c in TEXTCHARS: j += 1
            elif is_sjis_lead(c) and j + 1 < n and 0x40 <= d[j + 1] <= 0xFC and d[j + 1] != 0x7F: j += 2
            else: break
        if j < n and d[j] == 0 and j - i >= minlen and (i == 0 or d[i - 1] == 0):
            out.append((i, j))
            i = j + 1
        else:
            i = max(j, i + 1)
    return out

def is_english(s):
    """texte affichable en anglais (pas un identifiant ni du japonais)"""
    try: t = s.decode('ascii')
    except UnicodeDecodeError: return False
    if not re.search(r'[A-Za-z]{2}', t): return False
    if ' ' not in t and re.fullmatch(r'[A-Z][a-z]+(?:-[A-Za-z]+)*\.+', t): return True   # « Goodbye. », « Hmm... »
    if ' ' not in t and re.fullmatch(r'[A-Za-z0-9_.\-/]+', t): return False   # identifiants, noms de fichiers
    return True

def find_pointers(d, strings):
    starts = {s for s, e in strings}
    inside = bytearray(len(d))
    for s, e in strings:
        inside[s:e + 1] = b'\1' * (e + 1 - s)
    ptrs = {}
    for o in range(0, len(d) - 3, 4):
        if inside[o] or inside[o + 3]: continue
        v = struct.unpack_from('>I', d, o)[0]
        if v in starts:
            ptrs.setdefault(v, []).append(o)
    return ptrs

def inject(d, changes, strings=None):
    """changes : {début: nouveaux octets (sans NUL)} ; renvoie (octets, rapport)"""
    d = bytearray(d)
    strings = strings or find_strings(bytes(d))
    ends = dict(strings)
    ptrs = find_pointers(bytes(d), strings)
    report = {'surplace': 0, 'deplace': 0, 'refuse': []}
    for start, new in sorted(changes.items()):
        old_len = ends[start] - start
        if len(new) <= old_len:
            d[start:start + old_len + 1] = new + b'\0' * (old_len + 1 - len(new))
            report['surplace'] += 1
        elif start in ptrs:
            while len(d) % 4: d.append(0)
            pos = len(d)
            d.extend(new + b'\0')
            for o in ptrs[start]:
                struct.pack_into('>I', d, o, pos)
            report['deplace'] += 1
        else:
            report['refuse'].append(start)
    while len(d) % 4: d.append(0)
    return bytes(d), report
