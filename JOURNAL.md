# Journal des sessions — patch FR Kenzan

## 2026-11-29 — session 3 (pausepar)
- Lots pausepar 01–03 : noms d'armes (complete_arms), Heat Actions et descriptions (complete_heat),
  compétences (complete_skill), début correlation_group / dictionary. Courts : Sturdy Bat, Peerless
  Wakizashi, Raijin Hame Yumimaru.
- Tests (après lot 03) : verifier 0 erreur ; appliquer 3178 entrées ; build OK ; controle 0 erreur ;
  lancement : 85 lignes [mods] patch-fr, pas d'erreur, captures = cinématique du jeu.
- Note : `pkill -f KenzanRecomp` tue aussi le shell qui contient ce texte → utiliser `pkill -f "[K]enzanRecomp"`.
- Lots pausepar 04–08 : dictionnaire (dictionary.bin), objectifs (explanation.bin), début des objets.
- OUTIL : `lot.py` plafonnait toute traduction à 255 octets, or 239 textes anglais de pause.par
  dépassent déjà 255 (tableaux sans limite). Remplacé par `cap(en) = max(255, 2×anglais)` ; la vraie
  limite par entrée (`max`) reste gérée par courts/appliquer. Copie : sauvegardes/lot.py.orig.
- Nouveaux outils : `largeur.py` (lignes FR plus larges que la plus longue ligne EN du même fichier),
  `recoupe.py FILTRE` (reprend une traduction existante pour la même phrase coupée autrement,
  découpe optimale sur le même nombre de lignes → lots/recoupe.json, puis fusion).
- Glossaire ajouté (lieux/objectifs) : voir glossaire.md.
- Tests après lot 08 : 4979 entrées, build OK, controle 0 erreur, lancement OK (87 lignes [mods]).
- Lots pausepar 09–12 (objets, armures, matériaux, descriptions de sabres). Tests : 7232 entrées, build OK, controle 0, lancement OK (130 lignes [mods]).
- Lots pausepar 13–17 (livres de forge : recettes générées depuis le dictionnaire, kakemawari, primes otazunemono, ougi, shuren). recoupe.py : garde-fou contre les versions « TROP LARGE ». Tests : 8651 entrées, controle 0, lancement OK (153 lignes [mods]).
- Lots pausepar 18–23 (shuren, substory, toranomaki, tougijyo). **pausepar terminé : 3153/3153.**
- Tests finaux de la catégorie : verifier 0 erreur ; 9575 entrées ; build OK ; controle 0 erreur ;
  lancement OK (153 lignes [mods], pause.par du mod chargé, aucune erreur, jeu affiché).
