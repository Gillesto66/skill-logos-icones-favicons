#!/usr/bin/env python3
"""Convertit un texte en tracés SVG vectorisés (le logo ne dépend plus d'aucune police installée).

  python texte_en_chemin.py "AGC SPACE" --google "Space Grotesk" --graisse 700 -o nom.svg
  python texte_en_chemin.py "Mama Bissap" --police MaPolice.ttf --taille 120 --espacement 0.04 --couleur "#2D3E76"
  python texte_en_chemin.py "AGC" --google Montserrat --graisse 800 --fragment     # juste <path d="…"/> sur la sortie

--espacement : approche (tracking) en fraction de la taille (0.05 = +5 %).
--google     : télécharge la police depuis le dépôt public github.com/google/fonts (licences OFL/Apache,
               utilisables pour un logo) et la garde dans ./polices/.
Dépendance : pip install fonttools
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

try:
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
except ImportError:
    sys.exit("fontTools manquant : pip install fonttools")

STYLES = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium",
          600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
AXES = ["[wght]", "[opsz,wght]", "[wdth,wght]", "[ital,wght]", "[GRAD,opsz,wght]", "[slnt,wght]"]


def telecharger_google(famille, graisse, dossier):
    """Cherche la police dans github.com/google/fonts (API puis noms de fichiers probables)."""
    dossier.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]", "", famille.lower())
    base = famille.replace(" ", "")
    for d in ("ofl", "apache", "ufl"):
        try:   # 1. liste officielle du dossier
            with urllib.request.urlopen(f"https://api.github.com/repos/google/fonts/contents/{d}/{slug}", timeout=15) as r:
                fichiers = [f["name"] for f in json.load(r) if f["name"].endswith(".ttf")]
            if fichiers:
                variable = [f for f in fichiers if "[" in f and "Italic" not in f]
                statique = [f for f in fichiers if f.endswith(f"-{STYLES.get(graisse, 'Regular')}.ttf")]
                nom = (variable or statique or fichiers)[0]
                return _recuperer(f"https://raw.githubusercontent.com/google/fonts/main/{d}/{slug}/{nom}", dossier / nom)
        except Exception:
            pass
        # 2. noms probables (si l'API est inaccessible)
        for nom in [base + a + ".ttf" for a in AXES] + [f"{base}-{STYLES.get(graisse, 'Regular')}.ttf", f"{base}-Regular.ttf"]:
            url = f"https://raw.githubusercontent.com/google/fonts/main/{d}/{slug}/{urllib.request.quote(nom)}"
            try:
                return _recuperer(url, dossier / nom)
            except Exception:
                continue
    sys.exit(f"Police « {famille} » introuvable sur github.com/google/fonts : téléchargez le .ttf "
             f"(fonts.google.com) et utilisez --police chemin.ttf")


def _recuperer(url, cible):
    if cible.exists() and cible.stat().st_size > 1000:
        return cible
    with urllib.request.urlopen(url, timeout=30) as r:
        data = r.read()
    if len(data) < 1000:
        raise ValueError("fichier vide")
    cible.write_bytes(data)
    return cible


def vectoriser(texte, police, taille=100.0, espacement=0.0, graisse=None, largeur_axe=None):
    font = TTFont(str(police))
    lieu = {}
    if "fvar" in font:
        axes = {a.axisTag: a for a in font["fvar"].axes}
        if graisse and "wght" in axes:
            lieu["wght"] = max(axes["wght"].minValue, min(axes["wght"].maxValue, graisse))
        if largeur_axe and "wdth" in axes:
            lieu["wdth"] = largeur_axe
    gs = font.getGlyphSet(location=lieu or None)
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    k = taille / upm
    asc = font["hhea"].ascent
    kern = {}
    if "kern" in font:
        for t in font["kern"].kernTables:
            kern.update(getattr(t, "kernTable", {}))
    svg_pen = SVGPathPen(gs)
    bornes = BoundsPen(gs)
    x = 0.0
    manquants = []
    precedent = None
    for car in texte:
        nom = cmap.get(ord(car))
        if nom is None:
            manquants.append(car)
            nom = ".notdef"
        if precedent and (precedent, nom) in kern:
            x += kern[(precedent, nom)] * k
        g = gs[nom]
        transf = (k, 0, 0, -k, x, asc * k)
        g.draw(TransformPen(svg_pen, transf))
        g.draw(TransformPen(bornes, transf))
        x += g.width * k + espacement * taille
        precedent = nom
    d = svg_pen.getCommands()
    b = bornes.bounds or (0, 0, x, taille)
    return {"d": d, "bbox": [round(v, 2) for v in b], "avance": round(x, 2), "manquants": manquants,
            "police": font["name"].getDebugName(16) or font["name"].getDebugName(1) or Path(police).stem, "lieu": lieu}


def main():
    ap = argparse.ArgumentParser(description="Texte -> tracés SVG")
    ap.add_argument("texte")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--police", help="fichier .ttf / .otf")
    src.add_argument("--google", help="nom de famille Google Fonts, ex. \"Space Grotesk\"")
    ap.add_argument("--graisse", type=int, default=700, help="100 à 900 (polices variables ou fichiers statiques)")
    ap.add_argument("--taille", type=float, default=100)
    ap.add_argument("--espacement", type=float, default=0.0)
    ap.add_argument("--couleur", default="#000000")
    ap.add_argument("--marge", type=float, default=0.0, help="marge autour du texte, en unités SVG")
    ap.add_argument("--fragment", action="store_true", help="affiche seulement l'élément <path>")
    ap.add_argument("-o", "--sortie")
    a = ap.parse_args()
    police = Path(a.police) if a.police else telecharger_google(a.google, a.graisse, Path("polices"))
    r = vectoriser(a.texte, police, a.taille, a.espacement, a.graisse)
    x0, y0, x1, y1 = r["bbox"]
    m = a.marge
    chemin = f'<path d="{r["d"]}" fill="{a.couleur}"/>'
    if a.fragment:
        print(chemin)
    else:
        vb = f"{x0 - m:.2f} {y0 - m:.2f} {x1 - x0 + 2 * m:.2f} {y1 - y0 + 2 * m:.2f}"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{x1 - x0 + 2 * m:.0f}" height="{y1 - y0 + 2 * m:.0f}">\n'
               f'  <title>{a.texte}</title>\n  {chemin}\n</svg>\n')
        if a.sortie:
            Path(a.sortie).write_text(svg, encoding="utf-8")
        else:
            print(svg)
    info = {"police": r["police"], "fichier_police": str(police), "lieu": r["lieu"], "bbox": r["bbox"],
            "largeur": round(x1 - x0, 2), "hauteur": round(y1 - y0, 2), "sortie": a.sortie}
    if r["manquants"]:
        info["caracteres_absents"] = "".join(r["manquants"])
    print(json.dumps(info, ensure_ascii=False), file=sys.stderr)


if __name__ == "__main__":
    main()
