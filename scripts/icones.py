#!/usr/bin/env python3
"""Contrôle, harmonise et exporte un jeu d'icônes SVG (grille 24 px par défaut).

  python icones.py dossier-icones/ -o kit-icones                       # contrôle + export
  python icones.py dossier-icones/ -o kit-icones --corriger --couleur "#2D3E76" --trait 2

Contrôles : viewBox carré et identique pour toutes, épaisseur de trait homogène, extrémités
arrondies cohérentes, couleur en currentColor (l'icône prend la couleur du texte), pas de <text>
ni d'image, dessin dans la zone utile (marge de 1 px sur 24).
Sorties : svg/ (icônes harmonisées), icones-sprite.svg (<symbol>), png/<taille>/, planche-icones.png,
exemple-utilisation.html, rapport.json.
Dépendances : pip install resvg-py pillow
"""
import argparse
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from kit_marque import police, rendre, viewbox  # noqa: E402


def analyser(nom, svg, taille, trait):
    al = []
    vb = viewbox(svg)
    if not vb:
        al.append("pas de viewBox")
    elif (vb[2], vb[3]) != (taille, taille):
        al.append(f"viewBox {vb[2]:g}×{vb[3]:g} au lieu de {taille}×{taille}")
    traits = {float(x) for x in re.findall(r'stroke-width\s*[:=]\s*["\']?([\d.]+)', svg)}
    if traits and traits != {float(trait)}:
        al.append(f"épaisseurs de trait {sorted(traits)} au lieu de {trait}")
    caps = set(re.findall(r'stroke-linecap\s*[:=]\s*["\']?(\w+)', svg))
    if len(caps) > 1:
        al.append(f"extrémités de trait mélangées : {sorted(caps)}")
    couleurs = set(re.findall(r'(?:fill|stroke)\s*[:=]\s*["\']?(#[0-9a-fA-F]{3,8}|rgb\([^)]*\))', svg))
    if couleurs:
        al.append(f"couleurs codées en dur {sorted(couleurs)} — utiliser currentColor")
    if "<text" in svg:
        al.append("contient du texte — à vectoriser ou supprimer")
    if "<image" in svg:
        al.append("contient une image matricielle")
    if "transform=" in svg:
        al.append("contient des transformations — à aplatir si possible (édition plus simple)")
    return al


def corriger(svg, taille, trait):
    svg = re.sub(r'(fill|stroke)\s*=\s*["\'](#[0-9a-fA-F]{3,8}|rgb\([^)]*\)|black|#000)["\']', r'\1="currentColor"', svg)
    svg = re.sub(r'((?:fill|stroke)\s*:\s*)(#[0-9a-fA-F]{3,8}|rgb\([^)]*\)|black)', r'\1currentColor', svg)
    svg = re.sub(r'stroke-width\s*=\s*["\'][\d.]+["\']', f'stroke-width="{trait}"', svg)
    racine = re.search(r"<svg\b[^>]*>", svg).group(0)
    nouvelle = racine
    for attr, val in (("xmlns", "http://www.w3.org/2000/svg"), ("viewBox", f"0 0 {taille} {taille}"),
                      ("width", str(taille)), ("height", str(taille))):
        if f"{attr}=" not in nouvelle:
            nouvelle = nouvelle.replace("<svg", f'<svg {attr}="{val}"', 1)
    if "stroke=" in svg and "fill=" not in nouvelle:
        nouvelle = nouvelle.replace("<svg", '<svg fill="none"', 1)
    if "stroke=" in svg:
        for attr, val in (("stroke-linecap", "round"), ("stroke-linejoin", "round")):
            if f"{attr}=" not in svg:
                nouvelle = nouvelle.replace("<svg", f'<svg {attr}="{val}"', 1)
    return svg.replace(racine, nouvelle, 1)


