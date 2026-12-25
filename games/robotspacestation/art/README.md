# Robot Space Station — illustrations du titre

La [planche originale](orbit.png) a été créée le 25 décembre 2026 avec
l’outil ImageGen intégré. [Le convertisseur](../tools/gen_title.py) lit
le PNG local et produit les deux panneaux DHGR de 35 × 72 pixels couleur.
Les pixels étant deux fois plus larges que hauts, le robot et la station
gardent leurs proportions à l’écran. Les deux panneaux occupent au total
2 880 octets dans FRONT.

[Le titre](../src/title.c) dessine les lettres et les étoiles séparément.
Les [drones en salle](../src/sprites.c) reprennent à la main la coque
blanche, les deux yeux et la pince orange du robot dans les dimensions
de leur sprite de jeu.

## Consigne envoyée à ImageGen

```text
Use case: stylized-concept
Asset type: original in-game sprite atlas for a retro Apple II game about repairing robots on an abandoned space station. A WIDE LANDSCAPE canvas, exactly 2:1. TWO individual SQUARE panels side by side, on one continuous pure black background with no dividing line. Each illustration fills its own square with a narrow margin. No overlap. Two large motifs only.
LEFT HALF: a single chunky floating maintenance drone, three-quarter view facing right into the center. Friendly, intelligent, tough little robot, short antenna with orange tip, rounded boxy white helmet, bold black visor with two big bright cyan rectangular eyes, small compact dark blue body, orange side caps, one raised orange mechanical two-pronged claw, two tiny orange rocket flames below. Distinct simple silhouette.
RIGHT HALF: a single iconic massive orbital space station, an enormous tilted elliptical white and blue torus with four thick spokes and a central tower, a band of orange luminous windows, two short cobalt solar wings, seen in three-quarter view. The open sections of the ring show pure black through them.
Art direction: gorgeous, very coarse handcrafted 1980s 8-bit pixel art sprites. Very few colours with big areas of pure white, cobalt blue, cyan, dark indigo, black and tangerine orange. Hard square stair steps, chunky strong graphic shapes, extremely high contrast and dramatic highlights. Must remain clearly legible at just 35 pixels across each picture. No gradients or glow, no antialiasing, no fine detail, no texture, no stars, no ground, no frames, no shadows on background, no letters, no text, no emblems, no numbers, no UI. Both silhouettes fully visible, uncropped, isolated on solid pitch black.
```
