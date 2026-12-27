# WARGALAGA II — dessins et sprites

## Les 13 ennemis de la disquette

La [planche conceptuelle](bestiary-v2.png) propose treize ennemis.
Les deux vues [A](bestiary-hgr.png) et [B](bestiary-hgr-b.png) agrandissent
les pixels dessinés pour l’Apple II. Les petites espèces sont agrandies
davantage que les boss. Les [captures A](bestiary-screen.png) et
[B](bestiary-screen-b.png) montrent les proportions réelles sur un seul
écran HGR dans l’émulateur. Le [bestiaire](../screenshots/bestiary.png)
montre les quatre teintes des huit espèces animées. Le jeu alterne les
teintes tous les six paquets et réserve les scarabées verts à l’escorte
de DOOM au niveau 100.

[Le dessin natif](../tools/fleet.py) emploie sept cellules sur huit lignes
pour les petits, dix sur seize pour les gros et vingt-quatre sur vingt-huit
pour les boss. Chaque cellule correspond à deux points horizontaux.
Les canons amovibles des boss occupent les six dernières lignes.
Depuis le répertoire du jeu, `python3 tools/fleet.py build` produit les
deux pages HGR de 8 192 octets et les vues agrandies.

Les premiers essais de [formation au niveau 6](formation-hgr.png),
[RAY au niveau 25](ray-hgr.png) et [DOOM au niveau 100](doom-hgr.png)
utilisent les tables de sprites chargées temporairement dans la mémoire
de l’émulateur au premier rendu. Les couleurs et les escortes ont été
choisies pour ces essais. Les captures du [niveau 6](../screenshots/demo.png),
du [niveau 25](../screenshots/demo-boss.png) et du [niveau 100](../screenshots/nova.png)
montrent les couleurs et les escortes de la disquette.

## Vaisseau et objets de la disquette

Les planches [vaisseau et ennemis](fleet.png) et [bonus](loot.png)
ont été créées avec ImageGen le 25 décembre 2026. Les dessins ont
été repris cellule par cellule dans [sprites.py](../tools/sprites.py)
pour garder les encoches des ailes, les deux poses de chaque espèce
et la lisibilité des lettres. Les 35 bonus ont été redessinés à la main
le 27 décembre 2026, sans suivre cette planche. Le [résultat sur une page HGR](../screenshots/fleet.png)
réunit les formes du vaisseau et les 35 icônes de 7 cellules sur 13 lignes.
Au titre, **B** ouvre le guide illustré.

<details>
<summary>Prompts ImageGen du vaisseau, des objets et de la deuxième planche</summary>

