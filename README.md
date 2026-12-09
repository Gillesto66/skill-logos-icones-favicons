# Logos, icônes et favicons — skill pour Claude Code

> Des logos originaux en SVG construits sur une grille, leurs déclinaisons et le kit complet (favicons, icônes d'application, visuels réseaux sociaux), contrôlés en 16 px.

Crée des logos, des jeux d'icônes et des favicons originaux en SVG vectoriel à partir d'une charte graphique et/ou d'une description (nom, activité, public, valeurs, couleurs, polices). Propose plusieurs pistes, construit le logo sur une grille, vectorise le texte, décline les versions (couleur, blanc, noir, symbole seul) et génère le kit complet (PNG HD, favicon.ico/svg, icônes Apple et Android, manifest web, visuels réseaux sociaux) avec une planche de contrôle et des vérifications de lisibilité et de contraste.

Une skill est un dossier avec un fichier `SKILL.md` que Claude Code charge tout seul quand votre demande correspond à sa description (ou quand vous tapez `/logos-icones-favicons`). Celle-ci fait partie des skills que j'utilise tous les jours ; elles sont présentées dans mon manuel gratuit **« Claude Code, l'atelier bien réglé »**, dans la [Bibliothèque de mon portfolio](https://gillesportefolio.vercel.app/bibliotheques).

## Installer

Le dossier de la skill doit s'appeler `logos-icones-favicons` :

```powershell
# Windows (PowerShell)
git clone https://github.com/Gillesto66/skill-logos-icones-favicons "$env:USERPROFILE\.claude\skills\logos-icones-favicons"
```

```bash
# macOS / Linux
git clone https://github.com/Gillesto66/skill-logos-icones-favicons ~/.claude/skills/logos-icones-favicons
```

Dans une session déjà ouverte, tapez `/reload-skills` ; sinon redémarrez Claude Code. `/skills` doit maintenant lister `logos-icones-favicons`.

Pour un seul projet, clonez-la plutôt dans `.claude/skills/logos-icones-favicons` à la racine du projet (et versionnez-la avec lui).

## Dépendances

`pip install resvg-py pillow fonttools`

## Exemple de demande

```
Crée le logo de « Mama Bissap », jus naturels à Porto-Novo, couleurs bordeaux et crème, et génère le kit favicon.
```

## Contenu

```
  SKILL.md
  exemples/favicon.svg
  exemples/icones/accueil.svg
  exemples/icones/courriel.svg
  exemples/icones/lieu.svg
  exemples/icones/panier.svg
  exemples/icones/profil.svg
  exemples/icones/recherche.svg
  exemples/icones/telephone.svg
  exemples/logo.svg
  exemples/symbole.svg
  scripts/icones.py
  scripts/kit_marque.py
  scripts/texte_en_chemin.py
  README.md
  LICENSE
```

## Licence

MIT, © 2026 Gilles MEDENOU. Signalez un problème ou proposez une amélioration dans les *issues* du dépôt.
