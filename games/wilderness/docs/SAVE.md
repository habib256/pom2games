# Sauvegarder sur Apple II+

Sur une carte générée, la partie tient sur la disquette du jeu. Extrayez
la DSK ou la WOZ de l'archive dans un dossier inscriptible, hors de
`build/`. Conservez l'archive vierge. Pour plusieurs parties indépendantes,
faites une copie par partie. Une nouvelle compilation peut remplacer
l'image de développement.

1. Démarrez sur la copie dans le lecteur 1 du port 6. Gardez-la insérée.
2. À l'invite, tapez `SAVE` puis Entrée. Attendez `GAME SAVED AND VERIFIED.`
   avant de quitter. Une écriture complète prend plusieurs dizaines de
   secondes à la vitesse Apple II.
3. Vérifiez que l'émulateur conserve les écritures sur cette image à la
   fermeture. Certains modes de test les gardent en mémoire seulement.
4. Au prochain démarrage sur **cette même copie**, tapez `RESTORE`. Le jeu
   démarre toujours au crash. La restauration remplace la partie en cours
   dès qu'une copie valide est trouvée. `QUIT` ne sauvegarde rien.

## Si un message signale un problème

| Écran | Que faire |
|---|---|
| `NO SAVED GAME YET.` | Les deux fichiers sont vierges. Vérifiez l'image montée et la persistance des écritures de l'émulateur. |
| `BACKUP RESTORED. CHECK DISK.` | Une seule copie a permis la reprise. Vérifiez l'heure dans STATUS et conservez une copie du disque avant de sauvegarder de nouveau. |
| `WRITE PROTECTED OR LOCKED.` | Une lecture reste possible. Enregistrez sur une copie inscriptible du disque. |
| `WRONG MAP OR SAVE VERSION.` | Utilisez l'image avec laquelle la partie a été jouée. Changer de carte ou de format invalide la sauvegarde. |
| `DAMAGED SAVE. GAME UNCHANGED.` | Aucune copie utilisable. La partie en mémoire est conservée. Récupérez une copie externe si possible. |
| `SAVE FILE MISSING.`, `DISK FULL.`, `SAVE DISK ERROR.`, `SAVE VERIFICATION FAILED.` | L'écriture n'est pas confirmée. Gardez la disquette et vérifiez le support. Les fichiers manquants ne sont pas recréés. |

Une sauvegarde réussie est relue par DOS. Cette vérification ne couvre ni
la persistance au niveau de l'hôte, ni une panne matérielle commune aux
deux fichiers. Les deux générations servent à la récupération automatique.
Il n'y a qu'un emplacement de jeu sélectionnable.

## Reprendre une partie après une mise à jour

Pour une partie neuve, `make playdisk PLAYDISK=parties/voyage.woz`
copie la WOZ de travail. L'extension par défaut est `.dsk`. Un fichier
existant est conservé. Si vous avez utilisé une ancienne version de
`playdisk` avec un nom en `.woz`, vérifiez le format réel sur une copie.
Une image de 143 360 octets créée par cette ancienne commande est une DSK.
Donnez l'extension `.dsk` à la copie avant le transfert.

Avec les sources du dépôt, fermez l'émulateur et lancez les commandes
depuis `games/wilderness/`. Elles utilisent le disque créé par `make play`
et la nouvelle compilation de la même carte.

```sh
make transfer
make play PLAYDISK=parties/WILDERNESS-1985-4-updated.dsk
```

Entrez `RESTORE`, vérifiez la date, la position et les réserves. Les anciens
fichiers restent intacts. Conservez-les le temps de valider la reprise.
Le prochain `make play` sans argument reprend toujours le fichier d'origine.
Pour une autre carte ou pour choisir les deux noms de fichier, précisez la
graine et le niveau de la partie.

```sh
make transfer SEED=7 LEVEL=8 PLAYDISK=parties/montagne.dsk NEW_DISK=parties/suite.dsk
make play SEED=7 LEVEL=8 PLAYDISK=parties/suite.dsk
```

Pour utiliser une DSK vierge déjà extraite d'une archive, vous pouvez
appeler directement l'outil fourni avec les sources.

```sh
python3 -I tools/transfer_save.py ancienne.dsk suite.dsk --base WILDERNESS.dsk
python3 -I tools/transfer_save.py ancienne.woz suite.woz --base WILDERNESS.dsk
```

La base est toujours une DSK vierge de la nouvelle version. Pour la
partie et sa destination, choisissez indépendamment une DSK DOS 3.3 de
140 Ko ou une WOZ2 de la préversion, avec sauvegardes WLS 1. Par exemple,
`make transfer PLAYDISK=parties/voyage.woz NEW_DISK=parties/suite.dsk`
permet de poursuivre en DSK.

