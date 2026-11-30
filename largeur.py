"""Lignes françaises plus larges que la plus longue ligne anglaise du même fichier interne (pause.par)."""
import json, collections, sys
from lot import visible
F = sys.argv[1] if len(sys.argv) > 1 else 'pausepar'
E = json.load(open('textes_en.json')); d = json.load(open('fr_dict.json'))
mx = collections.defaultdict(int); files = collections.defaultdict(set)
for e in E:
    if F not in e['id']: continue
    f = e['id'].split('|')[1]; files[f].add(e['en'])
    for l in e['en'].split('\n'): mx[f] = max(mx[f], len(visible(l)))
for f in sorted(mx):
    for en in sorted(files[f]):
        for l in d.get(en, '').split('\n'):
            if len(visible(l)) > mx[f]: print('%s (max %d) %d : %s' % (f, mx[f], len(visible(l)), l))
