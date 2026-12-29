# Cabane sur la mer — Blender 5.3

Générateur Python d’une scène low-poly réaliste pour Blender 5.3, sans asset externe.

## Scène générée

- Cabane en bois sur pilotis, à moitié au-dessus du sable et de l’eau.
- Terrasse avec rambardes, escalier, porte, fenêtres et toit de palmes.
- Plage de sable fin avec rochers sur le sable et dans l’eau.
- Mer turquoise avec petites vagues géométriques et lignes d’écume.
- Forêt de cocotiers derrière la cabane.
- Petit bateau de pêche au mouillage avec bouée et cordage.
- Ciel bleu, nuages low-poly, soleil couchant et lumière chaude.
- Caméra principale et configurations de rendu déjà définies.

Les objets sont organisés en collections pour faciliter l’export vers un moteur de jeu.

## Exécution dans Blender

1. Ouvrir Blender 5.3.
2. Passer à l’espace de travail **Scripting**.
3. Ouvrir `generate_cabane_mer.py` avec **Open**.
4. Cliquer sur **Run Script**.

Le script réinitialise la scène en cours. Enregistrer le fichier Blender avant de l’exécuter si la scène actuelle doit être conservée.

## Exécution en ligne de commande

Générer et enregistrer la scène :

```bash
blender -b --python generate_cabane_mer.py -- --output cabane_mer.blend
```

Générer, enregistrer et rendre une image :

```bash
blender -b --python generate_cabane_mer.py -- --output cabane_mer.blend --render cabane_mer.png
```

## Personnalisation

- Modifier `SEED` en haut du script pour obtenir une variation reproductible de la forêt, des rochers, des palmes et des nuages.
- Modifier les collections `01_Terrain` à `08_Lumieres_camera` pour organiser ou exporter les éléments séparément.
- Modifier `configurer_lumieres_camera` pour ajuster la caméra, le soleil et le rendu.

## Vérification syntaxique

Sans Blender installé :

```bash
python3 -c "import ast, pathlib; ast.parse(pathlib.Path('generate_cabane_mer.py').read_text())"
```
