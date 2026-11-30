# Patch FR — Ryu ga Gotoku Kenzan! (portage PC Yakuza-Kenzan-Recomp, Steam Deck)

Tu es l'agent chargé de la traduction française non officielle de Ryu ga Gotoku Kenzan!, à partir du
patch de traduction anglaise. Réponds à l'utilisateur en français.

## Emplacements (Steam Deck, utilisateur `deck`)
- Patch anglais installé (source, NE JAMAIS MODIFIER) : `~/.local/share/kenzan-port/translation/USRDIR/`
- Mods du launcher : `~/.local/share/kenzan-port/mods/` — notre mod : `patch-fr/` (le moteur applique
  les mods PAR-DESSUS la traduction ; un fichier du mod remplace `USRDIR/<même chemin>`)
- Journaux du jeu : `~/.local/share/kenzan-port/work/logs/last_run_err.txt` (lire avec `grep -a`)
- Lancer le jeu : `~/Downloads/Kenzan/kenzan-deck/AppRun` (launcher ; bouton Play)
- Capture d'écran : `spectacle -b -n -o /tmp/capture.png`, puis lire l'image
- Ce dossier : outils + `traduction.json` + `font.par` (police avec accents)

## Commandes
LA TÂCHE COMPLÈTE (traduction, construction, tests, débogage) est dans `TACHE.md`.
- `python3 lot.py etat | suivant FILTRE N | fusion FICHIER | courts | appliquer | verifier`
  (dictionnaire `fr_dict.json` {en: fr}, versions courtes `fr_court.json`, lots dans `lots/`)
- `python3 controle.py` : vérifie le mod construit (à lancer après chaque build)
- `KZ_TIMEOUT=90 ./AppRun --play` (dans `~/Downloads/Kenzan/kenzan-deck`) : lance le jeu sans le launcher
- Glossaire : `glossaire.md` ; journal des sessions : `JOURNAL.md`
- `python3 fr.py extract textes_en.json` : tout le texte anglais (~55 600 entrées, ~26 000 uniques)
- `python3 fr.py build traduction.json` : construit `mods/patch-fr` (quelques secondes)
- Après un build : relancer le jeu ; dans l'onglet Mods, `patch-fr` coché, `patch-fr-test` décoché.
- Python de SteamOS sans PIL : `fr.py` et ses modules n'en ont pas besoin. `zglyphs.py` (dessin des
  accents) en a besoin mais ne sert qu'à régénérer `font.par`, déjà fourni.

## traduction.json
Liste d'objets `{"id": "<fichier>|<chemin interne>|<loc>", "en": ..., "fr": ..., "max": n?}`.
Seules les entrées avec `"fr"` sont appliquées. Garder `id` et `en` intacts.
- `max` (octets) = longueur maximale de la traduction encodée. Un accent = 2 octets.
  Sous-titres `auth:` : 255. Chaînes `str:` sans pointeur : longueur de l'anglais (sinon tronqué).
