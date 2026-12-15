"""Génère les cartes pays Bluesquare (SVG + PNG) à partir de deux tableaux.

- cartes : une ligne par carte (cadrage, couleurs, marqueur, largeur)
- pays   : une ligne par pays ; colonnes de données (projets, equipe…) dont la valeur
           choisit la couleur définie dans « cartes » (ex. bureau=#001CA3), vide = non coloré

Trois sources possibles pour les deux tableaux (onglets « pays » et « cartes ») :
- publie (par défaut, choix retenu) : les deux onglets du Google Sheet « publiés sur le web »
  au format CSV (Fichier → Partager → Publier sur le web). Aucun compte Google n'est
  nécessaire. Liens : variables CARTES_CSV_PAYS et CARTES_CSV_CARTES, sinon ceux ci-dessous ;
- csv : config/pays.csv et config/cartes.csv, pour les tests hors ligne ;
- sheet : API Google Sheets avec un compte de service (non utilisé, conservé au cas où) :
  sans clé via google-github-actions/auth (GOOGLE_APPLICATION_CREDENTIALS, voir
  docs/acces-google.md) ou avec une clé JSON dans GOOGLE_SERVICE_ACCOUNT_JSON.

Usage :
    python generer_cartes.py [dossier_sortie] [--source publie|csv|sheet] [--verifier] [--sans-png]

Si les données contiennent une erreur (onglet ou colonne manquant, code pays
inconnu, valeur sans couleur…), aucune carte n'est générée et le script
s'arrête avec un message qui dit quoi corriger.
"""
import argparse, csv, io, json, math, os, re, sys, pathlib

RACINE = pathlib.Path(__file__).resolve().parent.parent
# Fond de carte : les formes exactes des cartes Figma d'origine (Natural Earth 1:110m, extraites de
# docs/references/ref_2_site_web.svg par scripts/extraire_fond_figma.py). Repli : Natural Earth 1:50m,
# seulement pour un pays du Sheet absent du fond Figma (petites îles).
GEOJSON = RACINE / "data" / "monde_figma.geojson"
GEOJSON_DETAILLE = RACINE / "data" / "ne_50m_admin_0_countries.geojson"
CONFIG = RACINE / "config"
SHEET_ID = os.environ.get("CARTES_SHEET_ID", "13kvDS7KkNTK3dwobGDuGsjX5GujeCKgxbyrl4vsE4yA")

# liens « Publier sur le web » du Sheet (format CSV, un lien par onglet) : publics, non secrets
_PUBLIE = ("https://docs.google.com/spreadsheets/d/e/2PACX-1vQUWFURbeXRfu1KMRkWBqh9JnlDuvOezf4W_8WpPViSS0gkfOILR1tEuDg1UwLREeQzejF08-7hmahr"
           "/pub?single=true&output=csv&gid=")
LIENS_PUBLIES = {
    "pays": os.environ.get("CARTES_CSV_PAYS") or _PUBLIE + "335175858",
    "cartes": os.environ.get("CARTES_CSV_CARTES") or _PUBLIE + "284638868",
}

ONGLETS = ("pays", "cartes")
COLONNES = {  # colonnes obligatoires de chaque onglet
    "pays": ["pays", "code", "region", "projets", "equipe"],
    "cartes": ["carte", "donnees", "cadrage", "fond", "couleur_terre", "couleur_bordure",
               "epaisseur_bordure", "couleurs", "largeur_px"],
}

def _europe_afrique(p):
    """Pays des cartes Figma « Europe + Afrique » : Europe sans la Russie (mais avec Kaliningrad et la
    Crimée, dessinées à part), Afrique, Asie de l'Ouest (Turquie, Caucase, Proche-Orient, péninsule
    arabique) et Iran."""
    if p["ADM0_A3"] == "RUS":
        return bool(p.get("PARTIE"))
    return p.get("CONTINENT") in ("Europe", "Africa") or p.get("SUBREGION") == "Western Asia" \
        or p["ADM0_A3"] == "IRN"


