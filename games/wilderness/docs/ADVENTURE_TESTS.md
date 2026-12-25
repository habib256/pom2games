# Comparaison des aventures avec l'original

La parité d'une aventure complète n'est **pas validée**. La suite compare les mêmes
commandes dans les deux jeux Apple II. Elle couvre cinq scénarios courts,
une marche jusqu’à x70/y86 et un voyage jusqu’à la forêt en x109/y102.
Un second test va jusqu'aux rangers sur la référence seule.

## Exécution

Depuis `games/wilderness/`, la série ordinaire utilise la carte générée.
Pour la comparaison, deux faces locales sont nécessaires.

| Face | Fichiers acceptés par ordre de préférence |
|---|---|
| Programme | `build/SIERRA.woz`, `original/WILDERNESS.woz`, `original/extras/Wilderness - Sierra Nevadas.a2r` |
| Données | `build/JOURNEY.dsk`, `original/extras/Wilderness - Journey.a2r` |

```sh
make test
make prepare-original
make test-original
python3 tests/test_adventure.py --scenario overnight
make test-sierra-route
```

[`tools/reference.py`](../tools/reference.py) vérifie les prérequis sans
accès au réseau. L'option `--prepare` de `make prepare-original` sert à
générer les données manquantes à partir des deux images locales, dont
`build/files/TOPO.B`, les fenêtres de modules, la mémoire initiale et
`build/re_geography/heights.bin` et `types.bin`. Les extractions restent
hors Git. Conserver un répertoire de travail par jeu de sources, car la
préparation réutilise les fichiers présents.

En l'absence de WOZ, [reference_flux.py](../tools/reference_flux.py)
utilise les captures A2R2 locales de la face programme. Il repère le
chevauchement de deux tours dans le flux décodé et conserve un tour
complet de chaque piste avec ses intervalles entre secteurs. La sélection
exige 16 secteurs lisibles pour chacune des 35 pistes. La relecture de la
WOZ en lecture seule doit restituer les mêmes suites de bits. Cette
méthode a permis de démarrer le programme dans POM2 et de relever les
37 632 points de géographie. Aucun de ces fichiers de travail n'entre
dans la préversion. Pour contrôler le lecteur sans support d'origine,
lancer `python3 tests/test_reference_flux.py`. Le test utilise des pistes
synthétiques et vérifie aussi le refus d'une piste incomplète.

Un prérequis absent, une question inattendue, un délai dépassé ou une différence fait échouer
la commande. Aucun scénario en erreur n'est présenté comme réussi.

## Méthode et preuves

L'original démarre depuis Sierra, puis utilise Journey sur une copie privée.
Le port démarre avec une carte convertie depuis le même TOPO. Une commande
est envoyée à chacun, puis le pilote attend l'invite ou une question,
inspecte l'écran et fournit sa réponse. Les questions de conteneur de
l'original sont des touches seules ; les quantités et durées se terminent
par RETURN. Le port sélectionne actuellement certains conteneurs implicitement :
cette différence d'interface est consignée dans les événements du rapport.
Le pilote ne force ni position, ni santé, ni équipement dans la RAM du jeu.

Chaque étape conserve mémoire, capture d'écran et état normalisé. On compare
heure, date, temps écoulé, santé, température corporelle, frissons/sueur,
compteurs de boisson/repas/repos, déficits, énergie, position, direction,
objets et stocks accessibles, charge, hasard partagé, cadence de santé,
air, vent, ressenti, état du ciel, visibilité, calendrier des fronts,
immersion, crédit d'eau par once, tolérance et intérieur/extérieur. Les flottants
ont une tolérance de 0,000002 ; la direction admet une demi-unité du port
(560 azimuts contre 360 degrés). Les autres différences sont rapportées.

L'original réutilise `$4000-$4FFF` comme seconde page HGR après avoir
sauvegardé l'état sur Journey T04. Le pilote observe `$103E` avant cette
pagination et restaure ce bloc **dans l'observation Python**, jamais dans
le jeu. La provenance de chaque état et les dumps bruts paginés sont conservés.
Voir [ENGINE.md](logic/ENGINE.md).

`build/adventure/` contient `index.json`, puis par scénario `report.json`,
`labels.json`, `manifest.json`, journaux et fichiers `original-*.bin/.png`
et `port-*.bin/.png`. Les symboles et empreintes SHA-256 permettent de relire
les observations après une recompilation. La suite utilise un seul disque
du port figé pour ses scénarios. Ne pas recompiler pendant les tests.

## Scénarios et résultat actuel

Le départ commun utilise la boussole, porte la parka, boit 10 oz à la gourde,
mange 8 oz de fromage depuis le sac puis se repose une heure.

| Scénario | Points observés | Résultat |
|---|---:|---|
| `opening` | 6 | 0 différence |
| `camp` | 17 | 0 différence, y compris au changement de jour |
| `overnight` | 10 | 0 différence |
| `travel` | 10 | 0 différence |
| `discovery` | 10 | 0 différence |
| `march` | 61 | 0 différence jusqu’à x70/y86 |
| `encounter` | 158 | Jusqu’à x109/y102, sortie de l'eau, fatigue, forêt, intoxication, repos et couguar |

Les sept scénarios totalisent 265 commandes et sept contrôles de départ.
Ils utilisent la géographie Sierra native, sans cabane ajoutée
ni déplacement imposé dans la mémoire du jeu. L’exécution avec
`--scenario all` écrit un `report.json` par scénario dans
`build/adventure/`. L’option `--out` permet de choisir un autre dossier.

