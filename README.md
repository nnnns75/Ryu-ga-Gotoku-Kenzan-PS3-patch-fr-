# Ryu ga Gotoku Kenzan! — patch de traduction française (non officiel)


Traduction française de fan de **Ryu ga Gotoku Kenzan!** (PS3, 2008), réalisée à partir du patch de
traduction anglaise, pour le portage PC *Yakuza-Kenzan-Recomp* (testé sur Steam Deck).

## Contenu traduit
- Cinématiques (sous-titres de tous les chapitres) et dialogues en jeu (~20 000 répliques).
- Menus, objets, armes, quêtes, dictionnaire, techniques, lettres, tutoriels.
- Mini-jeux (karuta, shogi, cee-lo, cho-han, courses de tortues…), rencontres et répliques de foule.
- Menus système du portage (EBOOT) et une partie des cartons d'images.
- Police modifiée pour afficher les accents français.

Environ 99,8 % des phrases sont traduites. Une petite partie des dialogues reste volontairement en
anglais (voir `JOURNAL.md`).

<a href='https://postimg.cc/SY2Vmy2h' target='_blank'><img src='https://i.postimg.cc/SY2Vmy2h/Whats-App-Image-2026-11-30-at-21-17-03.jpg' border='0' alt='Whats-App-Image-2026-11-30-at-21-17-03'></a>

## Captures en jeu
| | |
|---|---|
| ![Sous-titre « Oui... ? »](captures/1_dialogue_oui.jpg) | ![Sous-titre « Y a plus nulle part où fuir... »](captures/2_pont.jpg) |
| ![Sous-titre « On y est presque. Tiens bon encore un peu... »](captures/3_on_y_est_presque.jpg) | ![Noms des armes en combat](captures/4_combat_armes.jpg) |

## Ce que contient ce dépôt
Les **outils** (Python 3, sans dépendance hors Pillow pour les images) et le **dictionnaire de
traduction** `fr_dict.json` ({anglais: français}). Aucune donnée du jeu n'est incluse : le mod se
construit à partir de votre propre copie du jeu et du patch anglais.

## Construire le mod
```
python3 fr.py extract textes_en.json      # extrait le texte anglais de votre installation
python3 lot.py appliquer                  # associe le dictionnaire au texte -> traduction.json
python3 fr.py build traduction.json       # construit mods/patch-fr
python3 controle.py                       # vérifie le résultat
python3 eboot_fr.py appliquer             # (optionnel) menus système du portage
```
Puis, dans le launcher du portage, onglet **Mods** : cocher `patch-fr`.

## Fichiers principaux
- `fr.py` : extraction et construction ; `par.py`, `msgfmt.py`, `tblfmt.py`, `strfile.py` : formats du jeu.
- `lot.py` : gestion des lots de traduction ; `codes.py`, `hankaku.py` : encodage des accents.
- `glossaire.md` : choix de traduction ; `JOURNAL.md` : historique et détails techniques.

Projet de fan, sans lien avec SEGA / Ryu Ga Gotoku Studio. Il faut posséder le jeu.
