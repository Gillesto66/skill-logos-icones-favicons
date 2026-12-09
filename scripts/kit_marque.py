#!/usr/bin/env python3
"""Génère le kit complet d'une marque à partir de ses SVG maîtres :
logos (couleur, blanc, noir, PNG HD), symbole, favicons (ICO, SVG, PNG), icônes d'application
(Apple, Android, maskable), images réseaux sociaux, manifest web, code HTML, planche de contrôle
et rapport de vérification (lisibilité en 16 px, contraste, texte non vectorisé…).

  python kit_marque.py --logo logo.svg --symbole symbole.svg --nom "Mama Bissap" \
         --couleur "#7A1E3A" --fond "#FFF8F0" -o kit-mama-bissap
  options : --favicon favicon.svg (version simplifiée pour 16 px)  --tuile "#7A1E3A" (symbole posé sur
            un carré arrondi coloré pour les favicons)  --logo-clair logo-blanc.svg  --nom-court "Bissap"

Dépendances : pip install resvg-py pillow   (secours : cairosvg, ou PyMuPDF avec rendu approximatif)
"""
import argparse
import io
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow manquant : pip install pillow")

SVGNS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVGNS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
MOTEUR = None


# --------------------------------------------------------------------------- rendu SVG -> PNG
def rendre(svg, largeur=None, hauteur=None):
    """svg : texte SVG. Retourne une image PIL RGBA à la taille demandée (proportions conservées)."""
    global MOTEUR
    try:
        import resvg_py
        opts = {"height": hauteur} if (hauteur and not largeur) else ({"width": largeur} if largeur else {})
        png = resvg_py.svg_to_bytes(svg_string=svg, **opts)
        MOTEUR = "resvg"
        im = Image.open(io.BytesIO(bytes(png))).convert("RGBA")
    except ImportError:
        try:
            import cairosvg
            png = cairosvg.svg2png(bytestring=svg.encode(), output_width=largeur, output_height=hauteur)
            MOTEUR = "cairosvg"
            im = Image.open(io.BytesIO(png)).convert("RGBA")
        except Exception:
            try:
                import pymupdf
            except ImportError:
                sys.exit("Aucun moteur de rendu SVG : pip install resvg-py")
            MOTEUR = "pymupdf (approximatif : dégradés et masques mal rendus — installer resvg-py)"
            doc = pymupdf.open(stream=svg.encode(), filetype="svg")
            r = doc[0].rect
            z = (largeur / r.width) if largeur else (hauteur / r.height)
            pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=True)
            im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
    if largeur and hauteur and im.size != (largeur, hauteur):
        im = contenir(im, largeur, hauteur)
    return im