# Cadrages : reproduisent au pixel près les cartes Figma d'origine (docs/references/), relevés le
# 15/12/2026 par superposition. Projection Winkel Tripel (méridien central 0°).
# - taille : largeur et hauteur de la carte d'origine, en pixels (la carte générée garde ces proportions ;
#   sa largeur est celle de la colonne largeur_px) ;
# - winkel : kx, ky, ox, oy : un point projeté (x, y) tombe au pixel (ox + kx·x, oy − ky·y) ;
# - pays : pays dessinés (par défaut tous, sauf l'Antarctique, absent du fond) ;
# - ajustements : déplacements faits à la main dans Figma (matrice a, b, c, d, e, f appliquée au pixel :
#   x' = a·x + b·y + c, y' = d·x + e·y + f) ; l'Islande y est agrandie et rapprochée ;
# - decalage : la carte Canva a le même dessin que la carte présence, décalé de 4 pixels.
_EUROPE_AFRIQUE = {"winkel": (497.2336, 496.8048, 126.8089, 619.2174), "pays": _europe_afrique,
                   "ajustements": {"ISL": (1.17809, -0.04003, -4.45361, -0.00028, 1.38396, -50.46188)}}
CADRAGES = {
    "monde": {"taille": (4675, 2746), "winkel": (877.6161, 949.0297, 2203.148, 1668.7701)},  # ref_1
    "monde_site": {"taille": (1023, 555), "winkel": (191.883, 191.752, 481.638, 337.203)},   # ref_2
    "europe_afrique": {**_EUROPE_AFRIQUE, "taille": (556, 922)},                               # ref_3
    "europe_afrique_canva": {**_EUROPE_AFRIQUE, "taille": (735, 930), "decalage": (3.98, 0.1)},  # ref_4
}


def charger_monde():
    """Fond de carte Figma + repli Natural Earth 1:50m (pays absents du fond Figma)."""
    monde = json.load(open(GEOJSON, encoding="utf-8"))["features"]
    connus = {f["properties"]["ADM0_A3"] for f in monde}
    detaille = [f for f in json.load(open(GEOJSON_DETAILLE, encoding="utf-8"))["features"]
                if f["properties"]["ADM0_A3"] not in connus | {"ATA"}]
    return monde, detaille


class ErreurDonnees(Exception):
    """Problème(s) dans les données : liste de messages destinés à la personne qui édite le Sheet."""

    def __init__(self, messages):
        super().__init__("\n".join(messages))
        self.messages = list(messages)


# ---------------------------------------------------------------- lecture des données

def _tableau(entetes, lignes):
    """Transforme des lignes brutes en dictionnaires.

    Les en-têtes sont mis en minuscules, les lignes entièrement vides ignorées.
    Chaque ligne garde son numéro dans le tableau (« _ligne », en-tête = ligne 1).
    """
    entetes = [str(e).strip().lower() for e in entetes]
    resultat = []
    for n, ligne in enumerate(lignes, start=2):
        cellules = [_texte(v) for v in ligne] + [""] * (len(entetes) - len(ligne))
        if not any(cellules):
            continue
        d = {e: v for e, v in zip(entetes, cellules) if e}
        d["_ligne"] = n
        resultat.append(d)
    return {"entetes": [e for e in entetes if e], "lignes": resultat}


def _texte(v):
    # le Sheet renvoie des nombres (2400.0) : on les remet sous forme de texte (2400)
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return "" if v is None else str(v).strip()


def lire_csv():
    tables = {}
    for onglet in ONGLETS:
        chemin_csv = CONFIG / f"{onglet}.csv"
        if not chemin_csv.exists():
            raise ErreurDonnees([f"Fichier {chemin_csv.relative_to(RACINE)} introuvable."])
        with open(chemin_csv, encoding="utf-8", newline="") as f:
            lignes = list(csv.reader(f))
        tables[onglet] = _tableau(lignes[0] if lignes else [], lignes[1:])
    return tables


def lire_publie():
    import requests

    tables = {}
    for onglet in ONGLETS:
        lien = LIENS_PUBLIES[onglet]
        try:
            rep = requests.get(lien, timeout=60)
        except requests.RequestException as e:
            raise ErreurDonnees([f"Impossible de lire l'onglet « {onglet} » publié ({e}). Réessayez plus tard."])
        type_contenu = rep.headers.get("Content-Type", "")
        if rep.status_code != 200 or "html" in type_contenu:
            # dépublié, ou réservé aux comptes Bluesquare : Google renvoie une erreur ou une page de connexion
            raise ErreurDonnees([
                f"L'onglet « {onglet} » n'est plus lisible publiquement (réponse {rep.status_code}). "
                "Dans le Google Sheet : Fichier → Partager → Publier sur le web, vérifiez que « pays » et "
                "« cartes » sont publiés, sans restriction aux comptes Bluesquare."])
        lignes = list(csv.reader(io.StringIO(rep.content.decode("utf-8-sig"), newline="")))
        tables[onglet] = _tableau(lignes[0] if lignes else [], lignes[1:])
    return tables


