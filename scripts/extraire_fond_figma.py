"""Reconstruit data/monde_figma.geojson à partir de la carte Figma d'origine du site.

À ne relancer que si le fond de carte doit être refait (il n'est pas utilisé par le workflow).

docs/references/ref_2_site_web.svg est un export Figma : 279 formes, une par polygone de
Natural Earth 1:110m, en projection Winkel Tripel. Ce script :
1. lit chaque forme (commandes M, L, H, V, Z) ;
2. la ramène en longitude / latitude (projection inverse, précision < 0,001 pixel) ;
3. retrouve son pays dans Natural Earth 1:110m (plus grande surface commune) et en copie le code
   ADM0_A3, le nom français, le continent et la sous-région ;
4. marque à part la Crimée et Kaliningrad (PARTIE), dessinées sans la couleur de la Russie.

Usage (dépendances en plus : numpy, shapely) :
    curl -LO https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson
    python scripts/extraire_fond_figma.py ne_110m_admin_0_countries.geojson
"""
import json, pathlib, re, sys

import numpy as np
from shapely.geometry import Polygon, shape

RACINE = pathlib.Path(__file__).resolve().parent.parent
SVG = RACINE / "docs" / "references" / "ref_2_site_web.svg"
SORTIE = RACINE / "data" / "monde_figma.geojson"
# pixel = (OX + KX·x, OY − KY·y) pour un point projeté (x, y) ; relevé sur les États-Unis
KX, OX, KY, OY = 191.88306956, 481.63840141, 191.75206619, 337.20283017


def winkel(lon, lat):
    l, p = np.radians(lon), np.radians(lat)
    a = np.arccos(np.cos(p) * np.cos(l / 2))
    sinc = np.where(a == 0, 1, np.sin(a) / np.where(a == 0, 1, a))
    return 0.5 * (l * 2 / np.pi + 2 * np.cos(p) * np.sin(l / 2) / sinc), 0.5 * (p + np.sin(p) / sinc)


def inverse(px, py):
    """Pixels → (lon, lat) par la méthode de Newton."""
    tx, ty = (px - OX) / KX, (OY - py) / KY
    lon, lat = np.degrees(tx / 1.3), np.degrees(ty / 1.3)
    for _ in range(60):
        x, y = winkel(lon, lat)
        e = 1e-5
        x1, y1 = winkel(lon + e, lat)
        x2, y2 = winkel(lon, lat + e)
        jac = np.array([[(x1 - x) / e, (x2 - x) / e], [(y1 - y) / e, (y2 - y) / e]]).transpose(2, 0, 1)
        d = np.linalg.solve(jac, np.stack([tx - x, ty - y], -1)[..., None])[..., 0]
        lon, lat = lon + d[:, 0], lat + d[:, 1]
    return lon, lat


def anneaux(d):
    sortie, cour, x, y = [], [], 0.0, 0.0
    for cmd, args in re.findall(r"([MLHVZ])([^MLHVZ]*)", d):
        n = [float(v) for v in re.findall(r"-?[\d.]+(?:e-?\d+)?", args)]
        if cmd == "M":
            if cour:
                sortie.append(cour)
            x, y = n[0], n[1]
            cour = [(x, y)]
        elif cmd == "L":
            for i in range(0, len(n), 2):
                x, y = n[i], n[i + 1]
                cour.append((x, y))
        elif cmd == "H":
            for x in n:
                cour.append((x, y))
        elif cmd == "V":
            for y in n:
                cour.append((x, y))
        elif cmd == "Z" and cour:
            sortie.append(cour)
            cour = []
    if cour:
        sortie.append(cour)
    return sortie


def main(ne110):
    pays = [(f["properties"], shape(f["geometry"])) for f in json.load(open(ne110, encoding="utf-8"))["features"]
            if f["properties"]["ADM0_A3"] != "ATA"]
    formes = re.findall(r' d="([^"]+)"', SVG.read_text(encoding="utf-8"))
    features = []
    for d in formes:
        rings = []
        for r in anneaux(d):
            r = np.array(r)
            lon, lat = inverse(r[:, 0], r[:, 1])
            ring = [[round(float(a), 5), round(float(b), 5)] for a, b in zip(lon, lat)]
            if ring[0] != ring[-1]:
                ring.append(ring[0])
            rings.append(ring)
        poly = Polygon(rings[0]).buffer(0)
        point = poly.representative_point()
        props, _ = max(pays, key=lambda s: s[1].intersection(poly).area if s[1].intersects(poly)
                       else -s[1].distance(point))
        props = {k: props[k] for k in ("ADM0_A3", "NAME_FR", "CONTINENT", "SUBREGION")}
        lons = [x for x, _ in rings[0]]
        if props["ADM0_A3"] == "RUS" and 32 < min(lons) and max(lons) < 37:
            props["PARTIE"] = "Crimée"
        if props["ADM0_A3"] == "RUS" and 19 < min(lons) and max(lons) < 23:
            props["PARTIE"] = "Kaliningrad"
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": "Polygon", "coordinates": rings}})
    json.dump({"type": "FeatureCollection", "name": "monde_figma",
               "description": "Frontières des cartes Figma d'origine de Bluesquare (Natural Earth 1:110m, "
                              "domaine public), un polygone par forme Figma, dans l'ordre de dessin Figma.",
               "features": features},
              open(SORTIE, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(features)} formes écrites dans {SORTIE}")


if __name__ == "__main__":
    main(sys.argv[1])
