#!/usr/bin/env python3
"""Contrôle du mod construit (après « fr.py build ») : relit chaque fichier de mods/patch-fr et vérifie
que chaque traduction de traduction.json y est présente, au bon endroit, et que les structures sont
valides (archives, dialogues, tableaux, sous-titres). Code de sortie 0 = tout est bon.

  python3 controle.py [traduction.json]
"""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fr
from par import Par
from tblfmt import Tbl
import msgfmt

MOD = os.path.join(fr.MODS, fr.MODNAME)

def leaf(data, parts):
    for name in parts:
        p = Par(data)
        data = p.read(p.paths.index(name))
    return data

def main(trfile):
    entries = json.load(open(trfile, encoding='utf-8'))
    by = {}
    for e in entries:
        if not e.get('fr'): continue
        rel, inner, loc = e['id'].split('|', 2)
        by.setdefault(rel, {}).setdefault(inner, []).append((loc, e))
    ok = bad = 0
    def err(msg):
        nonlocal bad; bad += 1
        if bad <= 40: print('ERREUR', msg)
    for rel, inners in sorted(by.items()):
        path = os.path.join(MOD, rel)
        if not os.path.isfile(path):
            if os.path.isfile(os.path.join(fr.TR, rel)): err('fichier absent du mod : ' + rel)
            continue
        data = open(path, 'rb').read()
        for inner, items in inners.items():
            try:
                d = leaf(data, [x for x in inner.split('/') if x] if data[:4] == b'PARC' else [])
                if data[:4] == b'PARC' and inner:
                    # le chemin interne peut contenir des sous-dossiers : retrouver la feuille
                    pass
            except Exception:
                try:
                    p = Par(data); d = p.read(p.paths.index(inner))
                except Exception as ex:
                    err('%s|%s illisible : %s' % (rel, inner, ex)); continue
            kind = fr.kind_of(inner or rel, d)
            try:
                if kind == 'msg': m = msgfmt.Msg(d)
                if kind == 'tbl': t = Tbl(d)
            except Exception as ex:
                err('%s|%s structure invalide : %s' % (rel, inner, ex)); continue
            for loc, e in items:
                want = fr.enc(e['fr'])
                if kind == 'msg' and loc.startswith('msg:'):
                    x = m.msgs[int(loc[4:])]
                    got = x['text']; want = re.sub(rb'\{\d+\}', b'', want)
                    V = len(msgfmt.vis(got))
                    for po in x['props']:
                        k = (d[po], d[po + 1]); v = msgfmt.U32(d, po + 4)
                        if k in msgfmt.POS and v > V: err('%s : position %d > %d caractères' % (e['id'], v, V)); break
                elif kind == 'msg' and loc.startswith('name:'):
                    got = m.name(int(loc[5:]))
                elif kind == 'tbl':
                    _, c, j = loc.split(':'); got = t.cols[int(c)]['strs'][int(j)]
                elif kind == 'auth':
                    s = int(loc[5:]); got = d[s:d.index(b'\0', s)]
                    want = want[:255]
                else:
                    got = want if want in d else b''
                if got == want: ok += 1
                else: err('%s : attendu %r, trouvé %r' % (e['id'], want[:40], got[:40]))
    # sous-titres : aucune case anglaise du jeu ne doit manquer dans la traduction
    done = {e['id'] for e in entries if e.get('fr')}
    def walk(data, rel, pre):
        if data[:4] == b'PARC':
            p = Par(data)
            for k in range(p.nfile):
                if p.paths[k].lower().endswith(('.dds', '.gmd', '.cmt', '.hkx', '.pib', '.gmt')): continue
                walk(p.read(k), rel, pre + [p.paths[k]])
        elif data[:4] == b'AUTH':
            for s, t in fr.auth_cells(data):
                i = '%s|%s|auth:%d' % (rel, '/'.join(pre), s)
                if fr.english_cell(t) and i not in done: err('sous-titre non traduit %s : %r' % (i, t))
    for rel in fr.targets():
        if rel.startswith('bin/auth'): walk(open(os.path.join(fr.TR, rel), 'rb').read(), rel, [])
    print('%d traductions vérifiées dans le mod, %d erreurs' % (ok, bad))
    return bad

if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'traduction.json')) else 0)
