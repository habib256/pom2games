# Wilderness

Réimplémentation de *Wilderness: A Survival Adventure* (Electric Transit,
1985) pour Apple II+ 48 Ko, sous DOS 3.3. Le joueur survit à un crash d'avion
et doit rejoindre le poste de rangers en gérant son équipement, ses réserves
et son état physique.

**Préversion locale pour Apple II+.** La carte générée de graine 1985 au
niveau 4 se joue du crash au poste des rangers. Le [guide de prise en
main](docs/LIREMOI.txt) accompagne les images DSK et WOZ. Pour garder une
partie, jouez sur une copie inscriptible hors de `build/` et tapez `SAVE`.
Après redémarrage, tapez `RESTORE` à la première invite.

L'original est l'œuvre de Wesley Huntress, Charles Kohlhase et Peter
Farson. Son moteur de rendu 3D a été développé par Wesley Huntress et
Charles Kohlhase, deux chercheurs du JPL (NASA) ayant travaillé sur les
trajectoires et l'imagerie des missions Mariner et Voyager ; l'algorithme
adapte les techniques de modélisation altimétrique spatiale aux contraintes
extrêmes du MOS 6502 (1,023 MHz, 64 Ko de RAM, aucun coprocesseur
mathématique).

Le jeu comprend la vue 3D, les cartes générées, la marche et la nage,
les objets et la charge, les écrans STATUS/INVENTORY, l'horloge, le cycle jour/nuit,
la température, l'énergie, les déficits de survie, la santé et la thermique
sèche ou immergée. Les dessins de l'épave, de la cabane, de l'ours,
du couguar et du crotale sont composés avec le terrain pendant le rendu de
chaque colonne, avec leurs couleurs et leur transparence. La vue TOPO permet
de repérer les sites ; la cabane accueille le joueur et le protège du froid.

Les rencontres utilisent les critères Sierra et leur probabilité selon la
durée, la difficulté et `NATURE`. Les réactions SCARE/IGNORE/ATTACK utilisent maintenant les seuils Sierra de
bruit, de blessures et de combat, vérifiés sur ROM. Le retrait des animaux,
la cadence des réactions et les protections restent des adaptations du port.
Les 15 conditions médicales ont leurs courbes d'incubation et de guérison,
avec les règles de prévention/traitement de l'original. La perte de sel,
le froid et l'exposition solaire peuvent les déclencher ; l'altitude et
l'oxygène agissent sur la santé. `STATUS`, puis `M`, affiche le détail médical.
Les attaques déclenchent coupures, fractures, choc ou morsure empoisonnée ; boire de l’eau
collectée peut déclencher la giardiase. Sur la seule carte locale de
comparaison, un repas périmé peut provoquer une intoxication. Les chutes
et d'autres contaminations restent à raccorder. Les consommables médicaux décomptent leurs utilisations positives,
affichées dans INVENTORY, avec le comportement natif des stocks épuisés.
Sur la carte générée, on peut traiter l'eau, monter la tente et poser une
attelle. Le feu libre, les abris fabriqués, des soins complémentaires et la
fabrication générale restent à développer. La pluie et la protection de l'imperméable
sont simulées. TOPO affiche une carte
graphique du relief ; MAP est la carte textuelle centrée sur le joueur. La suite est ordonnée dans le [TODO](TODO.md), avec
les déplacements et la cadence originale des réactions en prochaine priorité.

Les transitions texte/HGR préparent les menus derrière le paysage et
masquent les rendus complets jusqu’à leur achèvement. La pagination réécrit
uniquement les caractères modifiés, sans anciennes lignes résiduelles.
Le texte d’accueil reste visible pendant tout le chargement initial,
jusqu’à l’apparition du paysage terminé. Les rotations partielles gardent
leur défilement progressif. Le retour de
TOPO reste soumis aux lectures disque et au rendu du port 48 Ko.

En cas de défaite, le bilan détaille l'effet des réserves d'eau, de la
nourriture, du repos, de la température corporelle et de l'état médical
sur la santé. Une pénalité de 96 % pour le repos laisse 4 % de la santé
disponible avant application des autres facteurs. Ces effets se multiplient.

## Construire et lancer

Depuis `wilderness/`, avec les outils cc65 et les outils partagés de `dev/` :

```sh
make                 # construit build/WILDERNESS.dsk
make play            # lance une copie persistante dans POM2
make playdisk        # prépare cette copie pour un autre émulateur
make run             # lance l'image de travail dans POM2
make preview         # crée build/WILDERNESS-IIplus.zip
make preview-nodos   # crée build/WILDERNESS-IIplus-sans-DOS.zip
make check-preview   # vérifie les deux archives et joue sur DSK et WOZ
make test-pom2-cli   # facultatif, deux processus POM2 externes par format
make release-check   # enchaîne les contrôles hors ligne de la préversion
make test            # tests rapides dans l'émulateur a2shot
make test-long       # scénarios longs dont l'arrivée et les sauvegardes
make test-maps       # sauvegardes et changements de carte aux dix niveaux
make test-routes     # dix arrivées et une défaite tardive au clavier
make test-endurance  # deux voyages avec redémarrage après chaque action
make profile-journey # parcours au clavier avec les deux saisies du cap
make fuzz            # comparaisons de rendu plus longues
make SEED=7 LEVEL=8   # autre carte, difficulté 1 à 10
```