Le vent et le ressenti concordent désormais sur ces aventures, avec les
mêmes tirages aléatoires et la même cadence de santé. WALK utilise la charge,
la santé, la météo et la pente originales, avec des pas d’une unité native
(une demi-case du port). Un dernier pas admis peut dépasser la durée demandée.
Les actions sans déplacement conservent leurs propres tirages de ressources.

Dans `encounter`, le premier orage interrompt le repos. Le trajet continue
pendant la nuit, avec une rencontre et des soins, puis jusqu'à l'eau.
La commande 100 parcourt quatre unités de carte en vingt minutes. Le dernier
mouvement de nage examine la terre ferme sans déplacer le nageur hors de
l'eau. La marche suivante coûte 35 minutes. Le second pas de 23 minutes
se divise en 20 puis 3 minutes, avec un seul déplacement et un seul décompte
de distance. La seconde nage dure 17 minutes. La comparaison inclut les
deux commandes de boussole suivantes pour déceler un décalage du hasard.

Après la deuxième nage, le refus de marcher arrive avant la question
sur la durée. La sortie de l'eau conserve les vêtements humides. Le jeu
distingue le départ d'une rive et la poursuite d'une traversée. Au contrôle
121, la marche s'arrête pour fatigue. Près de la rivière, la présence de
bois à côté de l'eau ne suffit pas à autoriser une rencontre forestière.
Les ordres 136, 137, 141 et 145 contrôlent des refus de marcher ou de
nager. À l'ordre 152, le changement de milieu interrompt la marche après
20 minutes. Le joueur boit ensuite 12 oz à la gourde.

Au 154ᵉ ordre, les 8 oz de `BOLOGNA` coûtent 16 minutes et déclenchent
l'intoxication. Le total de calories ingérées reste à 1 528. Le contrôle
inclut l'état actif et la date de début de l'intoxication. Après douze
heures de repos, le couguar apparaît au même endroit à la minute 2 776.
Le bruit le chasse en quinze minutes. Un départ réussi conserve le
tirage des ressources sans répéter la décision de départ. L'ordre 157
contrôle la boisson suivante et l'état du générateur aléatoire.
Le disque généré conserve ses règles de repas habituelles.

## Parcours complet dans le jeu de référence

`make test-sierra-route` joue les 108 premières commandes de
`sierra_encounter.json`, puis les 171 commandes et réponses de
[`sierra_rangers.json`](../tests/fixtures/sierra_rangers.json). Ce second
fichier donne les coordonnées et le temps cumulé attendus après chaque
ordre. Le pilote lit ces trois valeurs et arrête l'essai au premier écart.
Il n'écrit aucune de ces valeurs dans le jeu.

L'arrivée en x200/y134 demande 4 925 minutes de jeu. Le test exige le
message des rangers et un score de 734 sur l'écran final. Il produit
`build/sierra-route/report.json` et `outpost.png`. Cette victoire établit
un itinéraire reproductible sur les deux faces locales. Elle ne compte
pas parmi les contrôles communs aux deux moteurs.

## Géographie et portée des preuves

Les interactions natives consultent les 224 × 168 positions originales,
y compris les cellules impaires, le type rivière/lac et les bois.
`python3 tests/test_geography.py` compare 37 632 positions à la routine originale.
Le rendu reste une carte de 112 × 84 cellules ; les images ne sont donc pas
une reproduction exacte de la géographie fine. La cabane native doit être
trouvée pendant l’aventure ; elle n’est pas préplacée sur la carte de comparaison.

`test_journey.py` utilise une carte artificielle pour éprouver la condition
d’arrivée et le bilan de victoire. Ce test valide le mécanisme du port ; il
ne prouve pas la parité d’une aventure Sierra native.

Les tests ROM isolés de nage vérifient l’effort, la cadence et le raster
(2 880 positions, 360 caps). Ils ne remplacent pas une traversée réelle avec
collecte d’eau, rencontre, nuit et sortie sur la rive opposée.

## Validation encore à terminer

Deux états internes en dehors des champs comparés annoncent le prochain
écart. À l'ordre 156, la clôture du bilan énergétique fait passer le poids
de Sierra de 165 à 164 livres (`$4BF6`). À l'ordre 157, après avoir bu,
le drapeau de soin de l'intoxication s'active (`$47E5 + 10`). Le port
conserve 165 livres et l'état sans soin. La condition 11 reste encore
à 51 % dans les deux jeux jusqu'au prochain contrôle de santé.

À l'ordre 158 (`EAT RAISINS`, 8 oz), deux valeurs comparées divergent.
Le déficit alimentaire vaut 26,23054 dans Sierra et 26,24970 dans le port.
La différence est celle du crédit de 648 kcal pondéré à 80 % et divisé
par le poids. La condition 11 remonte à 56 % contre 52 % et la santé vaut
respectivement 4,14493 et 3,84886. Il reste à établir les seuils du bilan
de poids et de la boisson, puis à vérifier les conséquences jusqu'à
la victoire. La découverte d'une cabane et le choix
de suivre une rive nécessitent des essais séparés. Les scénarios vérifient les
champs décrits plus haut. Ils ne comparent pas tous les textes, les sons
ou la position exacte de chaque animal.
Les variantes de mort, blessures/soins et reprise de sauvegarde restent
à compléter. Voir [TODO.md](../TODO.md).

Les nuits de pleine lune constituent une règle visuelle du port : le ciel
reste noir, mais le relief, les arbres, les sites et les animaux sont visibles.
La pleine lune suit le disque entièrement éclairé de l’éphéméride 1985 ;
les autres phases gardent le paysage sombre. Cette visibilité ne change pas
la nuit utilisée par la survie. `test_moonlight.py` contrôle le rendu séparément
et ne constitue pas une preuve de parité astronomique avec l’original.
