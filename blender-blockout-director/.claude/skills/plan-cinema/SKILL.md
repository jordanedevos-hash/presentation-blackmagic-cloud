---
name: plan-cinema
description: Concevoir des plans de cinéma avec des mouvements de caméra spectaculaires (orbite, dolly zoom, drone, FPV, bullet time, plan-séquence…) et préparer la vidéo IA. Construit la scène dans Blender avec des capsules rayées, rend la vidéo de référence de mouvement, écrit le prompt Seedance 2.5 en 6 blocs et, seulement si l'utilisateur le demande, l'envoie à Tein. À utiliser dès que l'utilisateur parle de plan, de mouvement de caméra, de previs, de blockout, de storyboard animé, de Seedance ou de vidéo IA à partir d'une scène 3D.
---

# Plans cinéma (Blockout Director)

Racine de l'outil, notée `$BD` ci-dessous : `__BD_PATH__`
(si ce texte n'a pas été remplacé par le script d'installation, c'est le dossier qui contient `.claude/skills/plan-cinema`).
Ligne de commande : `$BD/scripts/bd` (elle trouve Blender toute seule ; sinon `BLENDER=/chemin/vers/blender`).
Réponds à l'utilisateur dans sa langue (français par défaut). Le prompt Seedance, lui, est en anglais.

## Ce que fait l'outil

- **108 modèles de plans** éprouvés : `bd templates` (familles CAM, ANG, ACT, OBJ, ONE) et `bd show ID`.
- **Plans sur mesure** en JSON (format complet : `$BD/docs/SPEC.md`, exemple : `$BD/examples/rooftop_decision.json`).
  Une vingtaine de rigs : orbit, crane, dolly, dolly_zoom, follow, track_side, ots, whip, chase, fpv, dive,
  snorricam, pov, spline, truck, zoom, tilt_reveal, plus `chain` pour enchaîner plusieurs mouvements en un seul plan,
  `shake` (épaule) et `roll` (débullé, tonneau).
- **`bd build SPEC --out DIR`** : construit la scène Blender et écrit `scene.blend`, `reference.mp4` (la vidéo de
  référence de mouvement), `first_frame.png`, `last_frame.png`, `contact_sheet.png`, `prompt.txt`, `camera.json`,
  `report.json`.
- **`bd prompt SPEC`** : le prompt en 6 blocs + le contrôle qualité.
- **`bd tein-send DIR --yes`** : envoi à Seedance 2.5 via Tein (payant).

## Méthode

1. **Comprendre le plan** : le moment de l'histoire, qui, où, l'émotion, la durée (4 à 30 s), le format
   (21:9, 16:9, 9:16…). Ne pose qu'une ou deux questions si c'est vraiment flou ; sinon propose.
2. **Choisir le mouvement** : cherche d'abord un modèle dont le « ce que ça raconte » colle à l'intention
   (`bd templates`, `bd show`). Pour un plan plus fou, écris un spec sur mesure : enchaîne des rigs avec `chain`
   (ex. piqué de drone → suivi → orbite basse qui monte), joue sur la focale, la hauteur, la vitesse.
   Règles de mise en scène (issues des tests de l'auteur original sur Seedance) :
   - la caméra bouge dans chaque plan envoyé (les plans fixes ont donné des corps raides) ;
   - chaque mouvement ou effet dure au moins 2 secondes ; mouvements lents, adoucis, qui commencent tôt ;
   - un seul mouvement nommé par plan (ou un `chain` pensé comme un plan-séquence) ;
   - garder dans le cadre l'objet important de l'histoire ;
   - pour une coupe entre deux plans, faire coïncider la pose de caméra au raccord.
3. **Écrire le spec** dans un dossier de projet, par ex. `shots/<nom>/spec.json`, avec le bloc `prompt`
   (en anglais) : lieu réel (matières, couleurs, lumière, usure), personnages (description, tenue), jeu
   (un motif et un changement, sans minutage ni mots de caméra), son, ambiance.
4. **Construire et regarder** : `bd build shots/<nom>/spec.json --out shots/<nom>` (ajoute `--percent 50` pour
   aller vite), puis **lis `contact_sheet.png`** (et au besoin `frames/`) pour vérifier le cadrage : le sujet
   est-il bien cadré, la caméra traverse-t-elle un mur, le mouvement raconte-t-il ce qu'on veut ? Corrige le spec
   et reconstruis tant que ce n'est pas bon. Ne dis jamais qu'un plan est bon sans avoir regardé les images.
5. **Montrer** : la planche, le résumé du mouvement, le prompt et le résultat du contrôle qualité
   (`report.json` → `prompt_issues` doit être vide). Dis où sont `scene.blend` et `reference.mp4`.
6. **Envoyer à Seedance — seulement si l'utilisateur le demande explicitement** :
   - il faut la variable d'environnement `TEIN_API_KEY` (clé créée sur tein.ai > Dashboard > API keys) ;
     ne demande jamais la clé dans le chat ;
   - lance d'abord `bd tein-send DIR` **sans** `--yes` : ça affiche les secondes facturées sans rien envoyer ;
     donne le prix (via `bd tein-price` si l'API répond) et attends le feu vert ;
   - toujours en brouillon (480p) d'abord ; une image de visage seulement d'une personne qui a donné son accord
     (`--image visage.jpg`, et `face_image: true` dans le spec) ;
   - puis `bd tein-status DIR --wait` et `bd tein-download DIR` ; la version finale (`bd tein-finalize DIR --yes`)
     coûte environ 5,5 fois le brouillon et refait la prise : seulement sur demande ;
   - n'envoie jamais plus que ce qui a été demandé (un job en file ne s'annule pas toujours), par lots de 4 au plus.

## Le prompt (ce qui marche, d'après les tests de l'auteur original)

- La vidéo de capsules décide de la caméra, du cadrage, du rythme et de la place des personnes ; le texte décide
  de tout le reste. Les phrases verrouillées (« rebuild every wall », « No cone, sphere, plain box »,
  « only a label », « Never show a capsule ») ne se reformulent pas.
- Décrire chaque élément du décor comme un objet réel avec matière et couleur ; un lieu sale et réel, rien de lisse.
- À éviter : « still », « motionless », « frozen » (la personne devient une statue), « tripod » (il est dessiné),
  les parenthèses (réservées à la musique), durée, format ou résolution dans le texte (ce sont des réglages),
  noms de films ou de franchises (filtre copyright), mots à risque (gun, blood, kill…).
- Changer une seule chose à la fois entre deux essais ; réutiliser mot pour mot un prompt qui a marché.

## Dans Blender (pour l'utilisateur)

Installer `dist/blockout_director-*.zip` (glisser dans Blender, ou Préférences > Get Extensions > Install from Disk),
puis vue 3D > N > onglet **Blockout** : choisir un modèle, « Créer ce plan », ou « Ouvrir un projet JSON » pour
ouvrir un spec écrit par Claude Code, puis « Exporter la référence » et, s'il le veut, « Envoyer à Seedance ».
