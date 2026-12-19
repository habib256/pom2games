# WARGALAGA II

**Lot 10, l'allure de Warblade (2026-10-30)** : le terrain est encadré de
deux murs texturés (roche bleue, chair orange, cristal violet, mousse verte :
un par quart de partie), le HUD loge dans les murs (vies, armure, jauges S
et B, T, lettres EXTRA à gauche ; multiplicateur et minuteries x2/x5, tir
auto, bouclier, gel en barres qui se vident, rang et marques à droite ;
score, HI et crédits en haut). Les formations ont des formes (bloc, briques,
pyramide, losange, V, ailes, damier…) avec des rangées en quinconce et deux
espèces d'aliens bicolores ; le boss, deux fois plus grand, glisse d'une
cellule à la fois ; en fin de partie, l'écran **GAME BONUSES** paie les
crédits restants, le rang et les niveaux bonus parfaits. Inspiré des
captures du site officiel de Warblade, sans en reprendre ni dessins ni
niveaux.

<table><tr>
<td><img src="screenshots/title.png" width="380" alt="WARGALAGA II : l'écran titre et son menu"></td>
<td><img src="screenshots/demo.png" width="380" alt="Niveau 6 : un losange de deux espèces entre les murs de roche"></td>
</tr></table>

<table><tr>
<td><img src="screenshots/big.png" width="380" alt="Niveau 3 : les gros aliens au-dessus d'une pyramide en quinconce"></td>
<td><img src="screenshots/demo-boss.png" width="380" alt="Le boss du niveau 25 et son escorte"></td>
</tr></table>

**Progression revue (2026-10-27)** : niveau 1 à 16 ennemis et un plongeur
maximum, montée progressive des effectifs et des tirs ; kamikaze au niveau 4,
bonus au niveau 8, comme dans Warblade.
Quatre courbes d'entrée, pièces d'or prévisibles dans le premier paquet,
démo des niveaux 1, 3, 4, 8 et 25 (dont le bonus et le boss).
[Recherche, comparaison et réglages](docs/warblade-difficulty.md).

**Lots 1 à 9 faits (2026-10-23)**, reste la validation sur vraies machines —
démarrage ProDOS, horloge
VBL, étoiles, vaisseau et tirs, jusqu'à 40 aliens qui entrent en vagues, se posent
en formation qui respire, plongent et bombardent ; collisions, explosions,
vies, armure, score et HUD, GAME OVER, à 30 i/s ; son (musique PT3 et
bruitages sur Mockingboard, bruitages au haut-parleur, S coupe la musique) ; 32 bonus
qui tombent (une silhouette pleine par famille, signe découpé : tuiles, gemmes,
canon et ses tirs, [aperçu](screenshots/bonus.png) ; au ramassage, son nom
au milieu du terrain et un son, bonus ou malus), jauges S/B/T, armes double et triple, tir automatique, ×2/×5,
bouclier, gel ; 100 niveaux en paquets, boss, soucoupe ; boutique et rangs ;
sous-jeux Meteor Storm (à la Warblade : l'icône termine le niveau, jauge de vitesse
à côté du vaisseau, barre de distance, rochers de trois tailles, prime au pourcentage,
[aperçu](screenshots/storm.png)) et Memory Station ; écran titre (image LZ4FH,
menu, aide), **mode démo** qui rejoue une partie de l'autopilote, records
`HIGHSCORES` avec initiales, choix clavier / manette retenu ; **modes EASY, NORMAL, HARD, ACE** :
on commence en EASY, battre le boss du niveau 25 dans le mode le plus dur ouvert ouvre le suivant
(retenus dans `HIGHSCORES`) ; tirs et bombes blancs (les étoiles sont colorées). Plan et état :
[`TODO.md`](TODO.md) ; référence du jeu modèle :
[`docs/warblade-reference.md`](docs/warblade-reference.md).

    make            # ../../dist/WARGALAGAII.po
    make run        # POM2, //e enhanced
    make run-iic    # POM2, //c
    make test       # ~5 min : volume, cadence NTSC/PAL, oracles, banc, écrans, son, boutique, sous-jeux, titre, démo, records
    python3 tools/profile.py [--shots 10]   # cycles par image et par routine

