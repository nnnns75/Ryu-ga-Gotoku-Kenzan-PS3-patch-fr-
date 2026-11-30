"""Traduit les textes d'interface intégrés à l'EBOOT du port (menus système, chapitres, tortues...).
usage : python3 eboot_fr.py appliquer | restaurer
Source : sauvegardes/eboot/EBOOT_{60,120}.elf (originaux) -> ~/Downloads/Kenzan/kenzan-deck/usr/share/kenzan/
Remplacement sur place, longueur <= anglais (complété par des octets nuls)."""
import json, os, sys, re, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lot
from fr import RESERVE
DST = os.path.expanduser('~/Downloads/Kenzan/kenzan-deck/usr/share/kenzan')
SAV = os.path.join(HERE, 'sauvegardes/eboot')
def table():
    U = json.load(open(os.path.join(HERE, 'eboot_uniques.json')))
    T = {}
    for fn in ('travail_police/eb_fr.txt', 'travail_police/eb_fix.txt'):
        for l in open(os.path.join(HERE, fn), encoding='utf-8'):
            i, f = l.rstrip('\n').split('|', 1); T[int(i)] = f.replace('\\n', '\n')
    return {U[i]['en']: f for i, f in T.items() if f != '='}
def appliquer():
    tr = table(); E = json.load(open(os.path.join(HERE, 'eboot_textes.json')))
    for name in ('EBOOT_60.elf', 'EBOOT_120.elf'):
        d = bytearray(open(os.path.join(SAV, name), 'rb').read()); n = 0
        for e in E:
            fr = tr.get(e['en'])
            if not fr: continue
            o, m = e['off'], e['max']
            assert d[o:o + m].decode('latin-1') == e['en'] and d[o + m] == 0, (name, e)
            b = lot.enc(fr); assert len(b) <= m and b'\0' not in b, (fr, len(b), m)
            d[o:o + m] = b + b'\0' * (m - len(b)); n += 1
        for l in open(os.path.join(HERE, 'travail_police/eb_extra.txt'), encoding='utf-8'):
            o, fr = l.rstrip('\n').split('|', 1); o = int(o)
            e = d.index(b'\0', o); nz = e
            while d[nz] == 0: nz += 1
            b = lot.enc(fr); assert len(b) <= nz - o - 1, (o, fr)
            d[o:nz] = b + b'\0' * (nz - o - len(b)); n += 1
        open(os.path.join(DST, name), 'wb').write(d)
        print('%s : %d textes remplacés' % (name, n))
def restaurer():
    for name in ('EBOOT_60.elf', 'EBOOT_120.elf'):
        shutil.copy(os.path.join(SAV, name), os.path.join(DST, name)); print('restauré', name)
if __name__ == '__main__':
    {'appliquer': appliquer, 'restaurer': restaurer}[sys.argv[1] if len(sys.argv) > 1 else 'appliquer']()