def contenir(im, w, h, marge=0.0, fond=(0, 0, 0, 0)):
    """Place l'image au centre d'un canevas w×h, avec une marge (fraction de la taille)."""
    zone_w, zone_h = int(w * (1 - 2 * marge)), int(h * (1 - 2 * marge))
    k = min(zone_w / im.width, zone_h / im.height)
    im2 = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    can = Image.new("RGBA", (w, h), fond)
    can.alpha_composite(im2, ((w - im2.width) // 2, (h - im2.height) // 2))
    return can


def rendre_dans(svg, w, h, marge=0.0, fond=None):
    """Rend le SVG directement à la bonne taille (net), centré avec marge, sur un fond éventuel."""
    zone_w, zone_h = w * (1 - 2 * marge), h * (1 - 2 * marge)
    vb = viewbox(svg)
    ratio = vb[2] / vb[3] if vb else 1
    if zone_w / zone_h > ratio:
        im = rendre(svg, hauteur=max(1, round(zone_h)))
    else:
        im = rendre(svg, largeur=max(1, round(zone_w)))
    can = Image.new("RGBA", (w, h), hex_rgba(fond) if fond else (0, 0, 0, 0))
    can.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return can


# --------------------------------------------------------------------------- outils SVG / couleurs
def viewbox(svg):
    m = re.search(r'viewBox\s*=\s*["\']\s*([-\d.eE]+)[\s,]+([-\d.eE]+)[\s,]+([-\d.eE]+)[\s,]+([-\d.eE]+)', svg)
    return [float(x) for x in m.groups()] if m else None


def hex_rgba(h, a=255):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def luminance(c):
    r, g, b = [x / 255 for x in c[:3]]
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(c1, c2):
    l1, l2 = sorted((luminance(c1), luminance(c2)), reverse=True)
    return round((l1 + 0.05) / (l2 + 0.05), 2)


RE_COULEUR = re.compile(r'((?:fill|stroke|stop-color|color)\s*[:=]\s*["\']?)(#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|(?!none|currentColor|url|inherit|transparent)[a-zA-Z]+)')


def monochrome(svg, couleur):
    """Remplace toutes les couleurs (remplissages, contours, dégradés) par une seule."""
    svg = RE_COULEUR.sub(lambda m: m.group(1) + couleur, svg)
    svg = svg.replace("currentColor", couleur)
    if not re.search(r"<svg[^>]*\sfill=", svg):   # formes sans couleur explicite = noir par défaut
        svg = re.sub(r"<svg\b", f'<svg fill="{couleur}"', svg, count=1)
    return svg


def couleurs_du_svg(svg):
    return sorted({m.group(2).upper() for m in RE_COULEUR.finditer(svg) if m.group(2).startswith("#")})


def avec_tuile(svg_symbole, couleur_tuile, couleur_symbole="#FFFFFF", marge=0.18, rayon=0.22):
    """Pose le symbole (passé en couleur unie) sur un carré arrondi coloré : favicon lisible partout."""
    vb = viewbox(svg_symbole) or [0, 0, 100, 100]
    interieur = re.sub(r"^.*?<svg[^>]*>|</svg>\s*$", "", monochrome(svg_symbole, couleur_symbole), flags=re.S)
    cote = 100
    zone = cote * (1 - 2 * marge)
    k = min(zone / vb[2], zone / vb[3])
    tx = (cote - vb[2] * k) / 2 - vb[0] * k
    ty = (cote - vb[3] * k) / 2 - vb[1] * k
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cote} {cote}">'
            f'<rect width="{cote}" height="{cote}" rx="{cote * rayon}" fill="{couleur_tuile}"/>'
            f'<g transform="translate({tx:.3f} {ty:.3f}) scale({k:.5f})">{interieur}</g></svg>')


def verifier_svg(nom, svg):
    alertes = []
    if not viewbox(svg):
        alertes.append(f"{nom} : pas de viewBox (indispensable pour redimensionner)")
    if "<text" in svg:
        alertes.append(f"{nom} : contient du <text> — convertir en tracés avec texte_en_chemin.py (sinon la police change selon l'appareil)")
    if "<image" in svg:
        alertes.append(f"{nom} : contient une image matricielle — un logo doit être 100 % vectoriel")
    if re.search(r"filter\s*=|<filter", svg):
        alertes.append(f"{nom} : utilise des filtres (ombres, flous) — à éviter dans un logo (impression, petites tailles)")
    n = len(couleurs_du_svg(svg))
    if n > 4:
        alertes.append(f"{nom} : {n} couleurs — viser 1 à 3 couleurs")
    return alertes


def touche_les_bords(nom, svg):
    """Un dessin qui touche le bord du viewBox est souvent coupé (viewBox trop petit)."""
    im = rendre(svg, largeur=600)
    a = im.split()[3]
    w, h = a.size
    bords = {"haut": [a.getpixel((x, 0)) for x in range(w)], "bas": [a.getpixel((x, h - 1)) for x in range(w)],
             "gauche": [a.getpixel((0, y)) for y in range(h)], "droite": [a.getpixel((w - 1, y)) for y in range(h)]}
    touches = [b for b, v in bords.items() if sum(1 for p in v if p > 60) > 2]
    if touches:
        return [f"{nom} : le dessin touche le bord ({', '.join(touches)}) — vérifier qu'il n'est pas coupé et laisser une petite marge dans le viewBox"]
    return []