Shoot'em up fixe dans l'esprit de **Warblade** (Edgar M. Vigdal, PC/Mac 2003),
lui-même réécriture de son *Deluxe Galaga* (Amiga, années 1990) : vaisseau
en bas de l'écran, gauche/droite seulement, aliens qui entrent en vague, se
rangent en formation puis plongent ; pièces et bonus qui tombent, boutique
tous les 4 niveaux, boss tous les 25, 100 niveaux qui bouclent plus durs,
rangs gagnés avec 6 marques de couleur, sous-jeux Meteor Storm et Memory
Station. Ce n'est **pas un portage** : aucun code ni aucune donnée de
Warblade n'est repris ; on reprend les règles, réduites à ce que tient un
Apple II.

Sources cherchées pour « WarGalaga » : rien sous ce nom dans ce dépôt, dans
`~/src` ni dans [POM1](https://github.com/habib256/pom1). POM1 a en revanche
un **TMS Galaga** (`sketchs/tms9918/game_galaga/TMS_Galaga.asm`, 5 127 lignes,
carte TMS9918, sprites matériels) : 3 aliens à la fois, 4 plongées
(droite, zigzag, diagonale, boucle), formation qui oscille, super boss tirant
en rosace (table d'angles), bonus double/triple/bouclier/crâne. Il ne se
porte pas (tout repose sur les 32 sprites matériels du TMS9918), mais ses
plongées et son réglage par vague servent de point de départ aux tables.

## Machine cible

**Apple //e enhanced ou //c, 128 Ko, 65C02, ProDOS 8** (choix de
l'utilisateur, 2026-10-22). Pas de version II+. Même profil que
[CHROMABREAK](../chromabreak/README.md), dont on reprend l'amorce, le
démarrage et la cadence.

- **65C02 exigé** (`STZ`, `BRA`, `PHX/PLX`, `(zp)`, `TRB/TSB`, mode décimal
  fiable pour le score BCD) : //e *enhanced* ou //c. Une //e non améliorée
  (NMOS) reçoit un message au démarrage et rend la main, comme
  CHROMABREAK (`dev/lib/prodos/sysboot.s`, test `INC A` = `NOP` sur NMOS). IIgs : non visé
  (polarité VBL différente, `apple2frame` l'exclut) ; s'il démarre, tant
  mieux, sans test.
- **128 Ko** : la mémoire auxiliaire sert de réserve (dessins d'aliens et
  leurs variantes de couleur, trajectoires, musiques PT3, écrans), copiée en
  mémoire principale entre deux niveaux. `/RAM` est réclamé au démarrage et
  reformaté à la sortie (`dev/lib/prodos/video.s`,
  `PD_VIDEO_DISCARD_RAM`, comme CHROMABREAK).
- **ProDOS** plutôt que DOS 3.3 : 128 Ko, gestionnaire d'interruptions
  officiel (`ALLOC_INTERRUPT`, nécessaire pour l'interruption VBL du //c
  et pour la Mockingboard), fichiers de scores simples, volume **140 Ko**
  (`.po`, 280 blocs : décision du 2026-10-22, pas de 800 Ko).

### HGR partout, DHGR plus tard

| | HGR (280×192, 6 couleurs) | DHGR (140×192, 16 couleurs) |
|---|---|---|
| Octets par ligne | 40, une banque | 80, moitié principale / moitié auxiliaire |
| Même surface de sprite | 1× | ~2× les octets, plus 2 bascules de banque (`$C054/$C055` avec 80STORE) par ligne |
| Effacement d'une page (bench) | 51 514 cycles | 207 865 (chemin C, lot 4 en cours) |
| Petit sprite (bench, chemins C) | `hgr_blit7` 4×8 : 1 708 | `dhgr_sprite` 2×2 masqué : 5 158 |
| Lu par les données en mémoire aux | oui (la vidéo n'y est pas) | non : la vidéo occupe aux `$2000-$5FFF` |

Estimation pour un alien de 14×10 points HGR (3 octets par ligne une fois
prédécalé) : ~600 cycles pour le dessiner en `ORA` sur fond noir, ~400 pour
l'effacer (`STA` de zéros), soit ~1 000 par alien qui bouge et par image.
Le même alien en DHGR coûte ~2 000-2 200. Avec le budget d'une image à
30 i/s (ci-dessous), HGR fait bouger ~18 aliens par image, DHGR ~8-9.
**Choix (2026-10-22) : HGR double tampon partout**, jeu comme écrans fixes
(titre, boutique, Memory Station). La DHGR 16 couleurs des écrans fixes
est remise à **plus tard** ; elle prendrait aux `$2000-$5FFF` à la réserve.

Couleurs HGR : les sprites colorés se déplacent par pas de 2 points (la
couleur dépend de la parité de colonne) ; sept prédécalages couvrent un
groupe de 14 points (2 octets), chacun avec le bon bit de palette par octet
(note `x = 14*n` de `dev/lib/hgrc`). Le fond est noir avec des étoiles :
pas de sauvegarde du fond sous les sprites. La formation posée est tracée en
`STA` et effacée en zéros ; ce qui vole (plongeurs, tirs) est tracé et
effacé en `EOR`, dans l'ordre inverse du tracé, ce qui rend la formation
dessous intacte sans la redessiner (lot 2, `src/render.s`).

### Aliens : peu de dessins, plusieurs couleurs

Au départ **6 dessins de petits aliens, 2 de gros aliens (niveau 3 de chaque
paquet, porteurs des marques de rang) et 1 boss**, chacun en **4 teintes** :
les 25 paquets de 4 niveaux prennent le dessin `n mod 6` et la teinte
`n div 6` (24 combinaisons ; le boss garde sa teinte par niveau 25/50/75/100).
D'autres dessins plus tard.

En HGR, une teinte n'est pas un attribut : un point coloré est un point
allumé sur une colonne paire ou impaire, et le bit 7 de chaque octet choisit
le groupe (0 : violet / vert ; 1 : bleu / orange) ; deux points voisins
allumés donnent du blanc. Le dessin est donc tracé en « cellules » de
2 points (forme) et `tools/sprites.py` en tire les 4 teintes : violet =
point de gauche de chaque cellule, vert = point de droite, bit 7 à 0 ;
bleu et orange idem avec bit 7 à 1. Le blanc (les deux points) reste
disponible pour les reflets ; un même octet ne peut mélanger les deux
groupes. Les teintes sont **précalculées**, pas appliquées au dessin par un
`AND` (+3 cycles par octet, ~90 par alien, ~9 % du rendu des aliens).

Coût des tables : petit alien 14×10, 3 octets × 10 lignes × 7 phases ×
2 images d'animation = **420 octets** par dessin et par teinte ; 6 × 4 =
10 Ko. Gros alien 21×16 : 4 × 16 × 7 × 2 = 896 octets, 2 × 4 = 7 Ko.
Tout est rangé en mémoire aux ; seul le jeu du paquet courant (un petit,
un gros, ~1,3 Ko) est copié en `$1700-$1C0F` (`LOWBSS`) à chaque téléportation, avec le
vaisseau, les tirs et les bonus (~1,5 Ko).

### Cadence

Une image = **2 rafraîchissements** : 30 i/s NTSC, 25 PAL (comme
CHROMABREAK ; le jeu est donc ~17 % plus lent en PAL, c'est accepté : pas
de vitesses recalculées par seconde). Le faisceau mesure
17 030 cycles par rafraîchissement NTSC (20 280 PAL) ; le budget du dépôt
(`dev/bench/budgets.json`) en garde 2 × 17 030 − 6 000 = **28 060** pour le
rendu et la logique, les 6 000 réservés couvrant la musique et l'horloge
sous IRQ. Répartition visée (NTSC) :

| Poste | Cycles |
|---|---:|
| Logique : formation, plongées, tirs, collisions, bonus | ~5 000 |
| Vaisseau + ~10 tirs + ~6 objets qui tombent | ~3 000 |
| Étoiles (~24, 1 octet chacune, effacer + poser) | ~1 500 |
| HUD : un chiffre au plus par image (`hgr_hud8` : 6 033 pour 5 chiffres) | ~1 000 |
| Aliens : ~18 qui bougent à ~1 000 | ~17 500 |
| **Total** | **~28 000** |

La formation « respire » par petits pas : une rangée bouge par image, les
autres restent en place (règle « ne redessiner que ce qui change »). Plus
de ~18 aliens en mouvement (boss, vagues kamikaze) : on passe en 3
rafraîchissements par image (20 i/s, 45 090 cycles utiles) **sans changer la
vitesse du jeu**, car la logique avance d'un pas fixe par paire de
rafraîchissements, comptés par l'horloge (VBL), pas par image dessinée.

L'horloge vient du VBL : scrutation de `RDVBLBAR` (`$C019`, bit 7 à 0
pendant le VBL) sur //e (`apple2frame`). Le //c n'a pas de VBL lisible de
la même façon (`$C019` y est un drapeau d'interruption verrouillé) : on
prend l'**interruption VBL du firmware souris intégré** (mode 9,
`dev/lib/apple2c/apple2vbl.s`, commun avec CHROMABREAK, et `dev/lib/mouse`). C'est une source de temps,
pas une entrée : la souris n'est jamais lue. Alternative écartée :
programmer l'IOU soi-même (`$C05B`, acquittement par `$C070`) ; la ROM
du //c sert déjà ces interruptions par le firmware souris, et le chemin
mode 9 est celui que CHROMABREAK a testé sur les ROM 16 et 32 Ko. L'horloge
ne dépend ni du son ni de la carte présente.

### Son : avec ou sans Mockingboard

La Mockingboard est **facultative**. `mb_detect`
(`dev/lib/apple2/mockingboard.asm`) cherche une carte au démarrage, slots
7 à 1 sur //e, et la **Mockingboard 4c** sur //c (carte interne d'Ian Kim,
2016, vue en slot 4 : la détection la réveille à `$C403` et peut masquer la
ROM souris du slot 4, donc détecter **avant** d'installer l'horloge VBL du
//c ; que ce VBL reste utilisable avec une 4c est **à vérifier sur
machine**).

- Avec carte (`src/sound.s`) : musique **PT3** sur la première puce AY —
  module écrit par `tools/pt3.py` (morceau original de `tools/sound.py`),
  joué par le lecteur de Vince Weaver (`dev/lib/apple2/pt3/`, 0BSD) ; lecteur
  et morceau en **mémoire aux à `$2000`**, appelés par l'interruption du
  timer 1 de la VIA à 25 Hz (`MUS_HZ`, tempo indépendant des images et du
  PAL) via des trampolines à `$1FE0` ; bruitages sur la seconde puce.
  Pendant la lecture ou l'écriture de `HIGHSCORES`, ProDOS masque les
  interruptions (~0,8 s, moteur compris) : la puce de musique se tait avant
  (`mus_hush`), plutôt qu'une note tenue.
- Sans carte : haut-parleur. **En jeu, bruitages seulement**, non
  bloquants, joués **dans l'attente du VBL** avant la bascule (le temps
  libre de l'image, jamais plus) ; **musique seulement hors jeu** (titre,
  boutique, fins), à deux voix (`duet`), où elle peut bloquer (décision du
  2026-10-22).

Le jeu se joue et va à la même vitesse dans les deux cas.

Pas de voix numérisées : `dev/lib/audio` (`sample_player.s`) est bloquant ;
au mieux un très court échantillon hors jeu (un mot au titre).

### Commandes

| Clavier | Manette | Effet |
|---|---|---|
| ← → (ou J / L) | X | déplacer le vaisseau |
| Pomme ouverte, ESPACE | bouton 0 | tirer (tir automatique si acheté) |
| Pomme fermée | bouton 1 | démo : revenir au titre |
| ↑ ↓ ← → RETURN (ou ESPACE), ESC | Y, bouton 0 | boutique (← ↑ monter, → ↓ descendre, ESC : sortir) |
| ↑ ↓ ← → (ou I K J L), RETURN (ou ESPACE), ESC | X, Y, bouton 0 | Memory Station (retourner une carte, ESC : sortir) |
| Pomme ouverte, ESPACE tenus | bouton 0 tenu | Meteor Storm : accélérer (relâcher : ralentir) |
| ESC | | en jeu : retour au titre (record possible) ; au titre : quitter vers ProDOS |
| S | | musique coupée / remise (en jeu et au titre) ; les bruitages restent |
| TAB | | en jeu : clavier ↔ manette (le centre est la position de repos du manche au début de la partie ou au TAB, zone morte autour) |
| RETURN, ESPACE | bouton 0 | titre : jouer |
| J (ou TAB), H | | titre : clavier ↔ manette (retenu dans `HIGHSCORES`), aide |
| M | | titre : le mode suivant parmi ceux ouverts (EASY, NORMAL, HARD, ACE) |
| lettres, chiffres, `.`, ← ou DELETE, RETURN | Y, bouton 0 | initiales d'un record (3 caractères) |

Titre : le menu reste ~10 s, puis les records ~8 s, puis le **mode démo**
(niveaux 1, 3, 4, 8 puis 25 : petits, gros, kamikaze, bonus et boss,
~100 s en NTSC, ~120 s en PAL, « DEMO » au milieu) ; une
touche ou un bouton revient au titre. GAME OVER : le titre après le tir ou
~8 s, avec la saisie des initiales si le score entre dans les 8 records.

Pas de souris : elle n'apporte rien à ce jeu (choix du 2026-10-22).

Sur //e, les touches tenues se lisent : `$C010` bit 7 (une touche est
enfoncée) et les boutons/pommes `$C061/$C062` en continu, donc gauche/droite
se tiennent sans attendre l'auto-répétition. La manette est lue pendant
l'attente du VBL (temps de lecture des paddles jusqu'à ~3 ms, compté comme
dans `chromabreak/src/timing.s`). Manette : port jeu du //e, prise DB-9 du
//c.