La lecture WOZ2 se limite à la disposition standard de ces archives
pom2games. Elle contrôle la somme globale et les 16 secteurs des 35 pistes.
Une image remaniée par un autre outil peut être refusée. Dans ce cas,
conservez l'original et utilisez une exportation DSK si votre émulateur
le permet. L'écriture WOZ2 fabrique une nouvelle disquette inscriptible
et relit ses 560 secteurs avant de créer le fichier.

Le transfert vérifie la
signature de carte et chaque enregistrement, puis relit la nouvelle
image. Il copie uniquement les données des sauvegardes valides. Une copie
abîmée est signalée et laissée vierge dans l'image produite. Aucune
sortie n'est créée si les deux copies sont inutilisables, si le disque
de base contient déjà une partie, si la carte diffère ou si le fichier
de destination existe. En cas d'échec à l'écriture, choisissez un autre
nom et gardez le disque initial.

## Format WLS 1

Le module `WILDSAV` s'exécute dans la fenêtre `$5800–$5FFF`. Pendant
l'affichage de texte, il réutilise la page graphique pour l'enregistrement
en cours (`$2000`), la meilleure copie (`$2800`) et les variables de
travail à partir de `$3000`. La vue est redessinée au retour. Seules les
plages de données résidentes répertoriées dans
[`save_layout.py`](../tools/save_layout.py) sont transférées.

Les fichiers DOS 3.3 binaires `WSAVE.A` et `WSAVE.B` occupent chacun une
liste pistes/secteurs et six secteurs de données préalloués. Chaque
enregistrement fait **1 334 octets**, en incluant l'en-tête DOS. Les
entiers multioctets ont l'octet de poids faible en premier.

| Décalage | Taille | Champ |
|---:|---:|---|
| 0 | 2 | Adresse DOS `$2000` |
| 2 | 2 | Longueur après l'en-tête DOS, 1 330 |
| 4 | 4 | Les trois caractères `WLS` et la version binaire 1 |
| 8 | 4 | CRC32 du fichier complet `map.bin`, forêt comprise |
| 12 | 2 | Génération de 1 à 65 535 puis 1. Zéro désigne une copie vierge |
| 14 | 1 318 | État du joueur, objets et réserves, météo, santé, expositions, horloges, rencontres, pas en attente sur la rive et générateurs aléatoires |
| 1 332 | 2 | CRC-16/CCITT-FALSE des 1 332 premiers octets |

La lecture utilise une taille et des destinations compilées dans le
module. Les deux enregistrements sont contrôlés séparément. Le programme
vérifie l'en-tête, la somme et plusieurs bornes de cohérence avant
d'appliquer la génération valide la plus récente. Il invalide ensuite les
caches d'affichage et de vêtements. Pour écrire, il alterne les fichiers,
ferme puis rouvre la cible et compare tous les octets. Une erreur de
lecture ou un en-tête incompatible bloque l'écriture. Ces contrôles
visent les accidents de disque et les incompatibilités de format.

Les cartes de comparaison à 24 banques utilisent la place disponible pour
la géographie. Elles n'embarquent pas ces fichiers. Avant un changement de
format, mettre à jour ensemble la version, les plages, les tailles et les
tests de lecture de [`test_save.py`](../tests/test_save.py).

`make check-preview` rejoue d'abord la [recette de persistance](RECETTE.md)
dans POM2 sur les deux formats extraits du ZIP. Il contrôle la seconde
sauvegarde dans un nouveau processus, transfère les deux enregistrements
de la WOZ écrite par POM2 et vérifie aussi le refus d'écriture sur WOZ
protégée. Il joue ensuite deux parcours.
`test_checkpoint.py` exporte la DSK après deux sauvegardes et la reprend
dans un autre processus pendant une rencontre. `test_expedition.py` couvre
une nuit en cabane, la tente, les deux traversées et cinq redémarrages.
`test_defeat.py` vérifie aussi le bilan et le retour à BASIC sur WOZ.
`make test-maps` reprend des parties sur deux graines et dix niveaux
et vérifie les refus entre cartes incompatibles.

`make test-endurance` rejoue les deux itinéraires d'abord en continu,
puis avec 19 et 37 redémarrages. Chaque fois, le test ouvre la dernière
image écrite dans un nouveau processus. Il vérifie les numéros de génération,
le contenu des deux fichiers, les données restaurées, le texte et l'image.
La consultation de STATUS doit rendre la vue exacte qu'elle vient de
masquer. Une sauvegarde intermédiaire peut avoir effacé une alerte unique
dans la partie droite de la deuxième ligne du tableau de bord.
