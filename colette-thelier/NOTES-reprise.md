# Site Colette Thélier — note de reprise

> À lire en premier pour reprendre le projet (notamment sur Claude Code desktop).

## Le projet en une phrase
Créer le site + la stratégie de lancement de carrière de **Colette Thélier**, artiste **peintre figuratif symboliste** (portraits à l'huile, costumes Renaissance, papillons/dentelles, tons bijou sur fonds sombres), basée à **Bidart (Pays Basque)**. Elle peint depuis longtemps mais ne vend presque pas.

## Objectifs
- **Vendre les originaux** (priorité n°1), puis tirages limités, puis commandes de portraits.
- Vitrine + crédibilité (CV, expos, presse) + être contactée.
- **Marketing + SEO** sérieux pour lancer sa visibilité (voir `reperage-et-strategie.md`).

## Décision de direction artistique (IMPORTANT)
Après plusieurs essais, la direction validée par le client est **« Clair-obscur »** :
- Inspirée de **The Three Graces** — réf donnée par le client : https://github.com/shaqdeff/The-Three-Graces (démo : https://three-graces.netlify.app/).
- Principe : **noir absolu**, chaque toile **flotte dans le vide, éclairée comme au musée** ; un **projecteur suit le curseur** et révèle la toile dans l'ombre ; **typographie qui chuchote** (graisses fines, fort interlettrage, gris discrets) ; **aucun or, aucun effet tape-à-l'œil** — la retenue fait le luxe.
- Fichier de référence : `prototypes/prototype-2-clair-obscur.html` ← **c'est la base à poursuivre.**
- ❌ Abandonné : `prototype-1-galerie-nocturne.html` (jugé « cheap / déjà-vu » : noir+or+serif italique, bandeau défilant, gros chiffres — à NE PAS reprendre).

⚠️ Le projecteur (spotlight) ne fonctionne que dans un **navigateur desktop avec une souris** (désactivé sur tactile, invisible sur capture figée). Ouvrir le `.html` et bouger la souris.

## État des fichiers
```
colette-thelier/
├─ NOTES-reprise.md            ← ce fichier
├─ reperage-et-strategie.md    ← rapport complet (sites de réf, plateformes, SEO, plan marketing 90j/12 mois, checklist)
├─ prototypes/
│  ├─ prototype-2-clair-obscur.html      ← DIRECTION RETENUE (auto-suffisant, images intégrées)
│  └─ prototype-1-galerie-nocturne.html  ← abandonné
├─ apercu/                     ← screenshots de la direction retenue
└─ src/                        ← templates + scripts de build/rendu
   ├─ template2.html  (source HTML/CSS/JS du prototype 2)
   ├─ build2.js       (optimise les images via sharp + injecte en base64 → index2.html)
   └─ shoot2.js       (rend des screenshots via Playwright/Chromium)
```

## ⚠️ Placeholders à remplacer par les VRAIES données
Le client a **déjà toutes les photos + infos**. À intégrer :
- **Titres réels** des œuvres (actuels = inventés : « La Couvée », « L'Ascension », « Le Labyrinthe »).
- **Dimensions, année, technique, prix, statut** (dispo/vendu) réels par toile.
- **Bio / artist statement / citation** réels (placeholders actuels).
- **Vraies photos HD** de toutes les œuvres + photos de détail (pour le zoom).
- Coordonnées réelles (email, Instagram, tél).
- Le domaine visé : idéalement `colettethelier.com` / `.fr`.

## Comment reprendre / rebuild
Les prototypes `.html` sont **auto-suffisants** (images encodées dedans) → s'ouvrent directement dans un navigateur, sans serveur.

Pour régénérer avec de nouvelles images :
1. Mettre les photos des toiles dans un dossier local et adapter les chemins `SRC` en haut de `src/build2.js` (ils pointaient vers les uploads du conteneur, désormais disparus).
2. `npm i sharp playwright-core` (Node ≥ 18).
3. `node build2.js` → régénère `index2.html`. `node shoot2.js` → screenshots.

## Prochaines étapes proposées
1. **Intégrer les vraies infos/photos** dans le prototype « Clair-obscur ».
2. **Maquetter la page d'une œuvre** (grande image + zoom détail + histoire + bouton acquérir) — c'est *la* page qui vend les originaux.
3. Pages : Atelier (bio/portrait), Expositions/Presse (CV), Contact.
4. Trancher l'hébergement : **Squarespace** (autonomie de mise à jour mais animations limitées) **vs sur-mesure** (reproduit exactement ce prototype, mais maintenance à assurer). Cf. `reperage-et-strategie.md`.
5. Lancer le volet **SEO local Bidart/Pays Basque** + fiche Google Business + relance Instagram.

## Contexte client utile
- Localisation : **Bidart (Pays Basque)** → SEO local à fort ROI ; galeries figuratives repérées : L'Œil du Prince (Biarritz), Galerie Catherine Frédéric Portal (St-Jean-de-Luz).
- Instagram : **compte existant** à relancer (pas de zéro).
- Le client est exigeant sur le design : veut quelque chose de **novateur, immersif, qui n'a pas l'air amateur**. Référence = registre épuré/cinématographique « Three Graces ».
