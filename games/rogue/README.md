# ROGUE — Apple II + carte E-Z Color (TMS9918A), ou double haute résolution

<img src="screenshots/dungeon.png" width="432" alt="ROGUE sur le moniteur de la carte E-Z Color : salle, aventurier, monstres, HUD">

Un roguelike « Berlin Interpretation » : 13 étages générés, champ de vision
à la torche (shadowcasting), cinq sortes de monstres puis le démon de la
profondeur 13, un sac de 26 objets, des bonus à durée (épée, tunique,
amulette, torche), des dagues à lancer, des fosses cachées, une seule vie.

C'est le `TMS_Rogue` de [POM1](https://github.com/habib256/pom1) (Apple-1 +
carte P-LAB TMS9918, `sketchs/tms9918/game_rogue`, même auteur), porté sur
Apple II avec la **E-Z Color Graphics Interface** de Steve Ciarcia (BYTE,
août 1982) : le même TMS9918A, son propre moniteur couleur. La logique du jeu
est celle de POM1 instruction pour instruction ; le portage a changé l'accès
au matériel, ajouté les sons, et séparé le jeu de son affichage pour qu'une
**version DHGR** (Apple //e 128 Ko ou //c, sans la carte) partage le même
cœur sur la même disquette.

    make            # -> ../../dist/ROGUE.dsk (+ ../../dist/woz/ROGUE.woz)
    make run        # POM2 en Apple II+ avec la carte dans l'emplacement 4
    make test       # lanceur, détection, VRAM, timing VDP, sons, DHGR //e et //c, carte POM2, Mockingboard

## Quelle version démarre ?

`HELLO` lance `ROGUE`, un petit lanceur qui choisit :

1. **carte E-Z Color trouvée** (n'importe quel emplacement libre sauf le 3,
   détectée automatiquement ; l'emplacement du lecteur de démarrage n'est
   pas sondé) → `ROGUE.TMS`, sur tout Apple II (II+ 48 Ko suffit). L'écran
   Apple dit dans quel emplacement est la carte et rappelle les touches : **le
   jeu s'affiche sur le moniteur de la carte**.
2. **pas de carte, Apple //e 128 Ko ou //c** → `ROGUE.DHGR`, la version
   double haute résolution (section « Version DHGR » ci-dessous).
3. **ni l'un ni l'autre** (II, II+, //e 64 Ko sans carte) → un message clair
   sur l'écran Apple : ce dont ROGUE a besoin, comment brancher la carte,
   comment faire dans POM2 ; une touche rend le DOS.

## La version DHGR (Apple //e 128 Ko, //c)

<img src="screenshots/dhgr_x2_game.png" width="432" alt="ROGUE.DHGR : l'aventurier au centre de la fenêtre, un troll, une cuirasse, une épée, des éboulis, la porte au crâne">
<img src="screenshots/dhgr_x2_boss.png" width="432" alt="ROGUE.DHGR : le démon de la profondeur 13, quatre cases, face à l'aventurier">
<img src="screenshots/dhgr_x2_hit.png" width="432" alt="ROGUE.DHGR : un spectre touché (entaille de lumière), la porte, l'escalier sous un autre fantôme">
<img src="screenshots/dhgr_x2_title.png" width="432" alt="ROGUE.DHGR : le titre et sa grande bannière ROGUE">

`ROGUE.DHGR` est le même jeu (même cœur, mêmes touches, mêmes sons) affiché
sur l'écran de l'Apple en **double haute résolution couleur** (140 × 192
pixels de 16 couleurs) au lieu du moniteur de la carte. Il démarre seul sur un
//e 128 Ko ou un //c sans la carte (`BRUN ROGUE.DHGR` marche aussi).

Le donjon y est vu **à la manière de ROGUE X2**, la variante « ×2 en
couleur » du Rogue HGR de [POM1](https://github.com/habib256/pom1)
(`sketchs/gen2/game_rogue_x2`) : au lieu de la carte entière en petit (la
première version DHGR montrait l'image TMS divisée par deux en largeur :
[`screenshots/dhgr_old_halved.png`](screenshots/dhgr_old_halved.png), jugée
bien moins belle que la TMS9918), une **fenêtre de grandes cases** :

- **9 × 5 cases de 14 × 32 pixels** (126 × 160, lignes 0 à 159), une case =
  deux groupes de 7 pixels DHGR exactement (4 octets chacun) : chaque case
  s'écrit octet par octet, sans décalage ;
- **centrée sur l'aventurier**, qui reste dans la case du milieu (4, 2) :
  chaque pas fait défiler la fenêtre d'une case, elle peut déborder de la
  carte (cases noires) ; une action sans déplacement (coup, repos, vol de la
  dague, sac) la laisse en place. ROGUE X2 a 8 × 5 cases, le héros en
  (3, 2), une demi-case à gauche du centre ; 9 colonnes le mettent
  vraiment au milieu, avec 4 cases de chaque côté (le rayon de la torche
  éteinte est 3) ;
- **des dessins faits pour cet écran** (depuis le 2026-12-27), dans un ton
  *dark fantasy* : chaque sprite et chaque tuile utilise les 14 × 32 pixels
  de sa case en **16 couleurs**, avec un contour noir qui le détache du
  décor. Ils sont en texte, un caractère par pixel, dans
  [`src/gfx/dhgr_art.txt`](src/gfx/dhgr_art.txt) : pour en changer un,
  l'éditer puis `make` ([la planche](screenshots/dhgr_x2_atlas.png)) ;
- **le décor a du relief** : un mur au-dessus d'une case éclairée montre sa
  façade de briques (parfois une torche ou une niche à crâne), les autres
  murs leur dessus, plus sombre ; le sol éclairé se distingue du noir de
  l'inconnu ;
- un **coup reçu** barre le sprite d'une entaille de lumière le temps d'un
  tour ;
- le **HUD** (lignes de texte 20 à 23), le **titre**, la **mission**, le
  **sac**, l'**aide**, la **mort**, la **victoire** restent l'image TMS
  divisée par deux (caractères 4 × 8, police 3 × 7 dessinée à la main) :
  32 colonnes de texte y tiennent ; le « ROGUE » du titre devient une
  grande bannière (lettres TMS ×2 en largeur, ×4 en hauteur, jaune → orange
  → rouge).

| Qui | Dessin |
|---|---|
| l'aventurier | chevalier en armure noire, heaume à cornes, cape sang, grande épée |
| zombie (UNDEAD) | cadavre voûté, côtes à nu |
| fantôme | spectre en linceul bleu, regard d'aigue-marine |
| squelette | guerrier d'os, lame et bouclier |
| troll | brute verte à défenses, massue cloutée |
| DEATH | robe noire bordée de violet, faux |
| le démon (2 × 2 cases) | rouge sang, ailes, braise dans la poitrine |
| porte, escalier, fosse, éboulis | bois et crâne ; marches vers une lueur ; pieux ; rochers |

Dans le sac et le HUD, les icônes d'objets restent d'une seule couleur (celle
de la TMS9918), redessinées à la main en 8 × 16.

**Double tampon.** Le jeu dessine chaque tour sur la **page DHGR cachée**
(seulement les cases dont le contenu a changé par rapport à ce que cette page
montre, puis ses lignes de HUD), puis la montre au **début du balayage
vertical** suivant (//e : `$C019` ; le //c n'a pas ce registre : la page
change aussitôt, une image peut se déchirer) : on ne voit jamais une image en
cours de dessin. Pendant que le jeu attend la touche suivante, l'autre page
rattrape la première (une touche l'interrompt : le tour passe avant) ; les
pages pleines (sac, aide…) sont dessinées sur la page montrée, octet par
octet à leur valeur finale.

**Mémoire.** Les deux pages DHGR prennent `$2000-$5FFF` (principale et
auxiliaire) : DOS 3.3 charge `ROGUE.DHGR` à `$0800`, puis le jeu le
**libère** : les dessins (8 Ko) partent en **mémoire auxiliaire** (`$6000`),
le moteur d'affichage dans la RAM de la carte langage
(`$D000-$EF55`, la ROM du moniteur recopiée en `$F800-$FFFF`), `$9600-$BFFF`
reçoit la BSS, les constantes et les morceaux du Mockingboard. Pour **sortir** (ESC au titre, ESC puis Y en jeu, Ctrl-RESET),
le jeu pose une marque et **redémarre la disquette** : son `HELLO` voit la
marque, dit « ROGUE: BYE! » et s'arrête au prompt BASIC, DOS 3.3 revenu
(la façon de DIRTBIKE). Détail dans [docs/PORT.md](docs/PORT.md) §3 et §6.

**Vitesse** (//e, `tests/test_dhgr.py`, mêmes donjons à chaque version) :
d'une touche à la nouvelle image affichée, un **pas** (la fenêtre défile)
prend 94 000 cycles en médiane (0,09 s ; 75 000 avec les anciens dessins à
une couleur), 118 000 pour 9 pas sur 10, au plus 143 000 ; une action sans
pas (un coup) 5 000 en médiane (un mur : rien ne
change), 52 000 pour 9 sur 10 (un monstre : son flash, les monstres qui
bougent, le HUD) ; une page pleine (sac, aide) ~0,3 s comme avant. Le son et
le rattrapage de l'autre page viennent après l'image.

Tests : `tests/test_dhgr.py` (a2shot //e et //c, ~10 s, dans `make test`)
compare la page montrée, octet par octet et dans les deux banques, à l'image
que `tools/x2_dhgr.py` calcule depuis l'écran TMS virtuel (aussi la page
cachée à chaque attente de touche, et sur dix écrans virtuels au hasard dont
sept vues de jeu, la fenêtre au-delà de chaque bord), vérifie avec
`storewatch` que chaque octet de chaque page est écrit une seule fois par
mise à jour, que l'écran virtuel aux 89 points de contrôle est celui d'avant
(`tests/dhgr_screens.txt` : le cœur n'a pas changé), et sur `dist/ROGUE.dsk`
que ESC et Ctrl-RESET ramènent au BASIC ; `tools/profile_dhgr.py` dit où
passent les cycles d'un tour, `tools/shots_dhgr.py` refait les images
ci-dessus (chacune vérifiée contre le modèle).

## Touches

| Touche | Action |
|---|---|
| `I` `J` `K` `L`, flèches | se déplacer (← → sur tout Apple II, ↑ ↓ sur //e) ; foncer sur un monstre = l'attaquer |
| `B` | le sac ; une lettre `A`..`Z` utilise l'objet (épée, tunique, amulette, torche = bonus à durée ; ration, potion = soin ; parchemin = carte) |
| `T` | lancer une dague, puis une direction |
| `.` | se reposer un tour |
| `H` ou `?` | aide (sur l'écran de la carte) |
| `S` | son oui / non (aussi affiché sur l'écran Apple) |
| `ESC` | au titre : retour au DOS ; en jeu : « QUIT TO DOS? Y OR N » (`ROGUE.DHGR` : la disquette redémarre et s'arrête au BASIC, « ROGUE: BYE! ») |
| Ctrl-RESET | retour au DOS (`ROGUE.DHGR` : de même) |

Au titre, `B` (code caché de POM1) mène droit à la salle du démon.

## Sons

Sur le haut-parleur de l'Apple : mur heurté, porte, objet ramassé, coup
porté, monstre tué, dague lancée, bonus, soin, parchemin, morsure, fosse,
escalier, niveau gagné, salle du démon ; un air au titre, un glas à la mort,
une fanfare à la victoire. Le détail est dans [docs/PORT.md](docs/PORT.md).

**Mockingboard** (depuis le 2026-11-16) : si une carte est dans un
emplacement libre (l'E-Z Color dans un autre), les mêmes sons et les mêmes airs
passent par son AY, joués sur l'interruption de son minuteur à 50 Hz : le jeu
n'attend plus la fin d'un son (le suivant le remplace), les airs ont une
seconde voix une octave plus bas, le haut-parleur se tait. `S` coupe aussi le
Mockingboard ; ESC et Ctrl-RESET l'arrêtent avant de rendre la main à DOS.
`ROGUE.DHGR` aussi (//e et //c, le 4c du //c dans l'emplacement 4).

## Dans POM2

    make run                                    # = POM2 --preset ii+ --slot 4=ezcolor ../../dist/ROGUE.dsk

ou, dans POM2, *Slot Config* : carte `ezcolor` dans un emplacement libre, puis
*Display ▸ Card Monitor* pour voir le moniteur de la carte à côté de l'écran
Apple (ou l'écran principal sur « Card video »). Pour entendre le Mockingboard :
la carte E-Z Color dans l'emplacement 5 et un Mockingboard dans le 4. `APPLE2_RUN_FLAGS` change
l'emplacement (`make run APPLE2_RUN_FLAGS="--slot 2=ezcolor"`).

Les tests tournent sur `a2run --ezcolor=N` (émulateur C du dépôt, rendu PNG
du VRAM par `dev/tools/tms9918.py`, `build/tests/*.png`) et, depuis le
2026-10-31 (cœur POM2 ba7f04da), sur la vraie carte de POM2 :
`tests/test_rogue_pom2.py` lance `a2shot --ezcolor=N` (fenêtre d'accès du
TMS9918A comme sur le silicium), photographie le moniteur de la carte
(`build/tests/pom2_*.png`), vérifie que le VRAM et les registres sont ceux
d'a2run octet pour octet (titre, premier donjon à graine fixée, 200 touches de
jeu) et qu'aucun accès n'est perdu (`vdp_dropped` = 0, aussi jusqu'à la
profondeur 2) ; la carte dans les emplacements 1, 2, 5, 7 (le 6 est au Disk
II), sans carte sur ][+ et sur //e 128K. Toujours de l'émulation, pas du
matériel réel.

## Documentation

- [docs/PORT.md](docs/PORT.md) — ce qui a changé depuis POM1, détection,
  sons, carte mémoire ;
- [docs/VIDEO_API.md](docs/VIDEO_API.md) — l'interface entre le cœur du jeu
  et ses deux affichages (TMS9918, DHGR) ;
- [TODO.md](TODO.md).

## Crédits

- Jeu : VERHILLE Arnaud (POM1, 2026), GPL-3.0. La vue DHGR reprend le
  dessin de ROGUE X2 (POM1, `sketchs/gen2/game_rogue_x2`, même auteur) :
  fenêtre centrée sur le héros, grandes cases. Ses images
  (`src/gfx/dhgr_art.txt`) sont propres à ce portage.
- Tuiles et sprites de la version TMS9918 : **SCROLL-O-SPRITES de Quale** (mai 2013, CC-BY-3.0),
  découpés par les outils de POM1 (`tileset_rogue.inc`, `sprite_pats.inc`).
- Démon de la profondeur 13 : Hexany Ives, *Monster Menagerie*
  (`creature_024.png`, CC0).
- Shadowcasting : Björn Bergström (RogueBasin, 2002).
- Carte E-Z Color Graphics Interface : Steve Ciarcia, BYTE, août 1982.
