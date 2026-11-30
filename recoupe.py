"""Phrases non traduites identiques (hors retours à la ligne) à une phrase déjà traduite :
reprend le français et le recoupe sur le même nombre de lignes que l'anglais.
usage : python3 recoupe.py FILTRE  -> lots/recoupe.json (à vérifier puis fusionner)"""
import json, sys
from lot import visible, load, junk
F = sys.argv[1] if len(sys.argv) > 1 else ''
d = load('fr_dict.json', {})
norm = lambda s: ' '.join(s.split())
by = {}
for en, fr in d.items(): by.setdefault(norm(en), fr)
PONCT = {'?', '!', ':', ';', '»', '!?', '!!', '?!', '...', '...!', '...?', '!!?'}
def wrap(en, fr, marge=3):
    """découpe optimale (prog. dynamique) en autant de lignes que l'anglais : lignes proches des
    longueurs anglaises, jamais plus larges que la plus longue ligne anglaise + marge, jamais de
    ligne commençant par une ponctuation, coupures alignées sur les fins de phrase anglaises."""
    el = en.split('\n'); k = len(el)
    words = [w for w in ' '.join(fr.split('\n')).split(' ') if w != ''] if k > 1 else None
    if k == 1: return ' '.join(fr.split('\n'))
    W = max(len(visible(l)) for l in el) + marge
    tgt = [len(visible(l)) for l in el]; ratio = len(visible(' '.join(words))) / max(1, sum(tgt) + k - 1)
    tgt = [t * ratio for t in tgt]
    endsent = [l.rstrip().endswith(('.', '!', '?', '...')) for l in el]
    n = len(words); INF = float('inf')
    L = lambda a, b: len(visible(' '.join(words[a:b])))
    best = {(0, 0): (0, None)}
    for j in range(1, k + 1):
        for b in range(j, n + 1 if j == k else n):
            if j == k and b != n: continue
            if b < n and words[b] in PONCT: continue
            cand = (INF, None)
            for a in range(j - 1, b):
                if (j - 1, a) not in best: continue
                ln = L(a, b)
                cost = best[(j - 1, a)][0] + (ln - tgt[j - 1]) ** 2 + (10 ** 6 if ln > W else 0)
                if j < k and endsent[j - 1] != words[b - 1].endswith(('.', '!', '?', '...')): cost += 40
                if cost < cand[0]: cand = (cost, a)
            if cand[1] is not None: best[(j, b)] = cand
    if (k, n) not in best: return None
    cuts, b = [], n
    for j in range(k, 0, -1):
        a = best[(j, b)][1]; cuts.append(' '.join(words[a:b])); b = a
    res = '\n'.join(reversed(cuts))
    if best[(k, n)][0] >= 10 ** 6: res = '!!TROP LARGE!! ' + res
    return res
out, seen = [], set()
for e in load('textes_en.json', []):
    en = e['en']
    if F not in e['id'] or en in d or en in seen or junk(en): continue
    if norm(en) in by:
        seen.add(en); w = wrap(en, by[norm(en)])
        if w and not w.startswith('!!'): out.append({'en': en, 'fr': w})
        elif w: print('TROP LARGE (à traduire à la main) :', repr(en[:60]))
json.dump(out, open('lots/recoupe.json', 'w'), ensure_ascii=False, indent=1)
print('%d phrases recoupées -> lots/recoupe.json' % len(out))
