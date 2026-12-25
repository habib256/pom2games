# Essai de Wilderness sur Apple II+

Ce protocole concerne la carte générée avec la graine 1985 au niveau 4.
Les tests automatiques savent déjà où aller. Ce qui reste à observer est
la façon dont une personne découvre la route, prend ses décisions et
retrouve sa partie sur le matériel qu'elle utilise.

## Préparer une partie

1. Utiliser une nouvelle copie de l'archive de travail. Noter la révision,
   l'empreinte du ZIP, la machine ou l'émulateur et sa version, le format
   choisi et la vitesse. Conserver l'original intact.
2. Après extraction, lancer `shasum -a 256 -c SHA256SUMS` depuis le dossier
   extrait, avant toute écriture. Placer une copie inscriptible du disque
   dans le lecteur 1 du port 6. Sur émulateur, vérifier comment exporter ou
   conserver les modifications du support.
3. Donner [le guide du joueur](LIREMOI.txt) à la personne qui découvre le
   jeu. Garder les itinéraires et les mesures de mémoire hors de sa vue.
   Observer le premier démarrage à vitesse normale. Noter toute accélération
   demandée ensuite et l'action qui l'a motivée.

Pour un essai du paquet `WILDERNESS-IIplus-sans-DOS.zip`, suivre
[la procédure d'installation](INSTALLER.txt) après la vérification de
`SHA256SUMS`. Relever également l'empreinte affichée par l'installateur.
Les entrées `dsk` et `woz` de `images.json` identifient les disquettes
vierges attendues. `make check-preview` compare les images reconstruites
octet par octet à celles du ZIP complet et vérifie le refus d'une source
incompatible, de pistes altérées et d'une destination existante.

## Première prise en main

Proposer les objectifs suivants sans fournir le cap ni la solution.

| Objectif | Ce qu'il est utile de noter |
|---|---|
| Expliquer où se trouve le personnage et où il veut aller | Temps avant la première commande, recours à HELP, lecture de la légende de TOPO |
| Choisir une direction et avancer | Usage de la boussole, compréhension du nord magnétique, retour à la vue, erreurs de saisie |
| Comprendre un arrêt en cours de route | Dernières lignes lues, commande tentée ensuite, confusion éventuelle entre calcul et blocage |
| Choisir marche, course ou repos | Informations employées pour comparer l'heure, la température, la fatigue et les réserves |
| Franchir une rive ou décider de la contourner | Cap, durée demandée, délai réel, interprétation de la rive atteinte |
| Reprendre le voyage après fermeture | Message de confirmation remarqué, support retrouvé, lieu, heure et stocks reconnus |

Si la personne demande de l'aide, noter les mots employés et l'indice
donné. Conserver son premier essai, même si elle choisit ensuite de
recommencer. En cas de défaite, lui demander ce qu'elle ferait différemment
après avoir lu le bilan.

Sur une seconde copie, vérifier ensuite les deux raccourcis avec la
personne qui teste. Après `USE COMPASS`, essayer `LOOK AZ 90` puis
`LOOK AZ` suivi de `90`. Les deux annoncent la même consigne. L'erreur de
la boussole peut varier entre deux visées. Lancer `WALK 1 H` et presser
Échap dès `PREPARING`. Vérifier que l'heure et la position restent
inchangées. Refaire le trajet en attendant `TRAVELLING` avant Échap.
Noter le délai jusqu'au retour de l'invite et la durée inscrite au bilan.

## Vérification technique de la persistance

Sur une copie dédiée à chaque format et à chaque machine, utiliser le
scénario court ci-dessous. Le démarrage et le chargement d'un état
instantané de l'émulateur sont deux opérations différentes. Ici, on fait
un démarrage à froid sur le disque modifié.

1. À l'invite initiale, saisir `RESTORE`. Vérifier `NO SAVED GAME YET.`.
2. Saisir `DRINK WATER 4 OZ`, puis `SAVE`. Attendre
   `GAME SAVED AND VERIFIED.`. La gourde contient maintenant 60 oz.
3. Saisir `DRINK WATER 8 OZ`, puis `SAVE`. Attendre la confirmation.
   Saisir encore `DRINK WATER 4 OZ` sans sauvegarder. La gourde contient
   48 oz. Quitter avec `QUIT` puis `Y`.
4. Attendre la fin de l'activité du disque. Fermer puis rouvrir l'émulateur
   ou redémarrer la machine. Sur un hôte web, vérifier aussi la réouverture
   après fermeture de l'onglet. Réutiliser la même image modifiée.
5. Saisir `RESTORE` puis `DRINK WATER 1 OZ`. Le jeu doit indiquer
   `ACCESSIBLE BEFORE: 116 OZ.`. Ce total comprend les 52 oz de la
   gourde et les 64 oz restées au sol sur le site du crash. La première
   sauvegarde donnerait 124 oz, la partie quittée 112 oz.
6. Après `QUIT` et confirmation, saisir `PRINT 13+29` et vérifier que
   `42` est visible. Sur une copie protégée en écriture, contrôler aussi
   que `SAVE` signale un échec et que `RESTORE` reste utilisable.

Conserver une copie du support avant toute tentative de récupération.
Une disquette DSK et une WOZ extraites du même ZIP évoluent séparément.
Voir [Sauvegardes](SAVE.md).

Le test `tests/test_preview.py` de `make check-preview` reproduit ces
contrôles dans le cœur POM2 du dépôt. Il change aussi le réglage
`NATURE` pour contrôler une reprise sans redémarrage. Le lecteur virtuel
est éjecté et la copie écrite est ouverte dans un autre processus.

### Distinguer une session Web d'une sauvegarde DOS

Sur Mac, un essai dans deux processus de l'application POM2 avec le
profil Apple II+ a retrouvé les 116 oz sur DSK et sur WOZ. L'image modifiée
est nécessaire au second lancement. Le test doit être répété sur chaque
hôte visé et avec une vraie disquette sur Apple II+.

Pour contrôler aussi l'exécutable en ligne de commande, lancer
`make test-pom2-cli` avec le dépôt POM2 dans le même répertoire parent
que `pom2games`, ou préciser `POM2_ROOT=/chemin/vers/pom2`. Cette cible
facultative attend `build/pom2_headless`, `roms/apple2.rom` et
`roms/disk2.rom` dans cette arborescence locale. Elle démarre deux
processus par format sur une copie temporaire, contrôle le résultat BASIC,
les deux générations, les 116 oz et les 560 secteurs logiques. Elle vérifie
aussi que seule la place réservée aux sauvegardes a changé. Elle ne
modifie pas les disquettes de jeu conservées dans `parties/`.

Une autre séquence permet de distinguer les deux reprises dans POM2 Web.
Elle a été essayée en local sous Chrome, avec une DSK et le profil
Apple //e Enhanced PAL. La ROM II+ n'était pas disponible sur cet hôte.

1. Importer une copie vierge. Saisir `SAVE`, puis `DRINK WATER 4 OZ`
   et `SAVE`. Attendre la confirmation à chaque écriture.
2. Saisir `DRINK WATER 8 OZ` sans sauvegarder. Il reste 116 oz accessibles.
3. Activer `File > Automatic resume > Resume this machine on reload`.
   Attendre un enregistrement de session, puis recharger la page.
   L'écran doit encore afficher la dernière boisson de 8 oz.
4. Saisir `RESTORE` puis `DRINK WATER 1 OZ`. La réponse attendue est
   `ACCESSIBLE BEFORE: 124 OZ.` La disquette de la session a gardé le
   second `SAVE`. La première sauvegarde aurait donné 128 oz.

Ce contrôle porte sur un rechargement dans le même profil. Garder une
copie exportée du disque ou de la session avant d'effacer les données du
site, de fermer une fenêtre privée ou de changer de navigateur.

## Reproduire les contrôles du dépôt

Depuis `games/wilderness`, une construction ordinaire n'a besoin d'aucune
disquette de référence. Utiliser une arborescence vierge ou conserver les
parties à part. Pour tout exécuter dans l'ordre, lancer
`make release-check TEST_JOBS=4`. Pour isoler une étape, les cibles
suivantes partagent le même dossier de compilation.

```sh
make check-preview
make test
make test-maps
make test-routes
make test-endurance
make test-long TEST_JOBS=4
```

`test-endurance` compare deux trajets continus à leur reprise après chaque
action, disque réouvert dans un nouveau processus. Les tests de fidélité
à Sierra font l'objet d'un [protocole distinct](ADVENTURE_TESTS.md).

### Rejouer les dix niveaux

Lancer `make test-routes` pour tous les niveaux. Une fois le jeu et
`a2run` construits, on peut lancer
`python3 tests/test_routes.py 1 7` pour une sélection. Le fichier des
[parcours](../tests/fixtures/generated_routes.json) révèle les solutions.
Le pilote d'exploration a utilisé les coordonnées du joueur pour estimer
les caps. Le rejeu suit les commandes enregistrées sans consulter la position
pour décider. Il contrôle la fréquence des rencontres, la cabane, le type
de fin et les sept valeurs affichées au bilan.

Au niveau 7, les deux séquences partagent le début du voyage. L’une aboutit
à une victoire, l’autre à une mort à quatre cases des rangers. Vérifier
`ROUTE DONE` à 100 % et 95 % respectivement. Sur le bilan, vérifier qu'une
touche sans action laisse le texte visible. Avec `R`, retrouver le crash
puis la dernière sauvegarde via `RESTORE`. Avec Entrée, vérifier le retour
à BASIC et l'exécution de `PRINT 13+29`.

## Relever un incident

Noter le dernier démarrage, la dernière sauvegarde, la commande exacte,
les touches suivantes, le résultat espéré et le résultat observé. Joindre
si possible une capture, la durée de l'attente, le niveau et la graine.
Préciser si l'image a été réouverte, exportée ou remplacée depuis le
dernier `SAVE`. Conserver les supports de test localement.
