# TÂCHE — Traduction française complète de Ryu ga Gotoku Kenzan! (traduire, construire, tester, corriger)

Tu travailles en autonomie dans ce dossier (`~/Downloads/kenzan-fr`). Lis d'abord `CLAUDE.md` : il
contient les formats, les règles de traduction et le style. Cette tâche décrit la BOUCLE DE TRAVAIL.
Réponds et écris tous tes comptes rendus en français.

## Objectif
Traduire en français tout le texte du patch anglais (`textes_en.json`, ~28 000 phrases uniques),
lot par lot, en garantissant à chaque étape que le mod se construit, se vérifie et se lance.
Priorité à la qualité : un texte en anglais vaut mieux qu'un texte français faux ou qui casse le jeu.

## Outils (déjà présents, ne pas les réécrire sans raison)
| Commande | Rôle |
|---|---|
| `python3 lot.py etat` | avancement par catégorie |
| `python3 lot.py suivant FILTRE N` | écrit `lots/a_traduire.json` (N phrases uniques non traduites) |
| `python3 lot.py fusion FICHIER` | vérifie puis ajoute un lot traduit à `fr_dict.json` (refuse les erreurs) |
| `python3 lot.py courts` | liste les phrases à raccourcir (place limitée) dans `lots/courts.json` |
| `python3 lot.py appliquer` | génère `traduction.json` depuis `fr_dict.json` + `fr_court.json` |
| `python3 lot.py verifier` | contrôle tout le dictionnaire |
| `python3 fr.py build traduction.json` | construit le mod `~/.local/share/kenzan-port/mods/patch-fr` |
| `python3 controle.py` | relit le mod construit et vérifie chaque traduction et chaque structure |

## 0. Mise en route (une seule fois par session)
1. `python3 lot.py etat` et lis `JOURNAL.md` s'il existe (ce qui a été fait avant toi).
2. Vérifie que le patch anglais existe : `ls ~/.local/share/kenzan-port/translation/USRDIR/bin | head`.
3. Si `textes_en.json` est absent : `python3 fr.py extract textes_en.json`.
4. Crée `sauvegardes/` si besoin.

## 1. Ordre des lots (respecter cet ordre)
1. `pausepar` — menus, objets, quêtes, dictionnaire, personnages (visible partout).
2. `auth/c02_`, `auth/c03_`, … `auth/c26_` — cinématiques, dans l'ordre des chapitres.
3. `|msg/uid007c` puis `|msg/uid017c` puis `|msg/uid0102` — scénario principal en jeu, puis le reste
   de `wdr_par.par|msg/` (filtre `|msg/`).
4. `item/shop`, `scenario`, `enemy_dispose`, `kame` — boutiques, courrier, noms d'ennemis, tortues.
5. `|encount/` puis `|pac/` — combats de rue et passants (place souvent limitée : versions courtes).
Ne passe à la catégorie suivante que quand `lot.py etat` montre la précédente à ~100 %.

