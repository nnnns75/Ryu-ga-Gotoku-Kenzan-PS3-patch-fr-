#!/usr/bin/env python3
"""Gestion des lots de traduction (patch FR Kenzan).

Le dictionnaire de référence est fr_dict.json : { "texte anglais": "traduction française" }.
Une même phrase anglaise a toujours la même traduction, partout dans le jeu.

  python3 lot.py etat                         avancement global et par catégorie
  python3 lot.py suivant [FILTRE] [N]         écrit lots/a_traduire.json : N phrases uniques non traduites
                                              dont l'id contient FILTRE (ex. auth/c02_, pausepar, wdr_par|msg/)
  python3 lot.py fusion FICHIER.json          ajoute un lot traduit {en: fr} au dictionnaire (après vérification)
  python3 lot.py appliquer                    régénère traduction.json depuis textes_en.json + fr_dict.json
  python3 lot.py verifier                     contrôle tout le dictionnaire (balises, longueurs, lignes...)
  python3 lot.py courts                       écrit lots/courts.json : phrases dont la traduction ne tient pas
                                              dans un emplacement limité -> fournir "court" puis fusionner
                                              ce fichier (lot.py fusion lots/courts.json)

Versions courtes : fr_court.json { "texte anglais": "traduction courte" }, utilisée seulement là où la
traduction normale dépasse la place disponible (champ max_octets).
"""
import json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fr import enc

SRC = os.path.join(HERE, 'textes_en.json')
DICT = os.path.join(HERE, 'fr_dict.json')
COURT = os.path.join(HERE, 'fr_court.json')
OUT = os.path.join(HERE, 'traduction.json')
LOTS = os.path.join(HERE, 'lots')
LINE_MAX = 58          # caractères visibles par ligne (avertissement au-delà)

TAG = re.compile(r'<[^<>\n]{1,60}>|%[0-9]*[ds]|\{\d+\}|\^')

def junk(s):
    """faux positifs à ne jamais traduire"""
    if s in ('I...', 'I?', "I'm^"): return False
    if s in ('Yes', 'No', 'YES', 'NO', 'Off', 'On', 'Buy', 'Pay', 'Use', 'Go', 'Cat', 'Dig', 'Eel', 'P.S.'): return False
    # octets binaires et codes d'objets pris pour du texte (« BY=q », « @vff », « @WEBAS0530 »)
    if re.fullmatch(r'(?:[A-Z?][A-Za-z]|#[a-z]A7)\n?=q?@?|@[A-Za-z0-9&$]{3}|\?fo@|@WE[A-Z]{3}\d{4}', s): return True
    if '/bin/' in s or s.endswith('.ahx') or s.startswith('<pic>') or '\\' in s: return True
    letters = re.sub(r'<[^>]*>|\{\d+\}|%[0-9]*[ds]', '', s)
    return not re.search(r'[A-Za-z]{2}', letters) or re.fullmatch(r'[A-Za-z]{1,3}[@`|<*\x00-\x1f ]*', s) is not None

def load(p, default):
    if not os.path.isfile(p): return default
    with open(p, encoding='utf-8') as f: return json.load(f)

def save(p, data):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)

def entries():
    return load(SRC, [])

def maxes():
    """longueur max (octets) la plus stricte pour chaque phrase anglaise"""
    m = {}
    for e in entries():
        if 'max' in e:
            m[e['en']] = min(m.get(e['en'], 10 ** 9), e['max'])
    return m

def visible(s):
    return re.sub(r'<Color[^>]*>|\{\d+\}', '', re.sub(r'<Sign:[^>]*>', '#', s))