def zone_utile(svg, taille):
    """Vérifie que le dessin respecte une marge de ~1/24 sur chaque bord."""
    im = rendre(svg.replace("currentColor", "#000000"), largeur=taille * 8)
    b = im.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox()
    if not b:
        return ["icône vide"]
    marge = 8 * taille / 24 * 0.9
    w = taille * 8
    if b[0] < marge or b[1] < marge or b[2] > w - marge or b[3] > w - marge:
        return ["le dessin déborde de la zone utile (garder ~1 px de marge sur 24)"]
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dossier")
    ap.add_argument("-o", "--sortie", default="kit-icones")
    ap.add_argument("--taille", type=int, default=24)
    ap.add_argument("--trait", type=float, default=2)
    ap.add_argument("--couleur", default="#1F2937")
    ap.add_argument("--corriger", action="store_true", help="écrit des versions harmonisées (currentColor, trait, viewBox)")
    a = ap.parse_args()
    src = sorted(Path(a.dossier).glob("*.svg"))
    if not src:
        sys.exit("Aucun .svg dans " + a.dossier)
    out = Path(a.sortie)
    (out / "svg").mkdir(parents=True, exist_ok=True)
    rapport, icones = {}, {}
    for f in src:
        svg = f.read_text(encoding="utf-8")
        if a.corriger:
            svg = corriger(svg, a.taille, a.trait)
        al = analyser(f.stem, svg, a.taille, a.trait) + zone_utile(svg, a.taille)
        rapport[f.stem] = al
        icones[f.stem] = svg
        (out / "svg" / f.name).write_text(svg, encoding="utf-8")
    # sprite
    symboles = []
    for nom, svg in icones.items():
        vb = viewbox(svg) or [0, 0, a.taille, a.taille]
        attrs = " ".join(f'{k}="{v}"' for k, v in re.findall(r'\s(fill|stroke|stroke-width|stroke-linecap|stroke-linejoin)="([^"]*)"',
                                                             re.search(r"<svg\b[^>]*>", svg).group(0)))
        corps = re.sub(r"^.*?<svg[^>]*>|</svg>\s*$", "", svg, flags=re.S).strip()
        symboles.append(f'  <symbol id="{nom}" viewBox="{" ".join(f"{v:g}" for v in vb)}" {attrs}>{corps}</symbol>')
    (out / "icones-sprite.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" style="display:none">\n' + "\n".join(symboles) + "\n</svg>\n", encoding="utf-8")
    # PNG
    for t in (24, 48, 96):
        (out / "png" / str(t)).mkdir(parents=True, exist_ok=True)
        for nom, svg in icones.items():
            rendre(svg.replace("currentColor", a.couleur), largeur=t).save(out / "png" / str(t) / f"{nom}.png")
    # planche : 24 px réel, 48 px, sur clair et sombre
    n = len(icones)
    cols = min(8, n)
    rangs = (n + cols - 1) // cols
    cw, ch = 170, 150
    pl = Image.new("RGB", (cols * cw * 2 + 60, rangs * ch + 90), "#FFFFFF")
    d = ImageDraw.Draw(pl)
    d.rectangle((cols * cw + 30, 0, pl.width, pl.height), fill="#16181D")
    d.text((20, 20), "Icônes sur fond clair", fill="#111111", font=police(20, True))
    d.text((cols * cw + 50, 20), "Sur fond sombre", fill="#EEEEEE", font=police(20, True))
    for i, (nom, svg) in enumerate(icones.items()):
        for k, (coul, txt, x0) in enumerate(((a.couleur, "#555555", 20), ("#F3F4F6", "#AAAAAA", cols * cw + 50))):
            x = x0 + (i % cols) * cw
            y = 70 + (i // cols) * ch
            pl.paste(rendre(svg.replace("currentColor", coul), largeur=48), (x + 10, y), rendre(svg.replace("currentColor", coul), largeur=48))
            pl.paste(rendre(svg.replace("currentColor", coul), largeur=24), (x + 80, y + 12), rendre(svg.replace("currentColor", coul), largeur=24))
            d.text((x + 10, y + 62), nom[:18], fill=txt, font=police(14))
            if rapport[nom] and k == 0:
                d.ellipse((x + 130, y, x + 142, y + 12), fill="#E85D04")
    pl.save(out / "planche-icones.png")
    exemple = ['<!-- 1. Copier icones-sprite.svg à côté de la page. 2. Utiliser : -->',
               '<style>.icone{width:24px;height:24px;color:#1F2937;vertical-align:middle}</style>']
    exemple += [f'<svg class="icone" aria-hidden="true"><use href="icones-sprite.svg#{nom}"></use></svg> {nom}<br>' for nom in icones]
    (out / "exemple-utilisation.html").write_text("\n".join(exemple), encoding="utf-8")
    (out / "rapport.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"icones": n, "avec_alertes": {k: v for k, v in rapport.items() if v}, "planche": str(out / "planche-icones.png")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