def lisibilite_16px(im16, fond):
    """Indicateurs de lisibilité d'un favicon en 16 px :
    couverture = part de la case occupée ; flou = part de pixels semi-transparents ;
    visible = part des pixels dessinés qui contrastent (≥ 3:1) avec le fond de l'onglet."""
    px = list(im16.get_flattened_data() if hasattr(im16, "get_flattened_data") else im16.getdata())
    opaques = [p for p in px if p[3] > 25]
    if not opaques:
        return {"couverture": 0, "flou": 1, "visible": 0}
    flous = [p for p in opaques if p[3] < 200]
    bg = hex_rgba(fond)
    visibles = [p for p in opaques if p[3] >= 128 and contraste(p, bg) >= 3]
    return {"couverture": round(len(opaques) / len(px), 2), "flou": round(len(flous) / len(opaques), 2),
            "visible": round(len(visibles) / len(opaques), 2)}


# --------------------------------------------------------------------------- planche
def police(taille, gras=False):
    for nom in (("DejaVuSans-Bold.ttf", "arialbd.ttf", "segoeuib.ttf") if gras else ("DejaVuSans.ttf", "arial.ttf", "segoeui.ttf")):
        try:
            return ImageFont.truetype(nom, taille)
        except Exception:
            continue
    try:
        return ImageFont.load_default(taille)
    except TypeError:
        return ImageFont.load_default()