- NE PAS traduire les faux positifs : chemins `/bin/.../*.ahx`, `<pic>...`, octets parasites (`EH@`, `?fff`).
- Préserver EXACTEMENT : balises `<Color:...>`, `<Color:Default>`, `<Sign:n>` (icône de bouton),
  `%2d`/`%s`, marqueurs `{n}` des dialogues (début d'un passage coloré), `^` (tiret long), et le
  NOMBRE de retours à la ligne `\n` (une ligne ≈ 45–55 caractères max ; le jeu ne coupe pas tout seul).
- Ne jamais traduire les identifiants (noms avec `_`, `Talk_*`, `TlkM_*`, `dummy`).

## Formats (tous big-endian) — modules
- `par.py` : archives PARC (SLLZ v1), reconstruction vérifiée octet pour octet.
- `msgfmt.py` : dialogues `.msg` (wdr.par). Messages de 12 o (u16 longueur EN OCTETS, u8 nb props,
  u32 ptr texte, u32 ptr props), propriétés de 16 o dont le mot +4 est une POSITION EN CARACTÈRES
  VISIBLES (balises `<Color>` = 0, `<Sign:n>` = 1, Shift-JIS 2 octets = 1). Types positionnels : `POS`,
  passages colorés : `SPAN` (marqueurs `{n}`). Fin de message = type (1,0) = nb de caractères visibles.
  Table des noms de personnages (traduisibles) en fin de fichier.
- `tblfmt.py` : tableaux « 20070319 » (pause.par : objets, quêtes, dictionnaire…). Colonnes `string`
  (chaînes à la suite) et `string_tbl` (chaînes + index d'un octet par ligne). Pas de limite de longueur.
- Sous-titres `Auth.bin` (auth/*/..._cmn.par) : cases fixes de 256 o.
- `strfile.py` : fichiers à pointeurs absolus u32 (scenario/*.bin, item/shop/*.bin, pac_*.bin…).

## Police et accents (`codes.py`, `font.par`)
Le moteur lit le texte en Shift-JIS : tout octet ≥ 0x81 est un début de caractère double.
Les lettres accentuées sont donc encodées sur 2 octets, vers des codes Shift-JIS LIBRES dessinés dans
`zenkaku8182.dds` et `sd/zenkaku8182.dds` (grille 16 col. × 32 px, 24 lignes × 512/24 px ;
index = (octet1-0x81)*192 + octet2-0x40) : à=0x8240 … voir `codes.py`. « » = 0x8173/0x8174.
Les octets 0xA1–0xDF (katakana demi-largeur) NE MARCHENT PAS : ils avalent le caractère suivant.

## Limites connues
- Menus système : textes dans EBOOT_60/120.elf du port, traduits sur place par `eboot_fr.py appliquer` (relancer après mise à jour du port ; originaux dans sauvegardes/eboot/).
- Images avec texte (`picture/*.dds`, `staffroll/`) : à redessiner, plus tard.
- Pas encore traités : `pac_*.bin` (7 % de pointeurs → longueur ≤ anglais), `mail.bin`, karuta, shogi,
  `.snt`/`.imb` (noms de lieux), `arms.par` (noms d'armes), `yactplaydata`.

## Style de traduction
- Registre : vouvoiement envers les supérieurs/inconnus polis, tutoiement entre égaux et voyous ;
  parler familier pour les personnages qui disent « ya », « gonna » (Majima, voyous).
- Garder : noms japonais (ordre nom-prénom), suffixes (-san, -sama, -dono, Sensei), termes d'époque
  (tayu, yujo, okami, kamuro, shinzo, ronin, yukaku, ageya, kakemawari, daikan, onryo, kawaraban),
  monnaie (mon, ryo), noms de techniques (Zanshin, jauge de Heat) ; « Heat Action » → « action Heat » (demande utilisateur).
- Lieux : Gion, Kyo, Tsuruya, Tatsuya. « Master » (pour Kiryu, par ses employés) → « patron ».
- Typographie française : espace avant `! ? :` ; guillemets « » ; « !? » conservé tel quel.

## Avancement
- Lot 1 : prologue (auth c00_*) + tutoriel — fait.
- Lot 2 : chapitre 1 (auth c01_*) — fait.
- Lot 3 : menus, objets, quêtes, dictionnaire, techniques, guide (pause.par) — fait (3153/3153).
- Lot 4 : cinématiques auth c02→c12 et c20→c26 — fait.
- Lot 5 : dialogues en jeu (wdr msg), objets, lettres, scénario, tortues, rencontres, foule (pac) — fait (99,8 %, reste = octets parasites). Exception : contenu Hinagiku laissé en anglais (voir JOURNAL.md).
- Lot 6 : armes/objets (arms.par), karuta, shogi, yactplaydata, 18 cartons picture/*.dds redessinés (images.py) — fait.
- Prochains : test en jeu, vérification des accents (œ, ï) et des cartons d'images.
- Pillow : `PYTHONPATH=libs python3 ...` (installé dans libs/). Ne pas régénérer textes_en.json sans fusion (voir JOURNAL).
- Outils ajoutés : `largeur.py` (largeur des lignes par fichier), `recoupe.py FILTRE` (réutilise une
  traduction pour la même phrase coupée autrement). `lot.py` : plafond `cap(en)` au lieu de 255 fixe.
- Méthode : traduire par lots de phrases UNIQUES (même `en` = même `fr`), valider (balises, `max`,
  pas de `?` parasite après `enc`), build, test en jeu avec capture.