```text
A production-ready sprite design sheet for an original 1980s Apple II arcade space shooter. Wide landscape canvas, 4 columns by 2 rows, exactly EIGHT pixel art sprites evenly spaced at the centers of equal invisible tiles, on solid pure black. No titles, frames, stars, shadows, text or gradients. Incredibly bold charming forms readable at thumbnail scale, chunky crisp, straight hard pixel edges. Each sprite looks roughly 14 pixels wide x 10 tall magnified by nearest-neighbor. No antialiasing. Restricted palette pure bright white, electric cobalt, saturated tangerine, phosphor lime, electric purple. Sculpt with large colored planes and sparkling pure white accents for eyes, wing tips, cockpit, etc. Clean iconic shapes, satisfying elegant symmetry, dramatic tiny silhouette. Front-facing alien bugs descending towards the player, spacecraft viewed vertically from above. Center every sprite within its own quadrant of the row and keep ample black gutter. Top row from left to right: 1) the hero starfighter pointing UP, brilliant white arrowhead nose, sapphire canopy, outward raked white delta wings with two raised blue wingtip cannons and two vivid orange thrusters, dark recessed cut-outs; 2) tiny hornet with huge blue and orange swept wings, white eye stripe, pointed stinger down; 3) red-orange mechanical crab with raised pincers and black angry eyes on white faceplate and split legs; 4) green purple alien squid with a bright domed head, big black eyes and dangling tentacles. Bottom row from left to right: 1) radiant purple winged moth in a V shape with bright paired wing markings and lime spine; 2) broad blue saucer with orange lights and a white glass dome; 3) chunky green armored scarab alien, paired horns, hot purple carapace with white seam; 4) a distinct large white/green spinning-saucer hunter with a luminous violet eye scanner and hanging spikes. Fantastic extremely clean, hand-made arcade pixel art. Every sprite isolated with no extra elements.

Draw an original actual ITEM SPRITE SHEET for an exquisite vintage 1980s Apple II arcade vertical space shooter. Exactly 35 distinct isolated chunky pixel art icons arranged in a precise evenly spaced 7 columns by 5 rows grid against pure solid black. Wide landscape 7:5 ratio canvas, no frame lines, no gridlines or decorations, no captions or numbers outside icons. Each is like extremely clean, tiny 14x13 pixel art enlarged nearest-neighbor. Highly legible, very clear shape and strong negative space. No antialiasing. Use only black, pure bright white glints, saturated electric violet, royal blue, lime green and golden orange. One jewel color per item plus black and small bright white shine reflections. Glorious arcade treasure, faceted corners, strong iconic shapes, each item fills 75% of its tile with safe even black gutters. Absolutely no extra pictures. Exact columns:
ROW 1: Four different valuable collectible coins, green, orange, blue, purple, each with a large black $ sign; then three blue futuristic energy capsules bearing large black "S", "B", "T" respectively.
ROW 2: violet blaster badges bearing respectively one upward missile, twin missiles, triple missile fan, short dotted bursts; blue downward shield with a cross; shiny orange pixel heart; bright white skull with black eyes.
ROW 3: five chunky enamel pins with big white letters "E", "X", "T", "R", "A" one letter per pin with green edging; two orange faceted diamond badges with black "2", "5".
ROW 4: a green energy bubble around a tiny white spaceship; a white and blue snowflake; five medals with V-shaped ribbons and the numbers 1 2 3 4 5 respectively.
ROW 5: medal 6, black hollow cursed medal, blazing golden meteor, green mystery card with a big black question mark, and three point chips marked "1K", "5K", "10K".
All designs front facing, all 35 clearly legible and unique. Sharp flashes of white, juicy silhouettes, hand-placed square pixels.

Create a completely new iconic BESTIARY pixel art master sheet for an original high-energy Apple II vertical arcade space shooter. This is a polished ART DIRECTION PROPOSAL of the sprites, a single museum-quality retro Japanese arcade pixel artist's work, not a document or UI. Jet BLACK pure #000 background from edge to edge, no text, NO letters, NO numbers, NO typography, NO frames, NO cell borders, no scenery, no interface, no decoration, no stars. Perfectly spaced and optically centered, gorgeous as a poster. Vertical poster, aspect 2:3. Exactly THIRTEEN different enemy creatures, front/top view fully symmetrical, aggressive faces at the BOTTOM of each silhouette looking DOWN at the player. They are fantastic insectoid space machines with clear eyes, fangs and chitinous armour. All are isolated with generous black space on all sides, clean, complete and uncropped. Absolutely NO player ships. No duplicates, no alternate animation frames.
LAYOUT: precisely 5 horizontal rows. The TOP HALF of the canvas holds 3 rows of THREE smaller different sprites per row on a regular 3 column grid. The LOWER HALF holds 2 rows of TWO huge intricate boss sprites per row on a 2 column grid. That is 3 + 3 + 3 + 2 + 2. Upper rows compact, lower bosses much wider and more imposing. Each sprite should be a distinct unmistakable graphic silhouette especially when viewed very small.
Row 1: LEFT a vicious yellow amber and black striped needle WASP with four sharp white and ice-cyan wings sweeping up, ruby compound eyes, one downward stinger. CENTER a bright red-orange samurai hermit CRAB robot with two upright huge open pincer claws and dark steel angry face with a luminous eye slit. RIGHT a turquoise and sea-green domed alien SQUID with black angry slant eyes and FOUR distinct wiry curved hanging tentacles ending in electric tips.
Row 2: LEFT a stunning plum-violet and hot pink LUNA MOTH with a white head and long elegant split trailing wings pierced by glowing yellow eye spots. CENTER a classic cobalt and azure flying SAUCER with a single huge red glass cyclops eye on the round silver rim, icy dome and two short orange thrusts. RIGHT a metallic lime green STAG BEETLE knight with enormous thin curling fork horns pointing upward, faceted jade carapace, mask-like angry eyes, jointed feet.
Row 3: LEFT a wide burnt-orange dragonfly-like HORNET ACE with a medieval chrome face, massive twin conical drill cannons and slim double raised wings. CENTER a sinister ivory white floating human SKULL MACHINE with deep black eye sockets and tiny burning red pupils, silver cheekbones, segmented teeth, violet temple vents. RIGHT an odd and elegant ring UFO sentry with a floating luminous emerald eye ball held inside TWO open white chrome crescent blades, three green downward spikes.
Row 4, two huge bosses: LEFT the royal electric BLUE MANTA boss with dramatic swept-up pointed long crescent manta wings, dark navy mech plating with cyan edge lights, bright tangerine central reactor, two separate underslung gun pods. RIGHT the huge burning vermilion RED LOBSTER CLAW emperor boss, two monstrous asymmetric-toothed pincer jaws raised high beside a savage horned golden mask face, menacing blue eyes, heavy steel blue weapon muzzles underneath.
Row 5, two huge bosses: LEFT the spectacular brightest MAGENTA butterfly QUEEN boss with turquoise thorax, four enormous scalloped fuchsia wings, graphic big black and yellow eyespots and silver gun pods at bottom. RIGHT the ultimate looming toxic EMERALD demonic death's-head fortress, angular skeletal bone-white jagged teeth, two long lime horns, evil glowing scarlet eyes, dark purple and jade metallic spiked shoulder armour, twin green plasma barrels.
Art direction: EXCEPTIONAL hand-pixelled graphics. Crisp deliberate SQUARE PIXELS, limited palettes, luminous specular highlight clusters, chunky bevelled vivid saturated colour ramps, bands of dark selective outlines and clean black negative spaces separating details, strong contrast like a beautifully restored 16-bit pixel arcade cabinet sprite atlas. Small sprites look like 26 by 22 native pixels, bosses look like 50 by 42 native pixels, all enlarged by nearest neighbour so pixels are clearly visible and countable. No blurry edges, no bloom, no antialiasing, no thin lines, no vector art, no painterly rendering, no tiny noise. Make a striking coherent set of playful and truly intimidating arcade monsters with instantly readable designs.
```