def lire_sheet():
    import google.auth, google.auth.exceptions
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession

    portee = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    try:
        if os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON"):
            info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
            identifiants = service_account.Credentials.from_service_account_info(info, scopes=portee)
        elif os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
            # fichier de clé, ou identifiants temporaires de la fédération d'identité (sans clé)
            identifiants, _ = google.auth.default(scopes=portee)
        else:
            raise ErreurDonnees([
                "Aucun accès Google configuré : renseignez les variables GitHub GCP_WORKLOAD_IDENTITY_PROVIDER "
                "et GCP_SERVICE_ACCOUNT (voir docs/acces-google.md), ou utilisez --source csv pour un test "
                "hors ligne."])
    except (ValueError, KeyError, google.auth.exceptions.GoogleAuthError) as e:
        raise ErreurDonnees([f"Les identifiants Google sont illisibles ou refusés ({e}). "
                             "Vérifiez la configuration décrite dans docs/acces-google.md."])

    session = AuthorizedSession(identifiants)
    base = f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}"
    rep = session.get(base, params={"fields": "sheets.properties.title"}, timeout=60)
    if rep.status_code in (403, 404):
        raise ErreurDonnees([
            f"Le compte de service {getattr(identifiants, 'service_account_email', None) or '(adresse inconnue)'} ne peut pas ouvrir le Google Sheet "
            f"(erreur {rep.status_code}). Vérifiez que le Sheet est partagé en « Lecteur » avec cette adresse "
            "et que l'ID du Sheet est correct."])
    rep.raise_for_status()

    # on tolère les majuscules et les espaces en trop dans les noms d'onglets (« Pays », « pays ␣»)
    titres = {t["properties"]["title"].strip().lower(): t["properties"]["title"]
              for t in rep.json().get("sheets", [])}
    manquants = [o for o in ONGLETS if o not in titres]
    if manquants:
        raise ErreurDonnees([
            f"Onglet « {o} » introuvable dans le Google Sheet "
            f"(onglets présents : {', '.join(titres.values()) or 'aucun'})." for o in manquants])

    plages = ["'" + titres[o].replace("'", "''") + "'" for o in ONGLETS]
    rep = session.get(f"{base}/values:batchGet", timeout=60,
                      params=[("ranges", p) for p in plages] + [("valueRenderOption", "UNFORMATTED_VALUE")])
    rep.raise_for_status()
    tables = {}
    for onglet, plage in zip(ONGLETS, rep.json()["valueRanges"]):
        valeurs = plage.get("values", [])
        tables[onglet] = _tableau(valeurs[0] if valeurs else [], valeurs[1:])
    return tables


# ---------------------------------------------------------------- validation

def nombre(texte):
    return float(str(texte).replace(",", "."))  # accepte 1,5 comme 1.5


def lire_couleurs(texte):
    """« bureau=#001CA2;présence=#4361EE » → {"bureau": "#001CA2", "présence": "#4361EE"}"""
    couleurs = {}
    for paire in texte.split(";"):
        if not paire.strip():
            continue  # point-virgule en trop
        valeur, sep, hexa = paire.partition("=")
        if not sep or not valeur.strip() or not hexa.strip():
            raise ValueError(paire.strip())
        couleurs[valeur.strip().lower()] = hexa.strip()
    return couleurs


def statuts(carte, pays, couleurs):
    """Valeur retenue pour chaque pays (code → valeur, "" = non coloré)."""
    # plusieurs colonnes possibles (ex. equipe+projets) : la première non vide l'emporte
    colonnes = [x.strip() for x in carte["donnees"].split("+")]
    statut = {}
    for p in pays:
        valeurs = [(p.get(col) or "").strip().lower() for col in colonnes]
        statut[p["code"]] = next((v for v in valeurs if v), "")
    if "*" in couleurs:  # une seule couleur pour toute valeur non vide
        statut = {k: ("*" if v else "") for k, v in statut.items()}
    return statut


