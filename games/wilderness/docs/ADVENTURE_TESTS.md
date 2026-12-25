# Comparaison des aventures avec l'original

La parité d'une aventure complète n'est **pas validée**. La suite compare les mêmes
commandes dans les deux jeux Apple II. Elle couvre cinq scénarios courts,
une marche jusqu’à x70/y86 et un voyage jusqu’à x97/y88. Le trajet complet
du crash aux rangers reste à comparer.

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
| `encounter` | 109 | 0 différence jusqu’à x97/y88, ours, crotale, soins, pluie, traversée et seconde nage |

Les sept scénarios totalisent 216 commandes et sept contrôles de départ.
Ils ont été rejoués avec les mêmes empreintes des trois images des deux
moteurs. Ils utilisent la géographie Sierra native, sans cabane ajoutée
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

Le voyage se termine encore dans l'eau. Dans l'original, à cet endroit,
`WALK` est refusé avant la demande de durée. Le pilote du port demande
encore une durée. La suite doit couvrir cette distinction, la sortie de
l'eau, une cabane découverte naturellement, d'autres nuits et enfin
une victoire observée dans les deux jeux. Les scénarios vérifient les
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
