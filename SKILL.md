---
name: logos-icones-favicons
description: Crée des logos, des jeux d'icônes et des favicons originaux en SVG vectoriel à partir d'une charte graphique et/ou d'une description (nom, activité, public, valeurs, couleurs, polices). Propose plusieurs pistes, construit le logo sur une grille, vectorise le texte, décline les versions (couleur, blanc, noir, symbole seul) et génère le kit complet (PNG HD, favicon.ico/svg, icônes Apple et Android, manifest web, visuels réseaux sociaux) avec une planche de contrôle et des vérifications de lisibilité et de contraste.
when_to_use: Déclencheurs typiques — créer un logo, refaire ou moderniser un logo, logotype, monogramme, emblème, identité visuelle, charte graphique, icône d'application, jeu d'icônes, pictogrammes, favicon, icône de site, apple-touch-icon, manifest, avatar de page Facebook, déclinaisons du logo
---

# Logos, icônes et favicons

Un bon logo est **simple, mémorisable, lisible en 16 px comme sur une enseigne, beau en noir et blanc, et propre à la marque**. On travaille en SVG vectoriel du début à la fin. Le PNG ne sert qu'à l'export.

## 0. Outils (une fois)
`pip install resvg-py pillow fonttools`. Les scripts sont dans `scripts/` (dossier de ce skill) :
- `texte_en_chemin.py` : vectorise un texte avec une police (fichier `.ttf` ou téléchargement depuis Google Fonts) ;
- `kit_marque.py` : génère tout le kit, une planche de contrôle et un rapport d'alertes ;
- `icones.py` : contrôle, harmonise et exporte un jeu d'icônes (sprite SVG, PNG, planche).

Le dossier `exemples/` contient un logo complet fictif (« Mama Bissap » : `logo.svg`, `symbole.svg`, `favicon.svg`) et 7 icônes conformes : s'en servir comme modèles de structure SVG, pas comme dessins à réutiliser.

## 1. Le brief
Tirer de la charte et/ou de la description, sinon demander (3 questions maximum, puis proposer des hypothèses) :
- **Nom exact** (orthographe, majuscules, accents) et éventuel slogan.
- **Activité, public, lieu**, et 3 adjectifs de personnalité (ex. « chaleureux, naturel, fiable »).
- **Couleurs et polices imposées** (charte) ; sinon les choisir (section 4).
- **Usages** : site, réseaux sociaux, enseigne, impression, broderie, gravure, application. Ils fixent le niveau de détail autorisé.
- **Ce qu'il faut éviter** : couleurs des concurrents, symboles déjà vus dans le secteur, ancien logo.

Écrire ce brief en 6 à 8 lignes et le garder sous les yeux.

## 2. Trois pistes vraiment différentes
Proposer **3 pistes** de familles différentes, chacune avec une phrase d'intention :
1. **Logotype** : le nom seul, travaillé typographiquement (ligature, lettre modifiée, espace négatif) ;
2. **Monogramme / lettre** : initiales construites géométriquement ;
3. **Symbole + nom** : un pictogramme qui évoque l'activité ou la valeur, par une idée et non par une illustration littérale.

Pour chaque piste : écrire le SVG, le rendre en PNG, puis montrer les 3 côte à côte (en grand, et en 32 px). Laisser l'utilisateur choisir ou combiner avant d'affiner. Si l'utilisateur veut une seule proposition, choisir la piste la plus adaptée aux usages.

## 3. Construire le SVG proprement
- `viewBox` avec une petite marge (2 à 5 % autour du dessin) ; coordonnées sur une grille (multiples de 2, 4 ou 8) ; formes géométriques simples (cercles, rectangles arrondis, arcs) plutôt que des tracés à main levée.
- **Corrections optiques** : un cercle doit être environ 5 % plus grand qu'un carré pour paraître de même taille ; les pointes dépassent légèrement la ligne de base ; les épaisseurs horizontales sont un peu plus fines que les verticales.
- 1 à 3 couleurs à plat. Pas d'ombre, de flou ni de filtre dans la version maîtresse. Un dégradé n'est permis qu'en variante, jamais seul.
- **Le texte est toujours vectorisé** :
  `python scripts/texte_en_chemin.py "Mama Bissap" --google "Space Grotesk" --graisse 700 --fragment --couleur "#7A1E3A"` donne un `<path>` à placer avec `<g transform="translate(x y)">`. Ajuster l'approche avec `--espacement` (0,02 à 0,15 pour des capitales). Le JSON affiché sur la sortie d'erreur donne la boîte englobante pour aligner.