def valider(tables, codes_connus):
    """Vérifie les deux tableaux ; lève ErreurDonnees avec la liste complète des problèmes."""
    erreurs = []
    for onglet in ONGLETS:
        absentes = [c for c in COLONNES[onglet] if c not in tables[onglet]["entetes"]]
        if absentes:
            erreurs.append(f"Onglet « {onglet} » : colonne(s) manquante(s) : {', '.join(absentes)} "
                           f"(colonnes présentes : {', '.join(tables[onglet]['entetes']) or 'aucune'}).")
    if erreurs:
        raise ErreurDonnees(erreurs)  # inutile d'aller plus loin

    pays, cartes = tables["pays"]["lignes"], tables["cartes"]["lignes"]

    vus = {}
    for p in pays:
        p["code"] = p["code"].upper()
        ou = f"Onglet « pays », ligne {p['_ligne']} ({p['pays'] or 'sans nom'})"
        if not p["code"]:
            erreurs.append(f"{ou} : la colonne « code » est vide.")
        elif p["code"] not in codes_connus:
            erreurs.append(f"{ou} : code pays « {p['code']} » inconnu. Utilisez le code ADM0_A3 "
                           "de Natural Earth (ex. SDS pour le Soudan du Sud).")
        elif p["code"] in vus:
            erreurs.append(f"{ou} : le code « {p['code']} » est déjà utilisé ligne {vus[p['code']]}.")
        else:
            vus[p["code"]] = p["_ligne"]

    noms = {}
    for c in cartes:
        nom = c["carte"]
        ou = f"Onglet « cartes », ligne {c['_ligne']} ({nom or 'sans nom'})"
        if not nom:
            erreurs.append(f"{ou} : la colonne « carte » est vide.")
        elif nom in noms:
            erreurs.append(f"{ou} : la carte « {nom} » est déjà définie ligne {noms[nom]}.")
        else:
            noms[nom] = c["_ligne"]
        if c["cadrage"] not in CADRAGES:
            erreurs.append(f"{ou} : cadrage « {c['cadrage']} » inconnu "
                           f"(valeurs possibles : {', '.join(CADRAGES)}).")
        try:
            if int(nombre(c["largeur_px"])) <= 0:
                raise ValueError
        except ValueError:
            erreurs.append(f"{ou} : largeur_px « {c['largeur_px']} » n'est pas un nombre entier positif.")
        if c["epaisseur_bordure"]:
            try:
                nombre(c["epaisseur_bordure"])
            except ValueError:
                erreurs.append(f"{ou} : epaisseur_bordure « {c['epaisseur_bordure']} » n'est pas un nombre.")
        if c.get("ombre"):
            try:
                lire_ombre(c["ombre"])
            except ValueError:
                erreurs.append(f"{ou} : ombre « {c['ombre']} » ne suit pas la forme « x y flou #RRGGBBAA » "
                               "(ex. 0 4 8 #00000040).")
        if c.get("contour"):
            try:
                lire_contour(c["contour"])
            except ValueError:
                erreurs.append(f"{ou} : contour « {c['contour']} » ne suit pas la forme « #RRGGBB épaisseur » "
                               "(ex. #959292 3.3).")
        for col in ("couleur_terre", "couleur_bordure", "fond"):
            if not c[col]:
                erreurs.append(f"{ou} : la colonne « {col} » est vide.")
        colonnes = [x.strip() for x in c["donnees"].split("+")]
        inconnues = [x for x in colonnes if x not in tables["pays"]["entetes"]]
        if not c["donnees"] or inconnues:
            erreurs.append(f"{ou} : donnees « {c['donnees']} » : colonne(s) absente(s) de l'onglet « pays »"
                           f"{' : ' + ', '.join(inconnues) if inconnues else ''}.")
            continue
        try:
            couleurs = lire_couleurs(c["couleurs"])
        except ValueError as e:
            erreurs.append(f"{ou} : couleurs : « {e} » ne suit pas la forme valeur=#RRGGBB "
                           "(ex. bureau=#001CA2;présence=#4361EE).")
            continue
        statut = statuts(c, pays, couleurs)
        for p in pays:
            v = statut.get(p["code"], "")
            if v and v not in couleurs:
                erreurs.append(f"Onglet « pays », ligne {p['_ligne']} ({p['pays']}) : la valeur « {v} » "
                               f"n'a pas de couleur dans la carte « {nom} » (onglet « cartes », colonne "
                               f"couleurs : {c['couleurs']}).")
    if erreurs:
        raise ErreurDonnees(erreurs)
    return pays, cartes


# ---------------------------------------------------------------- dessin