</details>

## Première planche des quatre boss

La [planche des boss](bosses.png) provient de l’outil ImageGen intégré
utilisé le 25 décembre 2026. Dans l’ordre de lecture, la raie, le crabe,
le papillon et le crâne correspondent aux touches 1 à 4 du titre et aux
niveaux 25, 50, 75 et 100.

[`bosses.py`](../tools/bosses.py) servait à réduire les silhouettes de cette
première planche. La version actuelle utilise les dessins de `fleet.py`.
Sur les six lignes du bas, le cœur et les canons doivent
occuper des octets distincts pour qu’un canon détruit puisse disparaître.
Le [titre](../screenshots/title.png) et les combats utilisent les mêmes
dessins. Le 65C02 calcule les décalages horizontaux à l’entrée du combat.

### Consigne des boss envoyée à ImageGen

```text
Use case: stylized-concept
Asset type: original hand-authored ultra-low resolution arcade pixel art SPRITE SHEET. Wide landscape canvas aspect ratio 1.72:1. Just the art, perfectly solid pure black background. Exactly FOUR DIFFERENT large end-of-level alien machines in a precise 2 by 2 grid. Each quadrant is a wide landscape 48:28 rectangle. Each individual ship is centered in its own quadrant, separate, taking up nearly its whole width and height with thin pure black margins. No frames, no dividers, no words, no numbers, no shadows, no stars.
Style of a real 1980s 8-bit computer, super bold, bright hard-edged pixels. Very coarse grid of exactly 24 columns of DOUBLE-WIDE pixels and 28 rows per boss. NO antialias, no gradients. Each ship is strictly bilateral, facing the viewer front-on, threatening, with a bright central white energy core, thick colored armor and two distinct identical cannon pods low on the left and right edges pointed straight DOWN. Keep lower center clear except for the glowing reactor. A few thick black gaps inside like a stencil. Large simple silhouettes. Use only black, pure white, and TWO distinct vivid colors in each quadrant.
TOP LEFT: electric blue and gold-orange armored manta ray, orange domed center, blue dramatically upswept blade wings, bright round white eye, blue gun pods.
TOP RIGHT: bright orange and blue mechanical horned crab with high raised orange claws, low square blue head with a white T visor and stout orange gun pods.
BOTTOM LEFT: vivid purple and lime green sinister space moth with four broad scalloped violet wings, lime antennae and lime torso, vivid white diamond-shaped center and purple gun pods.
BOTTOM RIGHT: bright lime green and purple armored alien skull battleship. Green angular crown of three tall spikes and two eerie white rectangular eyes, violet jaw, white central vertical reactor, green gun pods.
All four should be clearly different. Sharp chunky clusters on a very coarse grid. Flat 2D game sprites only, immediately readable when tiny.
```