def planche(kit, nom, couleur, fond, sortie, logo_svg, logo_clair_svg, logo_noir_svg, couleurs):
    W, Hh = 1800, 1230
    pl = Image.new("RGBA", (W, Hh), "#FFFFFF")
    d = ImageDraw.Draw(pl)
    d.text((40, 28), f"{nom} — planche de contrôle", fill="#111111", font=police(30, True))
    # 1. logo sur clair / sombre / couleur / noir
    cases = [("Sur fond clair", "#FFFFFF", logo_svg), ("Sur fond sombre", "#16181D", logo_clair_svg),
             ("Sur la couleur de marque", couleur, logo_clair_svg), ("Monochrome noir", "#FFFFFF", logo_noir_svg)]
    for i, (titre, f, svg) in enumerate(cases):
        x, y = 40 + (i % 2) * 870, 90 + (i // 2) * 280
        d.rounded_rectangle((x, y, x + 840, y + 250), 18, fill=f, outline="#DADDE3")
        pl.alpha_composite(rendre_dans(svg, 760, 170), (x + 40, y + 30))
        d.text((x + 16, y + 222), titre, fill="#8A8F98" if f == "#FFFFFF" else "#C9CCD3", font=police(17))
    # 2. favicons taille réelle et agrandis
    y = 680
    d.text((40, y), "Favicon : taille réelle, puis agrandi (pixels visibles)", fill="#111111", font=police(20, True))
    x = 40
    for t in (16, 32, 48):
        im = Image.open(kit / "favicon" / f"favicon-{t}.png").convert("RGBA")
        pl.alpha_composite(im, (x, y + 50))
        z = {16: 8, 32: 4, 48: 3}[t]
        big = im.resize((t * z, t * z), Image.NEAREST)
        pl.alpha_composite(big, (x, y + 110))
        d.text((x, y + 118 + big.height), f"{t} px", fill="#555", font=police(16))
        x += big.width + 40
    # 3. onglets de navigateur clair / sombre
    for k, (fbar, ftxt) in enumerate((("#E8EAED", "#202124"), ("#35363A", "#E8EAED"))):
        bx, by = 760, 735 + k * 70
        d.rounded_rectangle((bx, by, bx + 420, by + 46), 10, fill=fbar)
        fav = Image.open(kit / "favicon" / "favicon-32.png").convert("RGBA").resize((16, 16), Image.LANCZOS)
        pl.alpha_composite(fav, (bx + 16, by + 15))
        d.text((bx + 44, by + 12), nom[:28], fill=ftxt, font=police(17))
    d.text((760, 880), "Onglets clair et sombre", fill="#8A8F98", font=police(16))
    # 4. icône d'application
    app = Image.open(kit / "favicon" / "apple-touch-icon.png").convert("RGBA").resize((150, 150), Image.LANCZOS)
    masque = Image.new("L", app.size, 0)
    ImageDraw.Draw(masque).rounded_rectangle((0, 0, 149, 149), 34, fill=255)
    fond_tel = Image.new("RGBA", (260, 260), "#20304A")
    fond_tel.paste(app, (55, 40), masque)
    ImageDraw.Draw(fond_tel).text((130, 215), nom[:14], fill="#FFFFFF", font=police(18), anchor="mm")
    pl.alpha_composite(fond_tel, (1240, 690))
    d.text((1240, 960), "Icône sur l'écran d'accueil", fill="#8A8F98", font=police(16))
    # 5. couleurs et contrastes
    x, y = 40, 1080
    d.text((x, y - 30), "Couleurs (contraste avec le blanc / le noir — 4,5 minimum pour du texte)", fill="#111111", font=police(18, True))
    for c in couleurs[:6]:
        rgba = hex_rgba(c)
        d.rounded_rectangle((x, y, x + 250, y + 110), 12, fill=c, outline="#DADDE3")
        clair = luminance(rgba) < 0.4
        d.text((x + 14, y + 12), c, fill="#FFFFFF" if clair else "#111111", font=police(20, True))
        d.text((x + 14, y + 50), f"blanc {contraste(rgba, (255, 255, 255))} · noir {contraste(rgba, (0, 0, 0))}",
               fill="#FFFFFF" if clair else "#111111", font=police(16))
        x += 270
    pl.convert("RGB").save(sortie)


# --------------------------------------------------------------------------- programme
def main():
    ap = argparse.ArgumentParser(description="SVG maîtres -> kit de marque complet")
    ap.add_argument("--logo", required=True, help="logo complet (horizontal de préférence), SVG")
    ap.add_argument("--symbole", help="symbole seul (carré), SVG — défaut : le logo")
    ap.add_argument("--favicon", help="version simplifiée du symbole pour 16-32 px, SVG")
    ap.add_argument("--logo-clair", help="version pour fond sombre (défaut : logo en blanc)")
    ap.add_argument("--nom", required=True)
    ap.add_argument("--nom-court")
    ap.add_argument("--couleur", required=True, help="couleur principale (theme-color, tuiles)")
    ap.add_argument("--fond", default="#FFFFFF", help="couleur de fond des icônes d'application")
    ap.add_argument("--tuile", help="couleur d'une tuile arrondie sous le symbole pour les favicons")
    ap.add_argument("-o", "--sortie", default="kit-marque")
    a = ap.parse_args()

    out = Path(a.sortie)
    for sous in ("logo", "favicon", "reseaux"):
        (out / sous).mkdir(parents=True, exist_ok=True)
    lire = lambda p: Path(p).read_text(encoding="utf-8")
    logo = lire(a.logo)
    symbole = lire(a.symbole) if a.symbole else logo
    alertes = verifier_svg("logo", logo) + (verifier_svg("symbole", symbole) if a.symbole else [])
    alertes += touche_les_bords("logo", logo) + (touche_les_bords("symbole", symbole) if a.symbole else [])
    logo_blanc = lire(a.logo_clair) if a.logo_clair else monochrome(logo, "#FFFFFF")
    logo_noir = monochrome(logo, "#000000")
    fav_src = lire(a.favicon) if a.favicon else symbole
    if a.favicon:
        alertes += verifier_svg("favicon", fav_src)
    if a.tuile:
        fav_src = avec_tuile(fav_src, a.tuile)

    # ---- logos
    for nom, svg in (("logo", logo), ("logo-blanc", logo_blanc), ("logo-noir", logo_noir), ("symbole", symbole),
                     ("symbole-blanc", monochrome(symbole, "#FFFFFF")), ("symbole-noir", monochrome(symbole, "#000000"))):
        (out / "logo" / f"{nom}.svg").write_text(svg, encoding="utf-8")
        vb = viewbox(svg) or [0, 0, 1, 1]
        if vb[2] >= vb[3]:
            rendre(svg, largeur=2000).save(out / "logo" / f"{nom}-2000.png")
            rendre(svg, largeur=600).save(out / "logo" / f"{nom}-600.png")
        else:
            rendre(svg, hauteur=2000).save(out / "logo" / f"{nom}-2000.png")
            rendre(svg, hauteur=600).save(out / "logo" / f"{nom}-600.png")
    rendre_dans(logo, 2400, 1200, marge=0.12, fond=a.fond).convert("RGB").save(out / "logo" / "logo-sur-fond.jpg", quality=93)

    # ---- favicons (chaque taille rendue directement : plus net qu'une réduction)
    fav = out / "favicon"
    tailles = {}
    for t in (16, 32, 48, 64, 128):
        tailles[t] = rendre_dans(fav_src, t, t, marge=0.0 if a.tuile else 0.04)
        tailles[t].save(fav / f"favicon-{t}.png")
    tailles[48].save(fav / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)],
                     append_images=[tailles[16], tailles[32]])
    (fav / "favicon.svg").write_text(fav_src, encoding="utf-8")
    rendre_dans(symbole, 180, 180, marge=0.16, fond=a.fond).convert("RGB").save(fav / "apple-touch-icon.png")
    for t in (192, 512):
        rendre_dans(symbole if not a.tuile else fav_src, t, t, marge=0.10 if not a.tuile else 0.0,
                    fond=None if a.tuile else a.fond).save(fav / f"android-chrome-{t}x{t}.png")
    rendre_dans(symbole, 512, 512, marge=0.24, fond=a.fond).save(fav / "maskable-512x512.png")   # zone sûre : cercle de 80 %
    court = a.nom_court or a.nom[:12]
    manifest = {"name": a.nom, "short_name": court, "theme_color": a.couleur, "background_color": a.fond, "display": "standalone",
                "icons": [{"src": "/android-chrome-192x192.png", "sizes": "192x192", "type": "image/png"},
                          {"src": "/android-chrome-512x512.png", "sizes": "512x512", "type": "image/png"},
                          {"src": "/maskable-512x512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
    (fav / "site.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (fav / "a-coller-dans-head.html").write_text(
        '<link rel="icon" href="/favicon.ico" sizes="32x32">\n'
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
        '<link rel="manifest" href="/site.webmanifest">\n'
        f'<meta name="theme-color" content="{a.couleur}">\n', encoding="utf-8")

    # ---- réseaux sociaux
    rendre_dans(symbole, 400, 400, marge=0.2, fond=a.fond).convert("RGB").save(out / "reseaux" / "avatar-400.png")
    rendre_dans(logo_blanc if luminance(hex_rgba(a.couleur)) < 0.4 else logo, 1200, 630, marge=0.2, fond=a.couleur).convert("RGB").save(out / "reseaux" / "partage-1200x630.png")
    rendre_dans(logo, 1500, 500, marge=0.22, fond=a.fond).convert("RGB").save(out / "reseaux" / "banniere-1500x500.png")

    # ---- contrôles
    lis = {f: lisibilite_16px(tailles[16], f) for f in ("#FFFFFF", "#202124")}
    if lis["#FFFFFF"]["flou"] > 0.5:
        alertes.append(f"favicon 16 px : {int(lis['#FFFFFF']['flou'] * 100)} % de pixels flous — trop de détails : fournir --favicon simplifié (formes plus épaisses, sans texte)")
    if lis["#FFFFFF"]["couverture"] < 0.2:
        alertes.append("favicon 16 px : le dessin occupe moins de 20 % de la case — l'agrandir ou utiliser --tuile")
    for f, nomf in (("#FFFFFF", "onglet clair"), ("#202124", "onglet sombre")):
        if lis[f]["visible"] < 0.25:
            alertes.append(f"favicon peu visible sur {nomf} ({int(lis[f]['visible'] * 100)} % de pixels contrastés) — utiliser --tuile \"{a.couleur}\" ou ajouter un contour clair")
    if contraste(hex_rgba(a.couleur), (255, 255, 255)) < 3:
        alertes.append(f"couleur principale {a.couleur} : contraste faible avec le blanc ({contraste(hex_rgba(a.couleur), (255, 255, 255))}) — ne pas l'utiliser pour du texte sur fond blanc")
    couleurs = couleurs_du_svg(logo) or [a.couleur]
    planche(out, a.nom, a.couleur, a.fond, out / "planche-controle.png", logo, logo_blanc, logo_noir,
            list(dict.fromkeys([c for c in couleurs] + [a.couleur.upper()])))
    rapport = {"kit": str(out), "moteur_rendu": MOTEUR, "planche": str(out / "planche-controle.png"),
               "lisibilite_favicon_16px": lis, "couleurs_logo": couleurs, "alertes": alertes,
               "fichiers": sorted(str(p.relative_to(out)).replace("\\", "/") for p in out.rglob("*") if p.is_file())}
    (out / "rapport.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in rapport.items() if k != "fichiers"} | {"nb_fichiers": len(rapport["fichiers"])}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
