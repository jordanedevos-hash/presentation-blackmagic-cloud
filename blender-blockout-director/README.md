# Blockout Director — des mouvements de caméra de cinéma pour la vidéo IA

Dans Blender ou depuis **Claude Code** : on choisit (ou on invente) un mouvement de caméra, l'outil construit
la scène en volumes gris avec des **capsules rayées** à la place des personnages, rend la **vidéo de référence
de mouvement**, écrit le **prompt Seedance 2.5** et peut l'envoyer à Seedance via **Tein**.

![12 des 108 modèles de plans](docs/apercu_modeles.jpg)

C'est une réécriture pour Blender du système de Sirio Berati (TEIN) :
[ai-filmmaking-camera-control-seedance-2-5](https://github.com/sirioberati/ai-filmmaking-camera-control-seedance-2-5),
sous licence MIT (voir [NOTICE.md](NOTICE.md)). Son moteur three.js, ses modèles de plans, ses règles de mise en
scène et ses phrases de prompt ont été transposés en Python / Blender.

## Ce qu'il y a dedans

- **108 modèles de plans**, chacun avec « ce que ça raconte » et ses chiffres :
  - 48 mouvements caméra : orbite, dolly zoom, grue, steadicam, FPV, whip pan, tonneau, piqué de drone…
  - 34 angles et valeurs de plan : du très large au très gros plan, plongée, contre-plongée, fisheye, téléobjectif…
  - 8 plans d'action : bullet time, snorricam, crash zoom, sprint en dolly zoom, chute…
  - 15 plans sur objets et véhicules : orbite héroïque, flyby, rotation produit, spirale zénithale…
  - 3 plans-séquences : grue, suivi puis whip ; piqué de drone dans une poursuite ; orbite, avancée puis bascule de point.
- **Un moteur de caméra** : le cadrage est calculé à partir de la valeur de plan et de la focale. Il y a
  20 mouvements de base enchaînables en un seul plan, plus l'effet caméra épaule, le débullé et le ralenti
  (temps figé).
- **Des plans sur mesure** décrits en JSON ([docs/SPEC.md](docs/SPEC.md)). Exemple :
  [examples/rooftop_decision.json](examples/rooftop_decision.json), qui enchaîne un piqué de drone sur un toit,
  un suivi de dos puis une orbite basse qui remonte.
- **12 décors en volumes gris** : labo caméra, avenue, route, studio, ville, couloir, forêt de piliers, escalier,
  arène, toit, canyon, sol nu.
- **Un prompt Seedance en 6 blocs** avec les phrases testées par l'auteur original, plus un **contrôle qualité**
  qui repère les mots qui font des statues, les trépieds dessinés, la musique parasite et les mots filtrés.
- **L'envoi à Seedance 2.5 via Tein** : en brouillon d'abord, le coût est affiché avant, et rien ne part sans
  confirmation.

## Pourquoi des capsules et pas des mannequins

D'après les tests de l'auteur original, un mannequin humain rend la caméra juste mais les corps raides :
Seedance recopie sa raideur. Une capsule rayée, avec un point blanc là où la personne regarde, donne seulement
la place, la taille, l'orientation et le rythme. Le jeu d'acteur vient du texte.

## Utilisation avec Claude Code

1. Installer le skill une fois : `scripts/install_skill.sh`. Il le copie dans `~/.claude/skills/plan-cinema`.
2. Dans n'importe quel projet, demander par exemple : « fais-moi un plan de 10 s où elle avance vers le bord du
   toit, caméra qui tombe du ciel puis tourne autour d'elle en contre-plongée ».
3. Claude choisit ou compose le mouvement et écrit le spec, puis lance `scripts/bd build`. Il regarde la planche
   de contrôle, corrige, et te montre la planche, la vidéo et le prompt. Il n'envoie à Seedance que si tu le
   demandes.

Commandes utiles (`scripts/bd` trouve Blender tout seul ; sinon `BLENDER=/chemin/vers/blender`) :

```bash
scripts/bd templates                 # la bibliothèque
scripts/bd show CAM42                # un modèle en détail
scripts/bd prompt examples/rooftop_decision.json
scripts/bd build CAM06-Orbit --out shots/orbite
scripts/bd tein-send shots/orbite    # affiche ce qui serait facturé ; ajouter --yes pour envoyer
```

## Utilisation dans Blender

1. Construire le paquet avec `python build.py`, ce qui crée `dist/blockout_director-0.2.0.zip`. Le glisser dans
   Blender, ou passer par *Préférences › Get Extensions › Install from Disk*. Il faut Blender 4.2 ou plus récent ;
   il a été testé sur Blender 5.2.4 LTS.
2. Dans la vue 3D, ouvrir le panneau latéral (**N**) puis l'onglet **Blockout** :
   - **1 · Modèles de plans** : choisir une famille et un modèle, le format, éventuellement un autre décor,
     puis cliquer sur **Créer ce plan**. **Ouvrir un projet JSON** charge un spec écrit par Claude Code.
   - **2 · Plans** : passer d'un plan à l'autre (une caméra par plan, coupes par marqueurs).
   - **3 · Prompt Seedance** : personnages, tenues, lieu, jeu, son, en anglais. Le prompt est copié et contrôlé.
   - **4 · Export & Seedance** : **Exporter la référence** produit `reference.mp4`, les images de début et de fin,
     `prompt.txt` et `camera.json`. **Envoyer à Seedance** fait un brouillon payant après confirmation, et
     **Vérifier / télécharger** récupère le résultat.

La clé Tein se met dans la variable d'environnement `TEIN_API_KEY` (créée sur tein.ai › Dashboard › API keys).
Elle n'est jamais écrite dans un fichier.

## Limites connues

- **Le client Tein n'a pas encore été testé contre la vraie API.** Il est écrit d'après la documentation recopiée
  dans le dépôt de Sirio Berati (7 nov. 2026), et l'API n'était pas joignable depuis l'environnement de
  développement. Il faut faire un premier essai avec un brouillon de 4 s.
- **Les 8 plans d'action sont simplifiés.** Les originaux s'appuient sur des animations capturées (coups, roulades,
  chutes) et sur de vraies trajectoires de films. Ici, les capsules se déplacent, s'accroupissent et tombent, et
  le texte porte l'action.
- **Plusieurs modèles de l'original ne sont pas repris** : ceux qui demandent des décors très spécifiques ou des
  données de films (un intérieur d'appartement, une galerie, une partie des scènes et des histoires). Les
  trajectoires « réelles » de films sont remplacées par des mouvements équivalents.
- **Le fisheye n'est pas rendu dans la vidéo de référence** : Workbench ne sait pas le faire. Le prompt le décrit
  quand même.
- **Les plans fixes de la famille ANG** sont des études d'angle. D'après l'auteur original, des brouillons fixes
  sont revenus plus raides ; pour un rendu final, préférer un plan qui bouge.

## Développement

```bash
python tests/test_engine.py                                    # moteur + prompts, sans Blender
pip install bpy                                                # module Blender (5.2.x pour Python 3.13)
python tests/run_tests.py --render                             # construction, opérateurs, export
python tests/check_ui.py                                       # panneaux contre l'API UILayout
python build.py                                                # le .zip installable
```

Sous Linux sans écran, le rendu demande Mesa EGL (`libegl1 libegl-mesa0`) et `EGL_PLATFORM=surfaceless`.

Licence : GPL-3.0-or-later pour l'add-on. Le travail repris de Sirio Berati reste sous MIT, voir [NOTICE.md](NOTICE.md).