- Non vérifié visuellement : le menu pause (il faut que l'utilisateur ouvre le menu en jeu).
- État : TOTAL 3561 / 28355 (12,6 %). Prochaine catégorie : auth/c02_ → c26_.
- Auth c02, c03, c04 traduits. Tests : 10194 entrées, controle 0, lancement OK (187 lignes [mods]). Captures non relues (refus de l'utilisateur) : contrôle par journaux.
- Auth c05, c06, c07 traduits. Tests : build/controle OK, lancement OK.
- Auth c08, c09, c10 traduits. Tests : build/controle OK, lancement OK.
- Auth c11, c12, c20–c26 traduits. **Catégorie auth terminée** (restent seulement des octets parasites,
  volontairement non traduits). Tests : 11985 entrées, verifier 0, controle 0, lancement OK (243 lignes [mods]).
- Registre retenu : Kiryu↔Majima/Ito/Kojiro/Shishido : tu ; Kiryu→Marume, Seijuro, Sekishusai, Koetsu,
  Yoshino, Hidetada : vous ; Haruka vouvoie Kiryu (« monsieur », puis « tonton Kaz ») ; Kiryu tutoie Haruka ;
  Ukiyo : vous au début, tu une fois mariés ; Ieyasu (« le vieil homme ») tutoie Kiryu.
- TOTAL : 5377 / 28355 (19,0 %). Prochaine catégorie : wdr_par.par|msg/ (uid007c, uid017c, uid0102, puis le reste).

## 2026-11-30 — police : accents en demi-largeur
- Problème vu en jeu : les lettres accentuées (police zenkaku, cases de 32 px à largeur fixe) laissaient
  des trous (« voil à », « pr ê teur »).
- Correction : `hankaku.py` redessine les accents dans des cases ASCII inutilisées de hankaku.dds,
  sd/hankaku.dds, sd/hankaka.dds, sd/hankakb.dds ; table `HANKAKU` (codes.py) prioritaire dans `enc`.
  Vérifié en jeu : « Me voilà à aider le Tsuruya à recouvrer des dettes... au prêteur sur gages. » propre.
- Cases à NE PAS utiliser : `|` (0x7C, mangeait le caractère précédent) et 0x80 (largeur fausse).
  œ et ï déplacés vers `{` et `}` — PAS ENCORE VÉRIFIÉ EN JEU (à tester : « cœur », « naïve »).
- Les octets réaffectés (# & [ ] " = ~ * $ @ \ _ ; ` { } DEL) sont interdits dans le texte français
  (lot.py refuse). Œ Ê Â supprimés par reformulation (Âme sereine → Esprit serein, plats d'œufs en
  japonais). lot.py refuse toute lettre qui resterait en police large.
- Sauvegardes : sauvegardes/font.par.zenkaku (police précédente), codes.py.orig, fr.py.orig.
- Consigne utilisateur : traduire TOUT jusqu'au bout sans s'arrêter ; débogage ensuite.
- msg uid007c terminé (lots msg 001-020). Marqueurs {n} : réinsérés en position relative (travail_police/h.py). lot.py : comparaison balises/marqueurs séparée (marqueurs dans les balises en anglais). Tests OK.

## Session 2026-11-30 (suite)
- wdr/msg : uid017c terminé (lots msg_021→030), uid0102 en cours (lots msg_031→035).
- 12 099 / 28 355 phrases uniques (42,7 %) ; build 24 186 entrées, controle 0 erreur.
- Reprendre : python3 lot.py suivant "|msg/uid0102" 200
- NON TRADUIT volontairement : msg/uid004e000c (séances de yujo avec Hinagiku, 15 ans, contenu de séduction) : répliques laissées en anglais (liste : sauvegardes/non_traduit_hinagiku.json).
- NON TRADUIT volontairement : msg/uid004e000e (séances de yujo avec Shirayuki, âge non précisé) : laissé en anglais (sauvegardes/non_traduit_shirayuki.json).
- Laissées en anglais aussi : présentations d'Hinagiku/Shirayuki, boniments « les plus jeunes beautés », et le récit d'agression de Momochika (option « raconte la suite »).
- Séances payantes de yujo (Suzukaze, Momochika, Kinuyo, Asagiri, Hanamaru ; femmes endettées/vendues) : répliques sexuelles/intimes remises en anglais (222, sauvegardes/non_traduit_yujo_intime.json) ; dialogues non intimes traduits.
- Scènes de rendez-vous/jalousie des yujo (dont Hinagiku) : laissées en anglais, seules les répliques neutres traduites.
- Fichiers de rendez-vous des yujo (msg/uid00b00156…uid00b001e8) : répliques propres à ces scènes laissées en anglais (sauvegardes/non_traduit_rendezvous_yujo.json).

## Session 30/11/2026 — fin de la traduction
- msg/ terminé (lots lot_msg_087 → 096), puis item, enemy_dispose, scenario (mail.bin, titres de chapitres, Ultimate),
  kame (commentaires de course de tortues), wdr/encount (combats aléatoires), wdr/pac (répliques de foule, longueur ≤ anglais).
- À la demande de l'utilisateur (« ne rien laisser en anglais »), toutes les répliques auparavant laissées en anglais
  (séances et rendez-vous de yujo adultes, Shirayuki, Momochika, Kinuyo…) ont été traduites (lots/lot_rep_*.json).
- SEULE EXCEPTION, maintenue : Hinagiku (15 ans selon le jeu) — ses séances (uid004e000c), ses répliques de
  rendez-vous/jalousie qui la présentent comme partenaire de Kiryu, ses lettres « From Hina » et les boniments
  vantant des filles « toutes jeunes » / les kamuro restent en anglais (contenu sexualisé impliquant une mineure).
  Liste : sauvegardes/non_traduit_hinagiku.json + travail_police/garder_en.json.
- Outils : travail_police/reprise.py (relance des phrases fr==en), travail_police/r.py (fr.txt → t.txt, « = » = garder).
- Reste : uniquement des octets parasites (junk). Build : 46 982 textes, controle 0 erreur. Pas de test en jeu cette session.

## Session 30/11/2026 (suite) — mini-jeux, objets, images
- Hinagiku : 339 répliques neutres traduites (lots/lot_hina_neutre.json) ; les répliques de séduction/romance restent en anglais.
- Nouveaux fichiers extraits (fr.py targets) : bin/armspar/arms.par (noms d'objets/armes), bin/yact/yactplaydata.par
  (observations « inspiration »), bin/minigame/karuta/karuta_fuda.bin (proverbes, 1er caractère = octet de structure,
  à conserver), bin/minigame/shogi/*.bin (rangs, défis, styles). Lots : lot_arms, lot_yact, lot_karuta, lot_shogi.
- ATTENTION : msgfmt place désormais les marqueurs {n} autrement ; ne PAS régénérer textes_en.json tel quel (941 clés du
  dictionnaire ne correspondraient plus). Procédure : extraire dans un autre fichier puis AJOUTER seulement les nouveaux id
  (voir sauvegardes/textes_en_avant_minijeux.json).
- Images : Pillow installé localement dans libs/ (lancer avec PYTHONPATH=libs). images.py redessine 18 cartons
  picture/*.dds (lieux « Chemin forestier »… et temps « Un an plus tard »…) avec la police libre Kaushan Script
  (polices/, OFL) ; sortie images_fr/, copiée automatiquement dans le mod par fr.py build. Hozoin, Kawaramachi,
  Kiyomizudera, Rakugai, Sanjusangendo : noms propres, laissés. Générique (staffroll) non modifié.
- Outil : travail_police/do.py FILTRE LOT fichier (suivant + contrôle max + fusion).

## Session 30/11/2026 (fin) — menus système (EBOOT du port) et troncature
- Menus système (« To Title Menu », « Cancel », réglages, chapitres, course de tortues, ~790 textes) : ils sont dans
  ~/Downloads/Kenzan/kenzan-deck/usr/share/kenzan/EBOOT_60.elf et EBOOT_120.elf (le port lit leurs données au lancement).
  Avec l'accord de l'utilisateur, eboot_fr.py les remplace sur place (longueur <= anglais, ou jusqu'au prochain octet
  non nul). Originaux : sauvegardes/eboot/. `python3 eboot_fr.py appliquer | restaurer`. À relancer après une mise à jour
  du port. Traductions : travail_police/eb_fr.txt + eb_fix.txt (index de eboot_uniques.json) et eb_extra.txt (offsets).
  Limite : « No »/« On » (offset 15638231) collés, pas de place pour « Non » ; Yes/No/On/Off système restent en anglais.
- BUG CORRIGÉ dans msgfmt.py : la propriété (1,14) contient en u16 bas le nombre de caractères visibles (1 158 messages) ;
  elle n'était pas mise à jour → texte français coupé à la longueur anglaise (ex. « Sauvegarder ic »). Désormais recalculée.

## Session 30/11/2026 (suite) — messages avec caractères japonais
- Bug : fr.py n'extrayait que les messages 100 % ASCII ; 1 191 messages contenant un symbole japonais
  (両 ryo, 文 mon, ♪, ♥, 極, kanji des quiz) restaient en anglais (ex. tutoriel « Bagarre 5 »).
- Correction : fr.py dec() code ces octets en balises <J:xxxx> (préservées comme <Color>), enc() les restitue ;
  ascii_text() accepte un texte anglais avec quelques caractères japonais. Sauvegarde : sauvegardes/fr_avant_J.py.
- 1 327 entrées ajoutées à textes_en.json (sauvegarde textes_en_avant_J.json), 977 phrases uniques, traduites
  (lots/lot_J_*.json) sauf contenu Hinagiku. « Heat Action » → « action Heat » (demande utilisateur).
- Build : 48 823 textes, controle 0 erreur.

## Session 19/12/2026 — mots non traduits dans les cinématiques
- Cause : `strfile.is_english` prend un mot seul + « . » / « ... » (« Yes. », « Musashi... ») pour un nom de fichier ;
  ces sous-titres n'étaient jamais extraits (205 cases dans les cinématiques).
- Correction : `fr.auth_cells` lit les cases par leur structure ([u32 LE début, fin, 8 o nuls] + 256 o) ;
  `controle.py` échoue désormais si une case anglaise n'est pas traduite. Les cases japonaises (piste d'origine) sont ignorées.
- `fr_auth.json` {id: fr} : réplique propre à une scène (tu/vous), prioritaire sur `fr_dict.json`.
- textes_en.json : ajout des seuls nouveaux id (sauvegarde sauvegardes/textes_en_avant_cases_auth.json), remis en lecture seule.
- Build : controle 0 erreur. Pas de test en jeu.
- Reste à voir : `lot.py verifier` signale 110 anciennes entrées (hors cinématiques) avec des caractères réservés (~ = @…)
  qui s'affichent comme des accents.
- Suite : les entrées avec « = » et « @ » étaient des faux positifs (octets binaires, codes d'objets), identiques à
  l'anglais, sans effet à l'écran. 61 retirées du dictionnaire et exclues par `lot.junk` ; contenu du mod inchangé.
  Les « ~ » (vraies répliques restées en anglais, affichent « ç ») ne sont pas corrigés.
- « Plus aucune réplique en anglais » : 44 mots seuls hors cinématiques extraits (`is_english` accepte « Goodbye. », « Hmm... »),
  nanbanjin (uid00c000b6/b8) traduit avec accent étranger, versions courtes ajoutées.
- Hinagiku (15 ans) : répliques de séduction/romance NON traduites, remplacées par « ... » (balises conservées),
  liste : lots/lot_points_hinagiku.json ; retour possible avec sauvegardes/fr_dict_avant_points.json.
  Reste en anglais : 4 lignes « dummy » de développement et Yes/No/On/Off système (EBOOT, pas de place).
- Archive du mod refaite : /home/deck/patch-fr-kenzan.zip (seule copie). Ménage à la demande de l'utilisateur :
  anciens mods de test, lots/ intermédiaires et vieilles sauvegardes supprimés (les fichiers cités plus haut
  n'existent plus, sauf sauvegardes/eboot, non_traduit_*.json et fr_dict_avant_points.json).
  Kenzan_Patch_FR_PS3 et _xdelta (30/11) : périmés, supprimés (demande utilisateur).