def winkel(lon, lat):
    """Projection Winkel Tripel (y vers le haut)."""
    l, p = math.radians(lon), math.radians(lat)
    a = math.acos(math.cos(p) * math.cos(l / 2))
    sinc = math.sin(a) / a if a else 1.0
    x = 0.5 * (l * 2 / math.pi + 2 * math.cos(p) * math.sin(l / 2) / sinc)
    y = 0.5 * (p + math.sin(p) / sinc)
    return x, y


def chemin(geom, proj):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    parts = []
    for poly in polys:
        for ring in poly:
            pts = [proj(lon, lat) for lon, lat in ring]
            parts.append("M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + "Z")
    return "".join(parts)


def lire_ombre(texte):
    """« x y flou #RRGGBBAA » (comme l'effet Drop shadow de Figma) → filtre SVG, ou "" si vide."""
    if not texte.strip():
        return ""
    x, y, flou, couleur = texte.split()
    couleur = couleur.lstrip("#")
    opacite = int(couleur[6:8], 16) / 255 if len(couleur) == 8 else 1
    return (f'<filter id="ombre" x="-10%" y="-10%" width="120%" height="120%">'
            f'<feDropShadow dx="{nombre(x)}" dy="{nombre(y)}" stdDeviation="{nombre(flou) / 2}" '
            f'flood-color="#{couleur[:6]}" flood-opacity="{opacite:.3f}"/></filter>')


def lire_contour(texte):
    """« #RRGGBB épaisseur » → (couleur, épaisseur) du trait tout autour des terres, ou None si vide."""
    if not texte.strip():
        return None
    couleur, epaisseur = texte.split()
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", couleur) or nombre(epaisseur) <= 0:
        raise ValueError(texte)
    return couleur, nombre(epaisseur)


def marqueur(x, y, lettre, s):
    # goutte inversée dont la pointe est en (x, y)
    r = 14 * s
    cy = y - r * 1.9
    return (
        f'<g><path d="M{x:.1f},{y:.1f} L{x - r * 0.75:.1f},{cy + r * 0.66:.1f} '
        f'A{r:.1f},{r:.1f} 0 1 1 {x + r * 0.75:.1f},{cy + r * 0.66:.1f} Z" '
        f'fill="#1E88E5" stroke="#FFFFFF" stroke-width="{2.5 * s:.1f}"/>'
        f'<circle cx="{x:.1f}" cy="{cy:.1f}" r="{r * 0.68:.1f}" fill="#5C7CBF"/>'
        f'<text x="{x:.1f}" y="{cy + r * 0.32:.1f}" text-anchor="middle" '
        f'font-family="Arial, sans-serif" font-weight="700" font-size="{r * 0.9:.1f}" '
        f'fill="#FFFFFF">{lettre}</text></g>'
    )


def dessiner(c, pays, monde):
    """Renvoie (svg, largeur, hauteur) pour une carte. monde = (fond Figma, repli détaillé)."""
    cad = CADRAGES[c["cadrage"]]
    largeur_ref, hauteur_ref = cad["taille"]
    largeur = int(nombre(c["largeur_px"]))
    s = largeur / largeur_ref
    hauteur = round(hauteur_ref * s)
    kx, ky, ox, oy = cad["winkel"]
    dx, dy = cad.get("decalage", (0, 0))

    def projection(ajustement=None):
        def proj(lon, lat):
            x, y = winkel(lon, lat)
            px, py = ox + kx * x, oy - ky * y
            if ajustement:
                a, b, c_, d, e, f = ajustement
                px, py = a * px + b * py + c_, d * px + e * py + f
            return (px + dx) * s, (py + dy) * s
        return proj

    couleurs = lire_couleurs(c["couleurs"])
    statut = statuts(c, pays, couleurs)
    trait = nombre(c["epaisseur_bordure"]) if c["epaisseur_bordure"] else max(0.4, largeur / 2000)
    garder = cad.get("pays", lambda p: True)
    fond, detaille = monde
    codes_sheet = {p["code"] for p in pays}
    elements = fond + [f for f in detaille if f["properties"]["ADM0_A3"] in codes_sheet]
    corps = []
    terres = []  # mêmes formes, pour le contour extérieur facultatif
    for f in elements:
        props = f["properties"]
        if not garder(props):
            continue
        code = props["ADM0_A3"]
        # Kaliningrad et la Crimée sont dessinés à part et ne prennent pas la couleur de la Russie
        colore = not props.get("PARTIE") and statut.get(code, "") in couleurs
        remplissage = couleurs[statut[code]] if colore else c["couleur_terre"]
        # colonne facultative : bordure distincte pour les pays colorés (ex. carte du site)
        bordure = (c.get("couleur_bordure_coloree") if colore else "") or c["couleur_bordure"]
        d = chemin(f["geometry"], projection(cad.get("ajustements", {}).get(code)))
        terres.append(f'<path d="{d}"/>')
        corps.append(
            f'<path d="{d}" '
            f'fill="{remplissage}" stroke="{bordure}"><title>{props.get("NAME_FR", code)}</title></path>'
        )
    if c.get("marqueur_lettre"):  # non utilisé actuellement : les cartes n'ont pas de marqueur
        mx, my = projection()(nombre(c["marqueur_lon"]), nombre(c["marqueur_lat"]))
        corps.append(marqueur(mx, my, c["marqueur_lettre"], nombre(c["taille_marqueur"])))
    ombre = lire_ombre(c.get("ombre") or "")
    filtre = ' filter="url(#ombre)"' if ombre else ""
    fond_svg = "" if c["fond"] == "transparent" else f'<rect width="100%" height="100%" fill="{c["fond"]}"/>'
    # colonne facultative : trait autour des terres (sous les pays : seul le bord extérieur dépasse)
    contour = lire_contour(c.get("contour") or "")
    sous_couche = ""
    if contour:
        coul, ep = contour
        sous_couche = (f'<g fill="{coul}" stroke="{coul}" stroke-width="{trait + 2 * ep:.2f}" '
                       f'stroke-linejoin="round">{"".join(terres)}</g>')
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largeur}" height="{hauteur}" '
        f'viewBox="0 0 {largeur} {hauteur}">{ombre}{fond_svg}'
        f'<g{filtre}>{sous_couche}'
        f'<g stroke-width="{trait:.2f}" stroke-linejoin="bevel" stroke-linecap="square" stroke-miterlimit="10">'
        f'{"".join(corps)}</g></g></svg>'
    )
    return svg, largeur, hauteur