def check(en, fr, mx=None):
    """liste des problèmes (bloquants) et avertissements"""
    errs, warns = [], []
    if not fr.strip(): errs.append('vide')
    MK = re.compile(r'\{\d+\}')
    te = sorted(TAG.findall(MK.sub('', en)) + MK.findall(en)); tf = sorted(TAG.findall(MK.sub('', fr)) + MK.findall(fr))
    if te != tf: errs.append('balises différentes : %s / %s' % (te, tf))
    if en.count('\n') != fr.count('\n'): errs.append('nombre de lignes %d -> %d' % (en.count('\n') + 1, fr.count('\n') + 1))
    b = enc(fr)
    from fr import RESERVE
    sans_balises = re.sub(r'<[^<>\n]{1,60}>|%[0-9]*[ds]|\{\d+\}', '', fr)
    res = sorted({c for c in sans_balises if c in RESERVE})
    if res: errs.append('caractère réservé (affiche un accent dans la police) : %s' % ' '.join(res))
    from fr import CODES, HANKAKU
    larges = sorted({c for c in fr if c in CODES and c not in HANKAKU})
    if larges: errs.append('lettre en police pleine largeur (trous à l\'écran), reformuler : %s' % ' '.join(larges))
    if b'?' in b and '?' not in fr: errs.append('caractère non encodable')
    if mx is not None and len(b) > mx: errs.append('trop long : %d octets > %d' % (len(b), mx))
    longest_en = max(len(visible(l)) for l in en.split('\n'))
    for l in fr.split('\n'):
        if len(visible(l)) > max(LINE_MAX, longest_en + 4):
            warns.append('ligne longue (%d car.) : %s' % (len(visible(l)), l[:50])); break
    if re.search(r'[A-Za-z][!?:;]', fr) and not re.search(r'[A-Za-z][!?:;]', en.replace("C'mon", '')):
        pass
    return errs, warns

def cap(en):
    """plafond de sécurité : 255 o (cases des sous-titres), ou 2x l'anglais s'il est déjà plus long
    (tableaux pause.par / msg sans limite). Le vrai 'max' par entrée est géré par courts/appliquer."""
    return max(255, 2 * len(enc(en)))

def cmd_etat():
    d = load(DICT, {})
    es = entries()
    cat = collections.defaultdict(lambda: [set(), set()])
    for e in es:
        if junk(e['en']): continue
        rel, inner, loc = e['id'].split('|', 2)
        k = rel.split('/')[1] if rel.count('/') >= 1 else rel
        if k == 'auth': k = 'auth/' + rel.split('/')[2][:3]
        if k == 'wdr_par': k = 'wdr/' + inner.split('/')[0]
        cat[k][0].add(e['en'])
        if e['en'] in d: cat[k][1].add(e['en'])
    tot = set().union(*[v[0] for v in cat.values()]); done = tot & set(d)
    print('TOTAL : %d / %d phrases uniques traduites (%.1f %%)' % (len(done), len(tot), 100 * len(done) / max(1, len(tot))))
    for k in sorted(cat):
        a, b = cat[k]
        print('  %-22s %6d / %6d  %5.1f %%' % (k, len(b), len(a), 100 * len(b) / max(1, len(a))))

def cmd_suivant(filtre='', n=150):
    d = load(DICT, {})
    mx = maxes()
    seen, out = set(), []
    for e in entries():
        s = e['en']
        if filtre and filtre not in e['id']: continue
        if s in d or s in seen or junk(s): continue
        seen.add(s)
        item = {'en': s, 'fr': ''}
        if s in mx: item['max_octets'] = mx[s]
        item['contexte'] = e['id'].split('|')[0].split('/')[-1] + ' ' + e['id'].split('|')[1].split('/')[-1]
        out.append(item)
        if len(out) >= n: break
    os.makedirs(LOTS, exist_ok=True)
    save(os.path.join(LOTS, 'a_traduire.json'), out)
    print('%d phrases écrites dans lots/a_traduire.json (filtre %r)' % (len(out), filtre))

