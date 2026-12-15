"""Tests hors ligne de scripts/generer_cartes.py (aucun accès réseau, aucun navigateur).

Lancer : python -m unittest discover tests
"""
import copy, csv, json, os, pathlib, sys, tempfile, unittest
from unittest import mock

RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))
import generer_cartes as gc  # noqa: E402

MONDE = gc.charger_monde()
CODES = {f["properties"]["ADM0_A3"] for f in MONDE[0] + MONDE[1]}


def brut(onglet):
    with open(RACINE / "config" / f"{onglet}.csv", encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


class TestValidation(unittest.TestCase):
    def setUp(self):
        self.tables = gc.lire_csv()

    def erreurs(self):
        with self.assertRaises(gc.ErreurDonnees) as ctx:
            gc.valider(self.tables, CODES)
        return " | ".join(ctx.exception.messages)

    def test_csv_valide(self):
        pays, cartes = gc.valider(copy.deepcopy(self.tables), CODES)
        self.assertEqual(len(pays), 46)
        self.assertEqual(len(cartes), 5)

    def test_code_inconnu(self):
        self.tables["pays"]["lignes"][0]["code"] = "XXX"
        self.assertIn("code pays « XXX » inconnu", self.erreurs())

    def test_code_en_double(self):
        self.tables["pays"]["lignes"][1]["code"] = self.tables["pays"]["lignes"][0]["code"]
        self.assertIn("déjà utilisé", self.erreurs())

    def test_valeur_sans_couleur(self):
        self.tables["pays"]["lignes"][0]["equipe"] = "siège"
        m = self.erreurs()
        self.assertIn("« siège » n'a pas de couleur dans la carte « 3_slides_presence »", m)
        self.assertIn("4_canva", m)

    def test_casse_ignoree(self):
        self.tables["pays"]["lignes"][0]["equipe"] = "BUREAU"
        gc.valider(self.tables, CODES)  # ne doit pas lever d'erreur

    def test_colonne_manquante(self):
        self.tables["cartes"]["entetes"].remove("couleurs")
        self.assertIn("Onglet « cartes » : colonne(s) manquante(s) : couleurs", self.erreurs())

    def test_cadrage_et_largeur(self):
        self.tables["cartes"]["lignes"][0]["cadrage"] = "asie"
        self.tables["cartes"]["lignes"][1]["largeur_px"] = "large"
        m = self.erreurs()
        self.assertIn("cadrage « asie » inconnu", m)
        self.assertIn("largeur_px « large »", m)

    def test_couleurs_mal_formees(self):
        self.tables["cartes"]["lignes"][2]["couleurs"] = "bureau:#001CA2"
        self.assertIn("ne suit pas la forme valeur=#RRGGBB", self.erreurs())


class FausseReponse:
    def __init__(self, code, donnees=None):
        self.status_code, self._donnees = code, donnees

    def json(self):
        return self._donnees

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def faux_sheet(titres, valeurs, code_meta=200):
    """Session qui imite l'API Google Sheets."""
    session = mock.Mock()

    def get(url, params=None, timeout=None):
        if url.endswith("values:batchGet"):
            return FausseReponse(200, {"valueRanges": [{"values": v} for v in valeurs]})
        return FausseReponse(code_meta, {"sheets": [{"properties": {"title": t}} for t in titres]})

    session.get.side_effect = get
    return session


def nombres(lignes):
    """Comme l'API en UNFORMATTED_VALUE : les nombres arrivent en float, les cellules vides de fin sont omises."""
    sortie = []
    for ligne in lignes:
        l = []
        for v in ligne:
            try:
                l.append(float(v))
            except ValueError:
                l.append(v)
        while l and l[-1] == "":
            l.pop()
        sortie.append(l)
    return sortie


class TestSheet(unittest.TestCase):
    def lancer(self, session, *args):
        identifiants = mock.Mock(service_account_email="cartes@projet.iam.gserviceaccount.com")
        with mock.patch.dict(os.environ, {"GOOGLE_SERVICE_ACCOUNT_JSON": "{}"}), \
             mock.patch("google.oauth2.service_account.Credentials.from_service_account_info",
                        return_value=identifiants), \
             mock.patch("google.auth.transport.requests.AuthorizedSession", return_value=session):
            return gc.main(["--source", "sheet", *args])

    def test_sheet_donne_les_memes_cartes_que_les_csv(self):
        # onglet nommé « Pays » avec une majuscule, nombres renvoyés en float
        session = faux_sheet(["Pays", "cartes", "notes"], [nombres(brut("pays")), nombres(brut("cartes"))])
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            self.assertEqual(self.lancer(session, d1, "--sans-png"), 0)
            self.assertEqual(gc.main([d2, "--source", "csv", "--sans-png"]), 0)
            for f in sorted(pathlib.Path(d2).glob("*.svg")):
                self.assertEqual(f.read_bytes(), (pathlib.Path(d1) / f.name).read_bytes(), f.name)
        plages = [v for k, v in session.get.call_args_list[1].kwargs["params"] if k == "ranges"]
        self.assertEqual(plages, ["'Pays'", "'cartes'"])

    def test_acces_sans_cle(self):
        # fédération d'identité : google-github-actions/auth définit GOOGLE_APPLICATION_CREDENTIALS
        session = faux_sheet(["pays", "cartes"], [nombres(brut("pays")), nombres(brut("cartes"))])
        identifiants = mock.Mock(service_account_email="cartes@projet.iam.gserviceaccount.com")
        env = {"GOOGLE_APPLICATION_CREDENTIALS": "/tmp/identifiants-temporaires.json"}
        with mock.patch.dict(os.environ, env), mock.patch.dict(os.environ, {"GOOGLE_SERVICE_ACCOUNT_JSON": ""}), \
             mock.patch("google.auth.default", return_value=(identifiants, None)) as defaut, \
             mock.patch("google.auth.transport.requests.AuthorizedSession", return_value=session):
            self.assertEqual(gc.main(["--source", "sheet", "--verifier"]), 0)
        self.assertEqual(defaut.call_args.kwargs["scopes"],
                         ["https://www.googleapis.com/auth/spreadsheets.readonly"])

    def test_aucun_acces(self):
        with mock.patch.dict(os.environ, {"GOOGLE_SERVICE_ACCOUNT_JSON": "", "GOOGLE_APPLICATION_CREDENTIALS": ""}), \
             mock.patch("sys.stderr") as err:
            self.assertEqual(gc.main(["--source", "sheet", "--verifier"]), 1)
        self.assertIn("GCP_WORKLOAD_IDENTITY_PROVIDER", "".join(str(c.args[0]) for c in err.write.call_args_list))

    def test_onglet_manquant(self):
        session = faux_sheet(["Feuille 1", "cartes"], [])
        with mock.patch("sys.stderr") as err:
            self.assertEqual(self.lancer(session, "--verifier"), 1)
        texte = "".join(str(c.args[0]) for c in err.write.call_args_list)
        self.assertIn("Onglet « pays » introuvable", texte)

    def test_sheet_non_partage(self):
        session = faux_sheet([], [], code_meta=403)
        with mock.patch("sys.stderr") as err:
            self.assertEqual(self.lancer(session, "--verifier"), 1)
        texte = "".join(str(c.args[0]) for c in err.write.call_args_list)
        self.assertIn("partagé en « Lecteur » avec cette adresse", texte)
        self.assertIn("cartes@projet.iam.gserviceaccount.com", texte)


class TestBordures(unittest.TestCase):
    def carte(self, nom):
        return next(c for c in gc.valider(gc.lire_csv(), CODES)[1] if c["carte"] == nom), gc.valider(gc.lire_csv(), CODES)[0]

    def test_bordure_blanche_des_pays_colores_sur_la_carte_du_site(self):
        c, pays = self.carte("2_site_web")
        svg = gc.dessiner(c, pays, MONDE)[0]
        self.assertIn('fill="#4361EE" stroke="#FFFFFF"', svg)  # pays avec projets
        self.assertIn('fill="#F9F9F9" stroke="#4361EE"', svg)  # autres pays
        self.assertNotIn('fill="#4361EE" stroke="#4361EE"', svg)

    def test_colonne_facultative(self):
        c, pays = self.carte("3_slides_presence")
        c = {k: v for k, v in c.items() if k != "couleur_bordure_coloree"}  # Sheet sans la colonne
        svg = gc.dessiner(c, pays, MONDE)[0]
        self.assertNotIn('stroke="#4361EE"', svg)
        self.assertIn('fill="#001CA2" stroke="#FFFFFF"', svg)


class TestFondFigma(unittest.TestCase):
    def test_fond_complet(self):
        fond = MONDE[0]
        self.assertEqual(len(fond), 279)  # une forme par forme Figma
        self.assertNotIn("ATA", {f["properties"]["ADM0_A3"] for f in fond})
        for p in gc.lire_csv()["pays"]["lignes"]:  # tous les pays du Sheet sont dans le fond Figma
            self.assertIn(p["code"].upper(), {f["properties"]["ADM0_A3"] for f in fond})

    def test_projection_identique_a_la_carte_du_site(self):
        # premier point de la première forme Figma (Fidji) : M956.116 411.349 dans ref_2_site_web.svg
        kx, ky, ox, oy = gc.CADRAGES["monde_site"]["winkel"]
        lon, lat = MONDE[0][0]["geometry"]["coordinates"][0][0]
        x, y = gc.winkel(lon, lat)
        self.assertAlmostEqual(ox + kx * x, 956.116, delta=0.01)
        self.assertAlmostEqual(oy - ky * y, 411.349, delta=0.01)

    def test_pays_dessines_europe_afrique(self):
        garder = gc.CADRAGES["europe_afrique"]["pays"]
        dessines = {f["properties"]["ADM0_A3"] for f in MONDE[0] if garder(f["properties"])}
        for code in ["FRA", "UKR", "TUR", "SAU", "IRN", "EGY", "ZAF", "ISL", "GEO"]:
            self.assertIn(code, dessines)
        for code in ["KAZ", "AFG", "IND", "CHN", "GRL"]:
            self.assertNotIn(code, dessines)
        russie = {f["properties"].get("PARTIE") for f in MONDE[0]
                  if f["properties"]["ADM0_A3"] == "RUS" and garder(f["properties"])}
        self.assertEqual(russie, {"Kaliningrad", "Crimée"})

    def test_tailles_des_cartes_d_origine(self):
        pays, cartes = gc.valider(gc.lire_csv(), CODES)
        tailles = {c["carte"]: gc.dessiner(c, pays, MONDE)[1:] for c in cartes}
        self.assertEqual(tailles["2_site_web"], (1023, 555))
        self.assertEqual(tailles["3_slides_presence"], (556, 922))
        self.assertEqual(tailles["4_canva"], (735, 930))
        self.assertEqual(tailles["1_slides_projets"], (2338, 1373))  # PNG 4676 × 2746, comme l'original

    def test_ombre_canva(self):
        pays, cartes = gc.valider(gc.lire_csv(), CODES)
        svgs = {c["carte"]: gc.dessiner(c, pays, MONDE)[0] for c in cartes}
        self.assertIn('<feDropShadow dx="0.0" dy="3.0" stdDeviation="2.0"', svgs["4_canva"])
        self.assertNotIn("feDropShadow", svgs["3_slides_presence"])

    def test_ombre_mal_formee(self):
        tables = gc.lire_csv()
        tables["cartes"]["lignes"][3]["ombre"] = "3px"
        with self.assertRaises(gc.ErreurDonnees) as ctx:
            gc.valider(tables, CODES)
        self.assertIn("ombre « 3px »", " ".join(ctx.exception.messages))

    def test_contour_canva(self):
        # trait gris autour des terres, sous les pays : seul le bord extérieur dépasse
        pays, cartes = gc.valider(gc.lire_csv(), CODES)
        svgs = {c["carte"]: gc.dessiner(c, pays, MONDE)[0] for c in cartes}
        self.assertIn('<g fill="#959292" stroke="#959292" stroke-width="8.35"', svgs["4_canva"])
        self.assertLess(svgs["4_canva"].index("#959292"), svgs["4_canva"].index("<title>"))
        self.assertNotIn("#959292", svgs["3_slides_presence"])

    def test_contour_mal_forme(self):
        tables = gc.lire_csv()
        tables["cartes"]["lignes"][3]["contour"] = "gris 3"
        with self.assertRaises(gc.ErreurDonnees) as ctx:
            gc.valider(tables, CODES)
        self.assertIn("contour « gris 3 »", " ".join(ctx.exception.messages))

    def test_pays_absent_du_fond_figma(self):
        # un petit pays absent du fond Figma (Maurice) est pris dans Natural Earth 1:50m
        self.assertIn("MUS", CODES)
        pays, cartes = gc.valider(gc.lire_csv(), CODES)
        pays.append({"pays": "Maurice", "code": "MUS", "region": "", "projets": "X", "equipe": ""})
        svg = gc.dessiner(cartes[0], pays, MONDE)[0]
        self.assertIn("<title>Maurice</title>", svg)


class ReponseWeb:
    """Réponse HTTP minimale, comme requests.get."""

    def __init__(self, code=200, contenu=b"", type_contenu="text/csv"):
        self.status_code, self.content, self.headers = code, contenu, {"Content-Type": type_contenu}


def faux_web(par_onglet):
    """requests.get qui sert, pour chaque onglet, la réponse donnée (repérée par le gid du lien)."""
    def get(url, timeout=None):
        for onglet, reponse in par_onglet.items():
            if url == gc.LIENS_PUBLIES[onglet]:
                return reponse
        raise AssertionError(url)
    return get


def csv_publie(onglet):
    # Google publie en UTF-8 avec des fins de ligne Windows
    return (RACINE / "config" / f"{onglet}.csv").read_text(encoding="utf-8").replace("\n", "\r\n").encode("utf-8")


class TestPublie(unittest.TestCase):
    def erreur(self, get):
        with mock.patch("requests.get", side_effect=get), mock.patch("sys.stderr") as err:
            self.assertEqual(gc.main(["--verifier"]), 1)
        return "".join(str(c.args[0]) for c in err.write.call_args_list)

    def test_publie_donne_les_memes_cartes_que_les_csv(self):
        get = faux_web({o: ReponseWeb(contenu=csv_publie(o)) for o in gc.ONGLETS})
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            with mock.patch("requests.get", side_effect=get):
                self.assertEqual(gc.main([d1, "--sans-png"]), 0)  # « publie » est la source par défaut
            self.assertEqual(gc.main([d2, "--source", "csv", "--sans-png"]), 0)
            for f in sorted(pathlib.Path(d2).glob("*.svg")):
                self.assertEqual(f.read_bytes(), (pathlib.Path(d1) / f.name).read_bytes(), f.name)

    def test_onglet_plus_publie(self):
        # dépublié ou réservé à Bluesquare : Google renvoie une page de connexion HTML
        texte = self.erreur(faux_web({"pays": ReponseWeb(200, b"<html>Connexion</html>", "text/html"),
                                      "cartes": ReponseWeb(contenu=csv_publie("cartes"))}))
        self.assertIn("L'onglet « pays » n'est plus lisible publiquement", texte)

    def test_lien_introuvable(self):
        texte = self.erreur(faux_web({"pays": ReponseWeb(404, b"", "text/html")}))
        self.assertIn("réponse 404", texte)

    def test_reseau_indisponible(self):
        import requests
        texte = self.erreur(requests.ConnectionError("hors ligne"))
        self.assertIn("Impossible de lire l'onglet « pays » publié", texte)

    def test_colonne_manquante_dans_le_sheet_publie(self):
        pays = b"pays,code,region,projets\r\nBelgique,BEL,Europe,X\r\n"
        texte = self.erreur(faux_web({"pays": ReponseWeb(contenu=pays),
                                      "cartes": ReponseWeb(contenu=csv_publie("cartes"))}))
        self.assertIn("equipe", texte)


if __name__ == "__main__":
    unittest.main()
