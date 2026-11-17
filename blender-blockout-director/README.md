# Blockout Director — add-on Blender

Un outil de **prévisualisation (previs) pour la vidéo IA** : on monte une scène grey-box dans Blender en quelques clics, on choisit un mouvement de caméra spectaculaire, et on exporte un paquet de référence pour Seedance ou un autre générateur vidéo. Le paquet contient la vidéo de référence, les images de début et de fin, le prompt et les données caméra.

![Aperçu des 16 mouvements (début / milieu / fin)](docs/apercu_mouvements.jpg)

## Installation

1. Construire le paquet : `python build.py`. Cela crée `dist/blockout_director-0.1.0.zip`.
2. Dans Blender (4.2 ou plus récent ; testé sur 5.2.4 LTS) : glisser-déposer le zip dans la fenêtre, **ou** *Édition › Préférences › Get Extensions › ▾ › Install from Disk…*.
3. Dans la vue 3D, ouvrir la barre latérale (touche **N**) et aller dans l'onglet **Blockout**.

## Utilisation

| Panneau | Ce qu'on y fait |
|---|---|
| **1 · Scène** | Format (16:9, 9:16, 1:1, 21:9, 4:3), durée, images/s et type de rendu. *Préparer la scène* crée le sol et règle le rendu Workbench. |
| **2 · Décor & acteurs** | 7 décors générés autour du curseur 3D : ville de gratte-ciel, couloir monumental, forêt de piliers, escalier monumental, arène, toit d'immeuble, canyon. Il y a aussi des mannequins (le petit « nez » indique la face avant), des accessoires (voiture, caisse, mur, colonne, plateforme) et *Animer le déplacement*, qui fait marcher le sujet. |
| **3 · Mouvements caméra** | Sélectionner le sujet, puis cliquer sur un mouvement. Une caméra animée est créée. **Réglages fins** : le panneau « Ajuster la dernière opération » en bas à gauche (ou **F9**). Il permet de régler la distance, la hauteur, la focale, l'amplitude, l'angle de départ, l'intensité, la courbe de vitesse et l'effet caméra épaule. |
| **4 · Plans** | La liste des plans. Pour chaque plan : l'activer, regarder à travers (œil), le modifier (engrenage) ou le supprimer. *Afficher les trajectoires* dessine le chemin des caméras. |
| **5 · Export vers l'IA vidéo** | Description et style du plan, puis export du plan actif ou de tous les plans. |

### Les 16 mouvements

Orbite · Spirale montante · Bullet time · Travelling avant · Travelling arrière · **Dolly zoom (Vertigo)** · Grue montante · Grue descendante · **Révélation drone** · **Plongée FPV** (avec inclinaison dans les virages) · Zénithale rotative · **Contre-plongée héroïque** · Dutch angle · Travelling latéral (suit un sujet animé) · Whip pan · Fly-through.

Les plans d'un même projet couvrent tous la même action : ce sont des angles différents sur la même scène. Si le sujet est animé, les caméras suivent sa trajectoire.

### Ce que produit l'export (un dossier par plan)

- `SHxxx_reference.mp4` : la vidéo grey-box (H.264), à donner comme référence de mouvement.
- `SHxxx_first_frame.png` / `SHxxx_last_frame.png` : les images de début et de fin, pour les modèles qui acceptent une image de départ ou de fin.
- `SHxxx_prompt.txt` : un prompt en anglais. Il est construit à partir de ta description, du mouvement, de la focale, de la durée, du format et du style.
- `SHxxx_camera.json` : position, rotation, focale et champ de vision pour chaque image. Il sert à réutiliser la caméra dans un autre outil.

Les rendus utilisent Workbench : ils sont rapides et ne demandent pas de GPU puissant.

## Limites connues (v0.1)

- **Aucun appel direct à Seedance ni à une API** : l'add-on prépare les fichiers, et l'envoi se fait sur la plateforme (Tein, BytePlus, etc.). Les entrées acceptées (vidéo de référence, image de début ou de fin) dépendent du modèle et de la plateforme. Je ne les ai pas vérifiées.
- Les mouvements sont « cuits » en une image clé par image. Pour les modifier, on régénère avec le bouton engrenage au lieu de déplacer les clés à la main.
- Dans un décor dense (ville, canyon), certaines trajectoires peuvent traverser un bâtiment, par exemple le début de la plongée FPV. Il faut alors ajuster la distance, l'angle de départ ou l'intensité.
- Les mannequins sont rigides : ils ne sont pas articulés.

## Développement

- Tests sans interface : `pip install bpy` (le module Blender, ici 5.2.4), puis :
  - `python tests/run_tests.py` : décors, mannequin, les 16 mouvements, cadrage du sujet, prompt et JSON.
  - `python tests/run_tests.py --render --out /tmp/bd` : en plus, le rendu MP4, les PNG et une vignette par mouvement. Sur Linux sans écran, il faut Mesa EGL et `EGL_PLATFORM=surfaceless`.
  - `python tests/check_ui.py` : vérifie le code des panneaux contre l'API `UILayout` réelle de Blender.
- Pour ajouter un mouvement : écrire une fonction `f(t, ctx) -> Pose` dans `blockout_director/moves.py` et l'ajouter à `MOVES`.

Licence : GPL-3.0-or-later. C'est la licence habituelle des add-ons Blender, puisqu'ils utilisent l'API GPL de Blender.