## 2. Boucle pour CHAQUE lot (≈150 phrases)
1. `cp fr_dict.json sauvegardes/fr_dict_$(date +%Y%m%d_%H%M).json` (et `fr_court.json`).
2. `python3 lot.py suivant <FILTRE> 150` puis lis `lots/a_traduire.json`.
   Pour comprendre le contexte d'une phrase, regarde les phrases voisines du même fichier dans
   `textes_en.json` (même préfixe d'`id`), surtout pour savoir QUI parle à QUI (tu/vous).
3. Traduis en remplissant `"fr"` (ne touche ni `en`, ni l'ordre). Règles impératives :
   - balises `<Color:…>`, `<Color:Default>`, `<Sign:n>`, `%2d`, `%s`, `{n}`, `^` : identiques et au
     même endroit logique (un mot coloré reste coloré) ;
   - même nombre de lignes (`\n`), lignes ≤ ~55 caractères visibles ;
   - si `max_octets` est présent : traduction encodée ≤ max (un accent = 2 octets) ; sinon remplis
     aussi `"court"` avec une version qui tient ;
   - cohérence : consulte et enrichis `glossaire.md` (noms d'objets, de techniques, de lieux, de
     personnages, tics de langage). Un même terme anglais = une même traduction partout.
   - laisse `"fr": ""` pour toute phrase qui n'est pas du texte affiché (identifiant, nom de fichier,
     octets parasites) : elle restera intacte.
4. Enregistre sous `lots/lot_<FILTRE>_<numéro>.json`, puis `python3 lot.py fusion lots/lot_….json`.
   S'il y a des REFUSÉ : corrige ces entrées dans le fichier et refusionne jusqu'à 0 refus.
5. `python3 lot.py courts` → si des phrases sont listées, remplis `court` dans `lots/courts.json` et
   `python3 lot.py fusion lots/courts.json`.
6. Tous les 3 lots (et à la fin de chaque catégorie), passe au §3.

## 3. Construction et tests automatiques
Chaque étape doit réussir avant la suivante ; en cas d'échec, va au §4.
1. `python3 lot.py verifier` → 0 erreur.
2. `python3 lot.py appliquer` → note le nombre d'entrées et les « laissées en anglais ».
3. `python3 fr.py build traduction.json` → doit finir par « N textes français installés ».
4. `python3 controle.py` → 0 erreur.
5. Test de lancement (le jeu ne doit pas planter avec le mod) :
   ```bash
   pkill -f KenzanRecomp; pkill -f kenzan-launcher
   (cd ~/Downloads/Kenzan/kenzan-deck && KZ_TIMEOUT=90 timeout 150 ./AppRun --play > /tmp/kz_play.txt 2>&1) &
   sleep 45; spectacle -b -n -o /tmp/kz_45s.png; sleep 40; spectacle -b -n -o /tmp/kz_85s.png
   wait
   grep -a "\[mods\]" ~/.local/share/kenzan-port/work/logs/last_run_err.txt | grep -c patch-fr
   grep -aiE "error|fail|abort|segfault|exception" ~/.local/share/kenzan-port/work/logs/last_run_err.txt | grep -v "midframe" | tail -20
   ```
   Critères : les lignes `[mods] … patch-fr` existent (le mod est chargé), aucun plantage
   (`tail /tmp/kz_play.txt`), et les captures montrent le jeu (regarde-les avec l'outil de lecture
   d'images). `--play` lance la partie avec les réglages du launcher ; `KZ_TIMEOUT` borne la durée.
   Avant le premier test, vérifie que `patch-fr` est activé et `patch-fr-test` désactivé : un dossier
   de mod dont le nom commence par `_` est ignoré → `mv mods/patch-fr-test mods/_patch-fr-test` si besoin.
6. Vérification visuelle : si une capture montre du texte (sous-titre, menu), vérifie les accents
   (pas de `？`), les débordements de ligne et le sens. Le jeu ne peut pas être piloté à la manette
   par toi : pour une scène précise, demande à l'utilisateur de s'y placer (ou une sauvegarde), puis
   prends la capture toi-même.
7. Ajoute un compte rendu dans `JOURNAL.md` (date, lots faits, `lot.py etat`, résultats des tests,
   problèmes rencontrés et corrigés).

## 4. Débogage (quand un test échoue)
- `fusion` refuse : lis le motif (balises, lignes, longueur) et corrige la traduction, jamais l'outil.
- `build` plante : lis la trace ; isole le fichier en cause (dernier `[i/n]` affiché) ; reconstruis
  avec un `traduction.json` réduit à ce fichier pour reproduire.
- `controle.py` signale une position > longueur ou un texte différent : c'est un bogue d'outil ou une
  traduction anormale (balise mal formée). Reproduis sur le seul fichier concerné.
- Le jeu plante ou n'affiche rien avec le mod mais pas sans (`mv mods/patch-fr mods/_patch-fr` pour
  comparer) : procède par dichotomie sur les catégories (retire la moitié des fichiers du mod, reteste)
  jusqu'à trouver le fichier fautif, puis la phrase fautive.
- Texte affiché avec `？` ou caractère avalé : caractère non prévu dans `codes.py` → remplace-le par
  un équivalent existant (voir `SUBST` dans `fr.py`) ou signale-le à l'utilisateur (nouvelle lettre à
  dessiner avec `zglyphs.py`, nécessite PIL : à faire hors du Deck).
- Si tu modifies un outil (`fr.py`, `msgfmt.py`…) : AVANT, garde une copie ; APRÈS, rejoue
  `controle.py` sur l'ensemble et le test de lancement. Ne modifie jamais les fichiers du jeu ni du
  patch anglais.
- Restauration : `cp sauvegardes/fr_dict_<date>.json fr_dict.json` puis §3.

## 5. Quand t'arrêter et demander à l'utilisateur
- Avant toute action hors de ce dossier et du dossier `mods/` (sauf lecture).
- Si le même test échoue 3 fois malgré tes corrections.
- Pour piloter le jeu jusqu'à une scène précise.
- À la fin de chaque catégorie du §1 : résume l'avancement et propose la suivante.

## 6. Fin de session
Lance `python3 lot.py etat`, termine le §3 sur l'état courant (le mod installé doit TOUJOURS être une
version qui a passé `controle.py`), mets à jour `JOURNAL.md` et la section « Avancement » de
`CLAUDE.md`.