## Panneaux latéraux

La planche [panels.png](panels.png) a été créée avec l’outil ImageGen
intégré le 25 décembre 2026. Chaque colonne correspond à 25 niveaux.
La rangée supérieure fournit les vaisseaux de gauche, la rangée inférieure
les casques de droite. Le fermoir au sommet de chaque cadre sépare les
instruments dans le jeu.

[walls.py](../tools/walls.py) compile les deux panneaux dans une même
tuile HGR de 512 octets par colonne. L’échantillonnage tient compte des
deux moitiés de chaque insigne pour conserver les détails symétriques
sur 14 cellules de couleur. Le jeu dessine les chiffres et les jauges
indépendamment des insignes.

### Consigne des panneaux envoyée à ImageGen

```text
Use case: stylized-concept
Asset type: ORIGINAL very low resolution pixel-art texture atlas for a space arcade game's two side instrument panels. The actual texture art only.
Create a perfectly SQUARE sprite sheet on PURE BLACK, exactly FOUR equal columns by TWO equal rows. Each of the 8 portrait rectangular tiles is twice as tall as it is wide and contains one striking power emblem inside a slender angular sci-fi mechanical frame. No gutters, no drop shadows. Number of cells is critical, precisely 4 across by 2 down. Draw at the chunky resolution of only 14 square pixels wide by 32 pixels tall per tile. Strong graphic silhouettes, strictly hard pixel edges, thick steps, no fine detail. Large black spaces around the symbols. Front view. Every tile is entirely visible, never cropped.
Four columns have different single colours, in this order: electric azure blue, bright amber orange, bright purple violet, vivid emerald green. Both rows of a column use the same colour. Each tile uses ONLY its assigned pure colour plus pure black and a few small white pixel highlights, no gradients.
All FOUR TOP ROW tiles show different iconic high-tech player fighter insignias from above, sharp pointed nose UP, bold colour swept wings, white cockpit block and twin vertical exhaust trails below. All FOUR BOTTOM ROW tiles show different chunky sci-fi armored robot face insignias, distinct helmets, big bright white eyes on black visor and squared jaws. These are stylish original heraldic symbols.
Every tile has a slim vertical luminous rail hard against each side, a small horizontal metallic clasp at the very top (first one-eighth of each tile) and a stepped base. The clasp is simple, a straight horizontal coloured wing with a tiny central notch on black. Leave a line of black below it. The entire middle must clearly centre the emblem against black. Prioritize each large legible silhouette over frame details.
No writing or numbers, no lettering, no typography, no watermark, no stars, no backgrounds, no other elements. All 8 cells precisely aligned.
```

### Première version

La [planche des réacteurs](rails.png) est conservée pour référence.
Elle avait été créée le même jour avec ImageGen intégré et la consigne
suivante.

```text
Use case: stylized-concept
Asset type: original in-game pixel art sprite sheet for a retro space shooter's two vertical cockpit side rails, to be mirrored and packed into Apple II graphics.
Create ONE WIDE LANDSCAPE 7:4 bitmap. Exactly FOUR adjacent equally wide, very tall narrow vertical mechanical panels side by side, each spanning one quarter of the width and the full height. Fill the image edge to edge, absolutely NO margins or gaps. Strict front orthographic. Each panel is a single symmetric armored starship power conduit. The motifs must still read after reducing each panel to 14 columns by 32 chunky square pixels. Use very coarse crisp pixel art, enormous simple shapes and lots of black negative space.
For each panel: narrow continuous luminous straight rails on both outside edges, dark recessed interior. A stack of 2 or 3 large chunky downward-pointing chevron armor plates at the top. In the lower half, a large central glowing geometric energy core framed by stepped mechanical jaws and short vertical light strips. Give each panel a distinctive core silhouette, respectively a diamond, a hexagon, a four-point star, a vertical capsule.
Each module uses ONLY black, its single saturated hue and a few small near-white specular highlights. From left to right use electric blue, amber orange, bright violet and emerald green. Hard-edged graphic silhouettes, tiny palette, high contrast, no outlines around the sheet, no shading gradients, no fine texture, no intricate detail, no haze. No letters, numbers, text, watermarks, no separate sprites or spaceships, no scenery or stars. This is a raw texture atlas, no UI mockup.
```