def rendre_png(sortie, fichiers):
    # PNG transparents via le navigateur
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for nom, w, h in fichiers:
            page = nav.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            page.goto((sortie / f"{nom}.svg").resolve().as_uri())
            page.screenshot(path=str(sortie / f"{nom}.png"), omit_background=True)
            page.close()
        nav.close()


# ---------------------------------------------------------------- programme principal

def signaler(messages):
    print(f"\n✖ Cartes NON générées : {len(messages)} problème(s) à corriger dans le Google Sheet.\n",
          file=sys.stderr)
    for m in messages:
        print(f"  • {m}", file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::error title=Cartes non générées::{m}")  # affiché en rouge dans GitHub Actions
    print("\nRien n'a été publié : les cartes en ligne restent celles d'avant.", file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Génère les cartes pays Bluesquare (SVG + PNG).")
    ap.add_argument("sortie", nargs="?", default=str(RACINE / "sortie"), help="dossier de sortie")
    ap.add_argument("--source", choices=["publie", "csv", "sheet"], default="publie",
                    help="publie = Google Sheet publié sur le web (par défaut) ; csv = config/*.csv, "
                         "pour tester hors ligne ; sheet = API Google avec un compte de service")
    ap.add_argument("--verifier", action="store_true", help="vérifie les données sans générer de fichier")
    ap.add_argument("--sans-png", action="store_true", help="génère seulement les SVG (sans navigateur)")
    args = ap.parse_args(argv)

    monde = charger_monde()
    codes_connus = {f["properties"]["ADM0_A3"] for f in monde[0] + monde[1]}

    try:
        tables = {"publie": lire_publie, "csv": lire_csv, "sheet": lire_sheet}[args.source]()
        pays, cartes = valider(tables, codes_connus)
    except ErreurDonnees as e:
        signaler(e.messages)
        return 1
    print(f"Données lues ({args.source}) : {len(pays)} pays, {len(cartes)} cartes. Aucune erreur.")
    if args.verifier:
        return 0

    sortie = pathlib.Path(args.sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    fichiers = []
    for c in cartes:
        svg, largeur, hauteur = dessiner(c, pays, monde)
        (sortie / f"{c['carte']}.svg").write_text(svg, encoding="utf-8")
        fichiers.append((c["carte"], largeur, hauteur))
    if not args.sans_png:
        rendre_png(sortie, fichiers)
    print("Cartes générées :", ", ".join(n for n, *_ in fichiers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