## Mémoire

Carte après la réorganisation du 2026-10-30 (`src/game.cfg`, `build/game.map`) :
la RAM principale `$6000-$BDE4` garde **~1,9 Ko libres** (13 octets avant).

| Zone | Usage |
|---|---|
| `$0050-$00CF` | page zéro du jeu et de cc65 ; depuis le 10-30 aussi les variables les plus lues (entrées, `aux_fetch`, bruitages, 24 octets de l'état : niveau, vies, vaisseau…) : un octet et un cycle de moins à chaque accès. Libres : `$B9-$CF` |
| `$00D0-$00EF` | page zéro du lecteur PT3 (gardée entre deux ticks) ; `$F0-$FF` libres |
| `$0200-$03CF` | zone `LOW2` : trajectoires de plongée (`FLIGHT`), Meteor Storm (`STORM2`), calibrage de la manette, copiés de `WG2.AUX` au démarrage ; `$03D0-$03FF` : vecteurs ProDOS |
| `$0400-$07FF` | page texte 1, jamais affichée en jeu : les fiches de dessin de `render.s` (`TXT0-7`, 8 fenêtres de 120 octets entre les trous des cartes `$x78-$x7F`, `$xF8-$xFF`) ; `fail` efface l'écran texte avant d'écrire |
| `$0800-$0FFF` | Meteor Storm (`storm.s`), lecteur et script de la démo (`LOWM`), copiés de `WG2.AUX` |
| `$1000-$12FF` | tables de lignes `hgr_lo`, `hgr_hi`, `hgr_hi2` (segment `ROWS`) |
| `$1300-$16FF` | tampon ProDOS (`IOBUF` : démarrage, `HIGHSCORES`) |
| `$1700-$1C0F` | `LOWBSS` : sprites prédécalés du paquet courant, records ; **au démarrage** le code qui ne sert qu'une fois (`BOOT` : vérifications, chargement de `WG2.AUX`, trampolines, tables de lignes, messages d'erreur), que `WG2.SYS` y copie |
| `$1C40-$1FDF` | données résidentes (`HIDATA` : icônes…) ; `$1FE0-$1FFF` trampolines vers l'aux |
| `$2000-$3FFF`, `$4000-$5FFF` | pages HGR 1 et 2 (la 2 : tampon de lecture de `WG2.AUX`, puis overlays boutique / titre) |
| `$6000-$6280` | `timing.s` en premier : ses boucles d'attente ne changent pas d'adresse (une page franchie = un cycle de plus par tour ; `.assert`) |
| `$6281-$BDE4` | code, données, BSS du jeu |
| `$BDE5-$BEFF` | sauvegarde de la page zéro par le crt0 (dans la page de la pile C : pas de code C) ; `$BF00` page globale ProDOS |
| aux `$2000-$2B55` | lecteur PT3 et morceau (face à la page HGR 1 : jamais d'adresse de code principal, un `until` de test ne s'arrête pas dans l'interruption) ; trampolines en aux `$1FE0` |
| aux `$3000-…` | dessins × teintes des paquets (copie par `AUXMOVE` entre deux niveaux) |
| aux `$7000-$8FFF` | overlay : boutique, Memory Station, écran titre (copié en `$4000`) |
| aux `$9000-$BAFF` | Meteor Storm et démo (`$9000`), données résidentes (`$9800`), fiches de niveau (`$9C00`), murs (`$A200`), boss (`$AA00`), rochers (`$B100`), textes des ramassages (`$B600`), `LOW2` (`$B900`) |

Réserves encore libres (données seulement, par `AUXMOVE`) : aux `$0200-$1FDF`
(~7,5 Ko), aux `$BB00-$BFFF` (1,25 Ko), la carte langage aux (16 Ko, `/RAM`
étant réclamé ; il faudrait `ALTZP`, donc couper les interruptions pendant
l'accès), et les fins de zones de `WG2.AUX` (~1,2 Ko après le lecteur PT3,
~1,9 Ko après l'overlay).

## Disquette

`dist/WARGALAGAII.po`, volume `/WARGALAGAII` (11 caractères, nom ProDOS
valide). `WARGALAGA.SYSTEM` ferait 16 caractères, un de trop : l'amorce
s'appelle `WG2.SYSTEM`, le programme `WG2.SYS` (même schéma que
`CHROMA.SYSTEM` / `CHROMA.SYS`), plus `HIGHSCORES` (64 octets, format dans
`tools/records.py` : 8 records, la manette choisie ; recréé s'il manque, une
disquette protégée donne seulement un message) et les données aux
(`WG2.AUX` : paquets, PT3, overlay, tempête et démo).

Auteur : VERHILLE Arnaud. Licence : [GPL-3.0](../../LICENSE). Warblade est une
œuvre d'Edgar M. Vigdal (EMV Software) ; rien n'en est repris.