def cmd_fusion(path):
    lot = load(path, [])
    if isinstance(lot, dict): lot = [{'en': k, 'fr': v} for k, v in lot.items()]
    d = load(DICT, {}); c = load(COURT, {}); mx = maxes()
    ok = bad = 0
    for it in lot:
        en, fr, court = it.get('en'), it.get('fr', ''), it.get('court', '')
        if fr:
            errs, warns = check(en, fr, cap(en))
            if errs:
                bad += 1; print('REFUSÉ  %r\n        -> %r\n        %s' % (en[:70], fr[:70], '; '.join(errs)))
                continue
            for w in warns: print('attention %r : %s' % (en[:50], w))
            d[en] = fr; ok += 1
            if en in mx and len(enc(fr)) > mx[en] and not court and en not in c:
                print('court requis %r (%d octets max) : lancer « lot.py courts »' % (en[:50], mx[en]))
        if court:
            errs, _ = check(en, court, mx.get(en))
            if errs:
                bad += 1; print('COURT REFUSÉ %r -> %r : %s' % (en[:60], court, '; '.join(errs))); continue
            c[en] = court; ok += 1
    save(DICT, d); save(COURT, c)
    print('%d ajoutées, %d refusées (à corriger puis refusionner). Dictionnaire : %d phrases, %d courtes.'
          % (ok, bad, len(d), len(c)))
    return bad

def cmd_courts():
    d = load(DICT, {}); c = load(COURT, {}); mx = maxes(); out = []
    for en, fr in d.items():
        if en in mx and len(enc(fr)) > mx[en] and not (en in c and len(enc(c[en])) <= mx[en]):
            out.append({'en': en, 'fr': fr, 'max_octets': mx[en], 'court': ''})
    os.makedirs(LOTS, exist_ok=True)
    save(os.path.join(LOTS, 'courts.json'), out)
    print('%d phrases ont besoin d\'une version courte : lots/courts.json (remplir "court")' % len(out))

def cmd_appliquer():
    d = load(DICT, {}); c = load(COURT, {})
    out, skipped = [], collections.Counter()
    ov = load(os.path.join(HERE, 'fr_auth.json'), {})      # {id: fr} : réplique propre à une scène
    for e in entries():
        en = e['en']
        if e['id'] in ov:
            out.append(dict(e, fr=ov[e['id']])); continue
        if en not in d or junk(en): continue
        fr = d[en]
        if 'max' in e and len(enc(fr)) > e['max']:
            fr = c.get(en)
            if not fr or len(enc(fr)) > e['max']:
                skipped[en] += 1; continue          # reste en anglais à cet endroit
        x = dict(e); x['fr'] = fr; out.append(x)
    save(OUT, out)
    print('traduction.json : %d entrées' % len(out))
    if skipped:
        print('%d phrases laissées en anglais faute de place (version courte manquante) : lot.py courts' % len(skipped))

def cmd_verifier():
    d = load(DICT, {}); c = load(COURT, {}); mx = maxes(); bad = 0
    for en, fr in d.items():
        errs, warns = check(en, fr, cap(en))
        if errs: bad += 1; print('ERREUR %r : %s' % (en[:60], '; '.join(errs)))
    for en, fr in c.items():
        errs, warns = check(en, fr, mx.get(en))
        if errs: bad += 1; print('ERREUR (court) %r : %s' % (en[:60], '; '.join(errs)))
    print('%d phrases + %d courtes vérifiées, %d en erreur' % (len(d), len(c), bad))
    return bad

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__)
    elif a[0] == 'etat': cmd_etat()
    elif a[0] == 'suivant': cmd_suivant(a[1] if len(a) > 1 else '', int(a[2]) if len(a) > 2 else 150)
    elif a[0] == 'fusion': sys.exit(1 if cmd_fusion(a[1]) else 0)
    elif a[0] == 'appliquer': cmd_appliquer()
    elif a[0] == 'verifier': sys.exit(1 if cmd_verifier() else 0)
    elif a[0] == 'courts': cmd_courts()
    else: print(__doc__)