- Ajouter `<title>Nom de la marque</title>` (accessibilité). Pas d'`id` en double, pas de `transform` imbriqués inutiles, pas d'image matricielle incorporée.
- Déclinaisons à prévoir : **horizontale** (symbole à gauche), **verticale / empilée**, **symbole seul** (carré), et **favicon simplifié** (formes épaissies, détails supprimés, jamais de texte sauf une initiale).

## 4. Couleurs et polices
- Palette : 1 couleur principale, 1 d'accent, 1 neutre foncée. Vérifier le contraste (la planche l'affiche) : **4,5:1** minimum pour du texte, **3:1** pour des formes. Une couleur claire (jaune, orange vif) ne porte jamais le texte sur fond blanc.
- Polices : uniquement sous licence libre pour un logo (Google Fonts, OFL ou Apache). Ne pas utiliser une police commerciale sans licence confirmée par l'utilisateur. Au plus 2 familles ; caractère adapté à la personnalité (géométrique : moderne ; humaniste : chaleureux ; serif : institutionnel ; display : à réserver au logotype).

## 5. Générer le kit
```
python scripts/kit_marque.py --logo logo.svg --symbole symbole.svg --favicon favicon.svg \
       --nom "Mama Bissap" --nom-court "Bissap" --couleur "#7A1E3A" --fond "#FFF8F0" -o kit-mama-bissap
```
Ajouter `--tuile "#7A1E3A"` si le symbole se perd sur un onglet sombre (le rapport le signale), et `--logo-clair` si la version blanche automatique ne convient pas (logo avec plusieurs couleurs qui doivent rester distinctes).

Contenu : `logo/` (SVG et PNG 2000/600 px : couleur, blanc, noir, symbole), `favicon/` (`favicon.ico` 16/32/48, `favicon.svg`, `apple-touch-icon.png` 180, `android-chrome` 192/512, `maskable-512x512.png`, `site.webmanifest`, `a-coller-dans-head.html`), `reseaux/` (avatar 400, image de partage 1200×630, bannière 1500×500), `planche-controle.png`, `rapport.json`.

## 6. Jeu d'icônes
Règles : grille 24×24, zone utile 20×20 (1 px de marge minimum), trait de 2 px, extrémités et angles arrondis, `currentColor` (l'icône prend la couleur du texte), même poids visuel pour toutes, un seul style (contour **ou** plein, jamais mélangés), métaphores évidentes (maison = accueil, loupe = recherche). Dessiner chaque icône dans un fichier `nom.svg`, puis :
```
python scripts/icones.py dossier-icones -o kit-icones --corriger --couleur "#7A1E3A"
```
Le script harmonise (`--corriger`), signale les écarts (épaisseur, couleurs en dur, débordements), et produit `icones-sprite.svg`, des PNG en 24/48/96 px, `planche-icones.png` et un exemple d'intégration HTML.

## 7. Vérifier avant de livrer (obligatoire)
Regarder `planche-controle.png` (outil Read) et traiter chaque alerte du rapport :
- [ ] lisible et reconnaissable en **16 px** (sinon simplifier le favicon) ;
- [ ] fonctionne en **noir seul** et en **blanc sur fond sombre** ;
- [ ] rien de coupé (alerte « touche le bord »), aucun texte non vectorisé ;
- [ ] contrastes conformes ; le favicon reste visible sur un onglet clair **et** sombre ;
- [ ] équilibre optique : centré visuellement, pas seulement mathématiquement ;
- [ ] **originalité** : ne ressemble pas au logo d'une marque connue du même secteur.

## 8. Livrer
Le dossier du kit (zippé), une phrase par piste ou par choix de conception, la palette (codes hex) et les polices (avec leur licence), et le code `a-coller-dans-head.html` pour le site. Rappeler que l'**enregistrement de la marque** se vérifie auprès de l'office compétent (OAPI pour l'Afrique francophone, INPI en France, OMPI pour l'international) : une recherche d'antériorité n'est pas faite par ce skill.

## Limites et éthique
- Ne jamais reproduire ni imiter le logo, la mascotte ou le personnage d'une autre marque, même « en s'inspirant ». En cas de demande de ce type, proposer une création originale.
- Une image de référence fournie par l'utilisateur sert à comprendre un style, pas à être recopiée.
- **Sans les scripts** : écrire les SVG à la main avec les mêmes règles, les rendre en PNG avec ce qui est disponible (resvg, cairosvg, navigateur), produire `favicon.ico` avec Pillow (`img.save("favicon.ico", sizes=[(16,16),(32,32),(48,48)])`), et vérifier visuellement à 16 px.