La construction par défaut fonctionne hors ligne avec les cinq dessins de
[`tools/scenery.py`](tools/scenery.py). Le mode d'étude `ART=journey`
utilise les extractions de référence. `make prepare-original` et
`make test-original` utilisent seulement les supports locaux. Les anciennes
cibles `originals` et `extract` peuvent télécharger des fichiers.
Les images de référence et les extractions restent hors Git.

`make play` crée `parties/WILDERNESS-1985-4.dsk` au premier lancement
pour la graine et le niveau par défaut. Les lancements suivants réutilisent
la même image, y compris sa version du moteur. `make clean` laisse les
parties intactes. Pour créer et lancer une WOZ, utilisez par exemple
`make play PLAYDISK=parties/voyage.woz`. Pour reprendre une partie
sur le nouveau moteur, fermez
l'émulateur et lancez `make transfer`. La copie créée dans
`parties/WILDERNESS-1985-4-updated.dsk` se joue avec
`make play PLAYDISK=parties/WILDERNESS-1985-4-updated.dsk`, puis
`RESTORE`. Le transfert accepte les DSK et les WOZ2 de cette préversion
et refuse d'écraser un fichier existant. Voir
[les options pour une autre carte ou un autre fichier](docs/SAVE.md).

`make preview` exige les réglages par défaut et deux sauvegardes vierges.
L'archive contient la même partie en deux formats, le guide, la licence du
code et les empreintes des fichiers. Les disquettes extraites sont
indépendantes. Évitez de jouer sur l'image de compilation pour une partie
longue, car une reconstruction ou un nettoyage peut la remplacer.
Voir [Sauvegardes et récupération](docs/SAVE.md) et le
[protocole d'essai](docs/RECETTE.md). L'archive reste destinée
aux essais locaux en attendant la vérification des droits de diffusion.

`make preview-nodos` applique les mêmes contrôles et omet les trois pistes
système du ZIP. Il faut Python 3 et une copie locale de DOS 3.3 dont les
pistes correspondent à l'empreinte attendue. Depuis le dossier extrait,
`python3 -I install_preview.py DOS33.dsk partie.woz` crée une nouvelle WOZ.
Utiliser `partie.dsk` pour une DSK. L'outil vérifie l'image entière avant
l'écriture et refuse de remplacer un fichier. Voir
[l'installation hors ligne](docs/INSTALLER.txt). L'archive ne contient
aucune disquette amorçable et ne règle pas à elle seule les questions de
diffusion du jeu.

Le démarrage utilise un chargeur temporaire à `$5800`, qui installe les
routines de forêt et décompresse les autres fichiers résidents depuis le
tampon de la future page HGR à `$2000`. La
disquette place les listes de secteurs avant les données et utilise un ordre
de secteurs adapté aux lectures DOS. Sur la carte par défaut, les blocs résidents
et leur remplissage occupent 24 812 octets et deviennent 15 493 octets
répartis dans deux fichiers. L'entrelacement
de neuf secteurs reçoit un décalage d'un secteur physique entre pistes.
La première invite arrive en 44,39 s en DSK et 43,81 s en WOZ dans le
cœur POM2 à la vitesse Apple II, premier rendu compris. Le moteur démarre
respectivement à 19,27 s et 19,15 s. Pour refaire ces mesures, lancer
`python3 tools/profile_loading.py build/WILDERNESS.dsk build/WILDERNESS.woz`.
`python3 tests/test_boot.py` vérifie chaque octet après décompression et
couvre aussi une carte qui exige un fichier de plus.

### Durée des actions

Ces mesures en secondes Apple II partent du crash sur la DSK par défaut,
avec les rencontres désactivées. Chaque ligne part d'une nouvelle partie.
Le temps de saisie est exclu. La dernière colonne compte les chargements
de modules, indépendamment du nombre de secteurs lus ou écrits.

| Commande | Secondes | Chargements |
|---|---:|---:|
| VIEW | 5,72 | 0 |
| LOOK R | 7,96 | 2 |
| STATUS | 6,65 | 2 |
| REST 1 H | 25,59 | 5 |
| SLEEP 8 H | 32,47 | 7 |
| WALK 1 H | 38,93 | 9 |
| RUN 1 H | 41,45 | 9 |
| SAVE sur disquette vierge | 23,50 | 3 |
| RESTORE sans sauvegarde | 18,12 | 3 |
| MAP | 4,10 | 1 |
| TOPO | 10,72 | 1 |

`python3 tools/profile_actions.py` relève les cycles, les chargements,
l'état et l'empreinte de l'image pour les six premières lignes.
Pour les cinq dernières, lancer
`python3 tools/profile_actions.py "RUN 1 H" SAVE RESTORE MAP TOPO`.
Pour les écrans, la mesure s'arrête à la première attente du clavier.
TOPO charge aussi une image de 8 Ko. Sa lecture est comprise dans le
temps et le compteur de modules ne compte que le code.

`make profile-journey` chronomètre le trajet du crash aux rangers, avec
un arrêt à la cabane, une sauvegarde et un second démarrage à froid.
Le test compare le paysage, le texte et la sauvegarde entre les deux
façons de saisir les caps. Le détail par commande est conservé dans
`build/journey-profile.json`. Pour comparer une version antérieure,
utiliser `python3 tests/profile_journey.py --baseline CHEMIN`, où
`CHEMIN` contient son ZIP et son propre fichier `wild.lbl`.
La météo, les rencontres et le nombre de pas modifient la durée.
`PREPARING` signale la préparation du trajet et permet d'annuler le
départ avec Échap. Une fois en route, `TRAVELLING` affiche le temps
écoulé. Échap s'applique à la fin du pas en cours.
Pour les mesures des anciennes étapes, voir
[les détails techniques](docs/IMPLEMENTATION.md#mémoire-et-modules-disque).

## Commandes

Les commandes suivent la forme verbe + nom. Les durées et les quantités peuvent
être demandées ensuite ou saisies directement : `WALK 10 MIN`, `REST 1 H`,
`DRINK WATER 4 OZ`, `EAT CHEESE 8 OZ`. Sans unité, les durées restent en heures
et les quantités en onces. Les autres mots reconnus du vocabulaire original répondent
« NOT IN THIS VERSION YET » lorsqu'aucune action n'est implémentée.

| Commande | Effet |
|---|---|
| WALK, GO, MOVE, CRAWL | Avancer droit devant. Arrêt à deux cases du bord, à l'eau ou à la nuit |
| RUN | Courir plus vite au prix d'une dépense accrue sur les cartes générées |
| SWIM | Entrer dans l'eau depuis la berge, nager pendant *n* heures, sortir sur la rive opposée ; arrêt à deux cases du bord ou à la nuit ; WALK pour continuer sur terre |
| REST, SLEEP, CAMP, EXERCISE / WAIT, PAUSE | Se reposer / attendre *n* heures |
| EAT *aliment*, DRINK WATER | Consommer *n* onces accessibles, d'abord dans le sac/la gourde, puis au sol |
| FILL CANTEEN / REFILL CANTEEN | Remplir à 64 OZ depuis une case d’eau ou une berge voisine, en 10 minutes ; gourde transportée et charge disponible requises ; eau non traitée |
| BOIL WATER | Traiter le contenu de la gourde sur la terre ferme en 10 minutes. Requiert les ustensiles et consomme une allumette et une once de combustible |
| USE TENT / ENTER TENT | Monter la tente en 10 minutes à l'extérieur, au sec, après avoir réglé la rencontre éventuelle |
| EXIT TENT / EXIT SHELTER | Replier la tente. Les déplacements et le dépôt de la tente sont bloqués tant qu'elle est montée |
| TREAT ARM / TREAT LEG | Poser une attelle sur le membre fracturé en 30 minutes avec de la corde et un couteau ou une hache |
| MAKE SPLINT / USE SPLINT | Traiter une fracture avec le même équipement. La jambe a priorité sur le bras |
| SCARE / IGNORE / ATTACK *animal* | Réagir à l’animal présent : bruit, attente ou combat ; effets incertains selon l’espèce, hache/couteau requis pour ATTACK |
| GET, PACK *objet* | Ranger un objet accessible dans le sac |
| TAKE, CARRY *objet* | Prendre un équipement en main ; aliments/eau dans le sac/la gourde |
| WEAR *vêtement* | Porter un vêtement accessible, une montre ou des lunettes |
| USE *produit médical* | Appliquer les prérequis de prévention/soin et consommer une utilisation positive ; temps propre au produit, objet accessible requis |
| EAT / DRINK FLAGYL, SALT TABLETS, QUININE | Prendre une dose ; les trousses, crèmes, lunettes, l'oxygène et le savon doivent être utilisés avec USE |
| STOP BLEEDING | Compression, 30 minutes ; contribue au traitement des coupures |
| SHIELD EYES / LOWER HEAD | Protéger les yeux / baisser la tête ; prérequis de soin, sans dépense de temps |
| SUCK VENOM | Extraire le venin d'une morsure active, en 15 minutes ; contribue au traitement |
| USE COMPASS | Vérifier la disponibilité de la boussole, sans consommer de temps |
| DROP, REMOVE *objet* | Déposer l'objet à la case courante ; tout le stock pour les aliments/eau |
| CLIMB TREE / CLIMB DOWN | Grimper dans un arbre proche / redescendre ; santé supérieure à 2,5 requise pour monter, déplacements bloqués dans l’arbre |
| HANG FOOD | Suspendre le sac et son contenu à la case courante, en 30 minutes ; nécessite un arbre et un sac accessible |
| GET BACKPACK / LOWER FOOD, LOWER BACKPACK | Récupérer le sac suspendu à sa case ; refus si la charge dépasserait les capacités |
| LOOK L, R, B, F / N, E, S, W | Tourner de 45°, se retourner, regarder devant ou vers un point cardinal |
| ← → sur une ligne vide | Tourner de 22,5° |
| ENTER SHELTER / EXIT SHELTER, LEAVE SHELTER | Entrer dans la cabane à sa case / ressortir ; aucun temps consommé |
| NATURE / NATURE 0 | Fréquence des rencontres : entier de 0 à 100, valeur initiale 1 ; 0 empêche les nouvelles rencontres ; valeur directe ou demandée à l'invite |
| TOPO, T | Carte graphique complète : courbes de niveau tous les 400 pieds, eau, bois, épave, cabane et rangers ; nord en haut ; Entrée/Espace/ESC pour revenir |
| MAP | Carte textuelle centrée sur le joueur : relief, eau, joueur, épave, cabane et rangers ; flèches ou WASD pour défiler, C pour recentrer, cap cardinal magnétique, Entrée/Espace/ESC pour revenir |
| STATUS, INVENTORY, VIEW, HELP | Afficher les écrans ou la vue ; HELP propose trois pages (déplacement, équipement, survie) avec exemples, touches 1/2/3, N/Espace ou B, Échap/Entrée pour revenir |
| M dans STATUS / B dans l'état médical | Consulter les conditions médicales / revenir à STATUS |
| I/S/T/H dans les écrans | Aller directement à INVENTORY, STATUS, TOPO ou HELP, selon les raccourcis affichés en bas de l'écran |
| ESC pendant une saisie | Effacer la commande ou annuler la quantité/durée, sans avancer le temps |
| ESC pendant WALK / SWIM | Arrêter après le pas en cours ; conserver la position atteinte et afficher le temps réellement parcouru |
| ESC pendant REST, SLEEP ou WAIT | Arrêter après l'intervalle de simulation en cours. Les minutes déjà passées restent acquises |
| SAVE / RESTORE | Sauvegarder et vérifier l'écriture / reprendre la dernière partie valide sur cette carte générée |
| QUIT | Demander confirmation avant retour à DOS sans sauvegarde automatique. Seul Y confirme |

La flèche gauche efface le dernier caractère, également pendant la saisie
d'une quantité. Une réponse vide annule l'action. Zéro annule une durée
ou une quantité, mais reste valide pour `NATURE` et `LOOK AZ`.
Les valeurs négatives, décimales,
les unités inconnues et les dépassements sont refusés avant toute action.
Les limites sont 255 heures, 15 300 minutes ou 255 onces. Échap revient à la
vue depuis STATUS, TOPO ou n'importe quelle page d'INVENTORY.

Pour régler un cap chiffré, taper `USE COMPASS`, puis par exemple
`LOOK AZ 90` pour l'est magnétique. L'angle va de 0 à 359 degrés depuis le
nord magnétique et se saisit sans unité. `LOOK AZ` seul demande l'angle
sur la ligne suivante. `AIMING FOR` confirme la consigne. Consultez
`HEAD` dans `MAP` pour lire le cap obtenu. Sur les cartes
générées, la vitesse nominale de course est le triple de celle de la
marche. Le débit énergétique de base est multiplié par quatre en courant.
Le coût de la montée et celui des frissons s'ajoutent séparément. Ce
réglage d'équilibrage est propre au port.

La date civile de STATUS part du 6 mai à 7 h et change à minuit. Elle
suit les minutes écoulées sur une année de 365 jours. La météo conserve
sa phase saisonnière indépendante.

Les médicaments s'utilisent une dose à la fois, sans nombre ni unité :
`EAT FLAGYL` est valide, tandis que `EAT FLAGYL 0 OZ` est refusé sans
consommer de dose ni appliquer de soin.

Les résultats restent visibles jusqu'à l'action suivante, sans touche de
confirmation entre deux messages. Un déplacement affiche ensemble son temps
effectif et sa cause d'arrêt. Les dangers remplacent les réussites génériques.
Avant une consommation, l'invite indique les onces accessibles ; le résultat
annonce les onces réellement consommées et le stock accessible avant l'action,
même lorsque la demande dépassait ce stock.

Un transfert refusé distingue poids et volume, avec l'excédent et la capacité
disponible. Les volumes précisent WEAR, PACK ou HAND. Par exemple, le ramassage
initial des pommes dépasse le poids de 5 OZ, pour 43 OZ disponibles. Les
messages distinguent aussi le conteneur à récupérer du conteneur à vider et
proposent des commandes disponibles pour corriger une saisie incomplète.

Quand WALK indique l'eau, conserver le cap et lancer SWIM. Si la durée
demandée s'épuise dans l'eau, un nouveau SWIM poursuit depuis la position
atteinte. La vitesse dépend de la santé et du poids transporté : deux commandes
d'une heure ne garantissent pas une traversée complète. À l'arrivée sur terre,
SWIM s'arrête et indique de continuer avec WALK.

WALK et SWIM avancent par demi-cases, avec une durée calculée selon la
charge, la santé, la météo et le terrain. Un pas est admis s’il reste au
moins la moitié entière de son coût ; il consomme ensuite sa durée complète
et peut dépasser la durée demandée. Par exemple, pour un pas de 9 minutes,
3 minutes sont refusées sans avancer le temps, tandis que 4 minutes
permettent de parcourir une demi-case en 9 minutes. Le compte rendu affiche
la durée effective.
Le repos accepte les minutes, mais son interruption pendant l'activité reste
à développer.

## Jouer avec l'état actuel

La boussole est disponible dès le départ : aucune commande d'activation.
Un ruban encadré, centré en haut de la vue sur environ un tiers de sa largeur,
affiche N, NE, E, SE, S, SW, W et NW. Les repères défilent sous un curseur
fixe qui indique la direction regardée ; les graduations intermédiaires
correspondent à 22,5°. `LOOK N`, `LOOK E`, `LOOK S` et `LOOK W` orientent
vers les points cardinaux magnétiques. Le ruban reste visible la nuit
et dans la cabane. Les côtés du bandeau affichent l'heure (ou la période sans
montre), la santé, la faim, la soif et une alerte ou indication thermique. `WALK` avance dans la direction du curseur, sans guidage automatique
vers les rangers.

Le soleil se place selon la latitude, la saison et l'heure solaire du jeu
(midi à 12 h), par rapport au nord géographique. La lune nocturne utilise
une éphéméride de référence de 1985 et une phase stylisée ; elle ne se trouve
pas systématiquement à l'opposé du soleil. Les nuages et le relief masquent
les astres. Regarder horizontalement peut laisser un astre haut hors de la vue.
Le calendrier lunaire répète l'année 1985, l'original ne donnant pas d'année.
Les nuits de pleine lune (disque lunaire entièrement éclairé), le ciel reste
noir mais le relief, les arbres, les sites et les animaux sont visibles.
Les autres nuits conservent un paysage noir. La lune est une extension du port, tandis que
l'original dessine le soleil et propose `LOOK STARS`.

Les objets déposés restent à leur case et sont récupérables au retour.
STATUS distingue les réserves CARRIED de celles HERE, disponibles au sol
sur la case courante ; FOOD/WATER restent les totaux accessibles. INVENTORY
regroupe WORN, IN HAND, IN PACK et GROUND HERE : touches 1 à 4, 12 objets
par page, N/Espace/Entrée pour avancer, B pour revenir, Échap pour la vue.
Le groupe consulté apparaît en vidéo inverse avec son nombre d'objets ;
les capacités libres sont explicitement marquées FREE. La touche 5 affiche
le contenu suspendu à proximité lorsqu'un sac a été accroché à un arbre.
Un aliment réparti entre sac et sol apparaît dans les deux groupes avec
la quantité propre à chaque emplacement. Les capacités restent visibles.
Les qualificatifs distinguent notamment COTTON SOCKS, FIRSTAID KIT,
SNAKEBITE KIT, SEWING KIT et SALT TABLETS. Les transferts ne coûtent pas
encore de temps.

Une surcharge refuse le transfert entier. INVENTORY affiche les capacités
restantes en OZ et IN3. Le sac et la gourde doivent être vidés avant dépôt,
puis repris avant de pouvoir les remplir. Exemple au départ : `GET APPLES`
dépasse la charge ; `DROP AXE` libère assez de place pour les prendre.

Le résumé signale une transition de faim, soif, santé, état thermique,
immersion ou condition médicale, sans répéter une classe inchangée. Une
alerte de danger apparaît en vidéo inverse, tandis qu'une amélioration reste
en texte normal. Les niveaux VERY de faim et de soif et une santé sous 40 %
restent mis en évidence tant que leur valeur est critique.
Sans indication prioritaire, le bandeau propose TOPO/HELP de jour,
REST/HELP la nuit ou LOWER FOOD à la case du sac suspendu.
Une activité longue conserve l'alerte prioritaire jusqu'au résultat ; STATUS
permet de voir toutes les conditions. Sans danger actif, le bandeau rappelle
ENTER/EXIT SHELTER ou ITEMS: INV si des objets sont récupérables ici. Les
rotations conservent ces indications sans lecture disque supplémentaire.

Les vêtements portés modifient le bilan thermique. STATUS affiche la
température corporelle, FEEL (température ressentie), SHIVERING/SWEATING,
les conditions HYPOTHERMIA/HYPERTHERMIA et IMMERSED lorsque le joueur est
dans l'eau. Les frissons augmentent la dépense énergétique ; froid et chaleur
peuvent réduire la santé et interrompre une activité devenue fatale.
REST dans l'eau conserve l'immersion. Un pas sur terre rétablit le sélecteur sec.

L'épave reste au lieu du crash. Une cabane est placée sur terre au tiers du
trajet vers les rangers. L'épave et la cabane sont visibles à moins de huit
cases, avec une taille réduite selon la distance et un masquage par le relief
situé devant elles. Un seul site est affiché par vue : le plus proche dans
le champ, avec priorité au site ou à l'animal de la case courante.
Les animaux restent affichés à leur case. Tourner ou se déplacer efface
l'ancienne image et recalcule la position des sites.
Les rotations de 22,5° et 45° réutilisent le terrain, les sprites locaux et
la géométrie d'un site distant unique, même lorsqu'il est hors champ :
seules les colonnes nouvellement visibles sont calculées, en partant du bord
de la vue conservée. Les rotations par flèches ne relisent alors aucun module
disque. Si plusieurs sites peuvent être proches, la vue est reprojetée pour
respecter la sélection du plus proche dans le champ. Le masquage par le relief
est conservé dans les deux cas. Les sites sont masqués les nuits sans pleine lune. Sur MAP, `H` repère la cabane, `C` l'épave, `R` les
rangers et `P` le joueur. L'eau est marquée `=` ; le nord est en haut.
À chaque ouverture, MAP se recentre sur la position actuelle et reconstruit
le relief et les repères avant d'afficher la carte. C recentre aussi après
défilement. HEAD donne le cap magnétique en degrés de 0 à 359 et le
point cardinal. C'est la même unité que pour `LOOK AZ`. Sur la carte
générée, le nord géographique correspond à 343° magnétiques. La boussole
peut présenter une petite erreur. La cabane et l’épave dans la vue 3D suivent
les mêmes directions nord/sud/est/ouest que leurs repères sur MAP. Une ligne indique le site sous P : épave, cabane
avec ENTER/EXIT SHELTER, ou rangers.
TOPO affiche une feuille graphique couvrant tout le terrain, calculée lors de
la construction du disque à partir de sa carte. Les courbes vertes sont
interpolées tous les 400 pieds. L’eau est magenta. Les points blancs à côté
des lettres C/H/R indiquent l'emplacement des sites.
Cette feuille reste fixe, comme une carte papier. MAP affiche la
position actuelle du joueur et permet de défiler et de se recentrer.
Sur une carte générée, la cabane reste à son emplacement initial. Les
tirages de ressources sans action de collecte ne suspendent plus le trajet.
Sur la carte de comparaison Sierra, les découvertes interrompent toujours
le déplacement et peuvent révéler un abri sur la case atteinte.
Le tracé TOPO reprend la présentation de l’original à partir de la grille
du port ; il ne réutilise pas ses images ni son format de courbes natif.

Pendant la marche, MAP se met à jour après chaque pas. Chaque
caractère est comparé à celui déjà affiché : seules les différences sont
écrites, sans effacement préalable, également pendant le défilement manuel.
Les mises à jour de marche restent dans les vingt rangs supérieurs ; les
messages de progression restent en bas. La vue 3D revient à la fin du trajet.

À la cabane, `ENTER SHELTER` met à l'abri : la thermique utilise la température
ambiante +15 °F au lieu du ressenti du vent. REST reste à l'intérieur et
STATUS indique INSIDE SHELTER. `EXIT SHELTER` permet de repartir. La vue
intérieure affiche une description sur fond noir ; `HUT` reste réservé aux
abris fabriqués, encore à porter.

La marche et la nage s'arrêtent avant d'entrer dans une bande de deux cases
autour de la carte. Le pas refusé ne consomme pas de temps.

Les filtres Sierra prennent en compte la saison, l'heure, le terrain,
l'altitude, la pente et l'indice régional. L'ours et le couguar peuvent
apparaître la nuit ; leurs sprites sont visibles à la pleine lune.
La probabilité utilise la durée écoulée, la racine de la difficulté et le
réglage `NATURE`. La carte native utilise le hasard partagé avec la météo et la boussole.
La durée de présence et les réactions automatiques restent à comparer ;
la règle provisoire réévalue les rencontres après 60 minutes sans décision
et les efface au départ de la case. Les zones
boisées participent aux filtres de terrain. Les tirages ont lieu à chaque pas de marche
ou de nage. Les ressources et rencontres des repas et attentes suivent les filtres natifs.
Une rencontre acceptée interrompt le déplacement après
ce pas. Toutes les espèces
sont testées dans l'ordre Sierra ; un animal présent peut être remplacé avec
une chance sur deux. Le repos à la cabane ne tire aucune rencontre extérieure.
Le réglage `NATURE 0` empêche également les nouvelles rencontres pendant
une attente ou un repas loin de l'épave. Un animal déjà présent peut
toujours réagir. Sur une carte générée, si un animal interrompt le repos,
seul le temps écoulé donne droit à la récupération.

Les règles encore reconstruites — déplacements, charge, rencontres et
certaines conditions physiologiques — sont détaillées dans
[IMPLEMENTATION.md](docs/IMPLEMENTATION.md#règles-provisoires-et-écarts).
La nage normale utilise maintenant des demi-cases et une durée calculée
selon santé/charge, vérifiée sur 143 cas contre les routines originales.
Les caps obliques sont vérifiés sur 2 880 positions contre l'original ;
blessures et changements d'équipement demandent encore une comparaison
en aventure complète.

## Progression, ravitaillement et arrivée

STATUS affiche `DONE` : 0 % au crash, progression selon la distance directe
restante, 100 % après une arrivée effective. `TO … CELLS` indique cette
distance arrondie au-dessus, fractions de case comprises. Un détour peut
faire redescendre la progression. Sur les cartes générées, le bilan reprend
cette mesure sous `ROUTE DONE`, suivie du nombre de cases restantes sous
`LEFT`. Tant que les rangers ne vous ont pas accueilli, le jeu limite la
progression à 99 %. Seule la disquette de comparaison Sierra affiche encore
le score d’efficacité de l’original sous `NATIVE JOURNEY SCORE`.

`FILL CANTEEN` et `REFILL CANTEEN` remplissent la gourde transportée à 64 OZ
(2 quarts), sans quantité. L’eau doit être sur la case ou dans l’une des huit
cases voisines. L’opération dure 10 minutes et est entièrement refusée si
le poids ou un volume dépasse la capacité. Les piles d’eau laissées ailleurs
restent à leur position. `GET WATER` récupère d’abord une réserve au sol
accessible ; en son absence, il permet aussi de collecter à la berge.
Remplir ne désaltère pas : il faut ensuite `DRINK WATER`.

Après remplissage, `BOIL WATER` agit uniquement sur la gourde transportée.
La réserve au sol conserve son état. Tant que l'eau reste non traitée,
chaque consommation de cette réserve a une
chance sur huit de déclencher la giardiase, avec un hasard indépendant des
rencontres ; ses courbes et soins existants prennent ensuite le relais.
Le statut suit l’eau déposée ou récupérée et disparaît lorsque la réserve
correspondante est vide. Cette contamination
est une règle du port, pas encore comparée à l’original. Les seuils natifs
de déshydratation, faim et fatigue sont conservés ; le bandeau signale une
réserve transportée de 16 OZ ou moins avec `WATER LOW:INV`.

Une rencontre propose `SCARE/IGNORE` pour ours/couguar, `IGNORE/MOVE` pour
le crotale. Une réponse ratée laisse l’animal présent ; il est aussi possible
de quitter sa case pour s’éloigner.

- `SCARE` fait du bruit en 5 minutes, sans exiger d’outil : environ une chance
  sur deux de chasser ours/couguar. Le bruit ne chasse pas le crotale. Un échec
  peut provoquer coupures, fractures, choc ou morsure ; insister contre le crotale est risqué.
- `ATTACK` demande une hache ou un couteau accessible et prend 10 minutes.
  Hache et couteau partagent les mêmes chances, qui dépendent de l’espèce.
  Blessure et réussite sont
  deux tirages distincts : repousser l’animal n’évite pas nécessairement une blessure.
- `IGNORE` prend 5 minutes : l’animal peut partir, rester, blesser le joueur,
  ou, pour l’ours/couguar, voler la nourriture accessible avant de partir.
  Le couguar reste plus souvent que l’ours ; le crotale ne vole pas de nourriture.
- `HANG FOOD` protège les stocks suspendus. Le vol ne touche ni l’eau,
  ni l’équipement, ni les réserves au sol sur une autre case. Les animaux peuvent
  encore blesser le joueur dans un arbre ; la nourriture non suspendue reste
  exposée. La cabane protège le joueur et ses provisions. SCARE/ATTACK exigent
  de redescendre ou de sortir de la cabane.

Attente/repos/repas au sol utilisent un risque de blessure de 2 % pour
l’ours/couguar et 4 % pour le crotale ; IGNORE et la posture dans l’arbre
utilisent 4 % et 6 %. Ces seuils sont vérifiés dans l’original.

Sans décision, une réaction est évaluée après 60 minutes et interrompt l’action
avec un message. Les blessures utilisent les conditions et soins existants :
`STATUS M`, `STOP BLEEDING`, trousses de premiers secours ou de morsure.
La gravité ours/couguar suit la distribution originale ; les deux issues les
plus graves sont regroupées en choc. Sur la carte générée, une attelle traite
une fracture active. Les outils sont réutilisables et la guérison suit la
courbe de la blessure. Les seuils de bruit/blessure/combat et le risque de vol extérieur viennent
du moteur original, vérifiés par `tools/re_animal_reactions_probe.py`.
Le hasard discret, le départ après IGNORE (ours 50 %, couguar 25 %, crotale
75 %, après les risques), la cadence de 60 minutes, les protections et la
réussite ATTACK interprétée comme défense restent des adaptations du port.
La chasse et la récupération d’une carcasse ne sont pas implémentées.
Les filtres, taux, réglage NATURE et remplacements Sierra sont conservés.

À l’arrivée, les rangers vous accueillent. Le bilan rappelle la durée du
voyage, les pas effectués, la distance cumulée, les rencontres, la santé
et les provisions finales. Chaque pas de marche ou de nage compte pour
une demi-case. En cas de décès, le bilan détaille aussi les pertes de santé.
Appuyez sur `R` pour repartir du crash ou sur Entrée pour revenir au DOS.
Le redémarrage conserve la sauvegarde. Tapez `RESTORE` pour la reprendre.

Le ciel violet, la terre verte, l’eau violette et la neige blanche sont les
couleurs explicitement définies dans `src/wild.s`.
L'Apple II HGR utilise des paires de pixels pour le terrain et les dessins.

## Documentation de développement

`tests/test_trip.py` vérifie la victoire au clavier sur la carte générée
par défaut avec deux traversées à la nage et une rencontre avec un ours.
La comparaison avec Sierra nécessite des images locales distinctes.
`make prepare-original` accepte aussi les deux captures A2R2 locales et
prépare les données de travail. Ensuite
`make test-original` exécute les mêmes commandes dans le jeu original et
le port, sur des copies privées des disques locaux. Les cinq scénarios courts,
la marche jusqu’à x70/y86 et les rencontres jusqu’à x109/y102 couvrent
272 contrôles, y compris le vent, le ressenti, la charge et le hasard partagé.
`make test-sierra-route` rejoint les rangers en 279 commandes sur la
référence seule. La comparaison d'une aventure complète crash → rangers
reste à faire. Les scénarios,
preuves et limites sont décrits dans [ADVENTURE_TESTS.md](docs/ADVENTURE_TESTS.md).

| Document | Usage |
|---|---|
| [CHANGELOG.md](CHANGELOG.md) | Historique des étapes présentes, sans version publiée |
| [TODO.md](TODO.md) | Ordre des prochains lots et critères de validation |
| [IMPLEMENTATION.md](docs/IMPLEMENTATION.md) | État du portage, règles provisoires, mémoire, carte, tests et outils |
| [ANALYSE.md](docs/ANALYSE.md) | Disques originaux, SMALLDOS, carte TOPO, rendu et format des sprites |
| [ENGINE.md](docs/logic/ENGINE.md) | Organisation du moteur original et accès aux analyses par sous-système |

La vue de terrain est comparée au bit près à une référence Python. Les
formules de survie établies sont calculées avec les flottants Applesoft de
la ROM ; les notes d'analyse précisent les preuves et les points incertains.

Les forêts reprennent les contours irréguliers de TMAKE et les deux profils
d’arbres Sierra de SURV3D. Leurs silhouettes suivent le terrain pendant les
rotations ; l’eau et les altitudes à partir de 11 000 pieds ne portent pas
d’arbres. MAP indique `T` pour les bois et `t` pour le maquis d’altitude ;
STATUS indique `WOODS` ou `SCRUB`. La couverture occupe 294 octets résidents,
sans lecture disque lors des rotations. Les anciennes cartes restent lisibles.
`CLIMB TREE` et `HANG FOOD` sont disponibles. INVENTORY propose une cinquième
catégorie `HUNG HERE` pour le sac suspendu et son contenu ; STATUS signale
la présence dans un arbre et le sac suspendu. Le contenu suspendu reste à sa
case, devient inaccessible et ne compte plus dans la charge portée. La gourde
reste disponible si elle est portée à la main. Les vols de nourriture par les
animaux sont décrits dans [Progression, ravitaillement et
arrivée](#progression-ravitaillement-et-arrivée). Les preuves et les adaptations sont décrites dans
[trees.md](docs/logic/trees.md).
