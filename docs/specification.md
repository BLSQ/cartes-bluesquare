# Spécification des cartes

## Modèle de données (Google Sheet)

### Onglet `pays` — une ligne par pays
| Colonne | Contenu |
|---|---|
| `pays` | Nom en français (lisibilité uniquement) |
| `code` | Code pays **ADM0_A3** de Natural Earth (ex. `SDS` pour le Soudan du Sud, pas `SSD`) : c'est la clé de jointure avec le GeoJSON |
| `region` | Région (affichage, regroupements) |
| `projets` | `X` si Bluesquare a des projets dans le pays, sinon vide |
| `equipe` | `bureau`, `présence` (collègues sans bureau) ou vide |

Les valeurs sont comparées sans tenir compte de la casse. Une cellule vide signifie que le pays n'est pas coloré.

### Onglet `cartes` — une ligne par carte
| Colonne | Contenu |
|---|---|
| `carte` | Nom du fichier de sortie |
| `usage` | Destination (documentation) |
| `donnees` | Colonne(s) de `pays` utilisée(s). `equipe+projets` = la **première valeur non vide** l'emporte |
| `cadrage` | `monde` (slides), `monde_site` (site), `europe_afrique` (slides présence), `europe_afrique_canva` (Canva) : chacun reproduit une carte Figma d'origine (`CADRAGES` du script) |
| `fond` | `transparent` ou une couleur |
| `couleur_terre` | Pays non colorés |
| `couleur_bordure`, `epaisseur_bordure` | Frontières |
| `couleur_bordure_coloree` | Facultatif : frontières des pays colorés (vide = `couleur_bordure`). Blanc sur la carte du site, comme la carte Figma d'origine |
| `couleurs` | Correspondance valeur → couleur, ex. `bureau=#001CA2;présence=#4361EE`. `*=#…` = toute valeur non vide |
| `largeur_px` | Largeur du SVG (la hauteur suit les proportions de la carte d'origine) ; le PNG est rendu en ×2 |
| `ombre` | Facultatif : ombre portée comme l'effet *Drop shadow* de Figma, « x y flou #RRGGBBAA ». `0 3 4 #0000004D` sur la carte Canva |
| `contour` | Facultatif : trait tout autour des terres, sous les pays (seul le bord extérieur dépasse), « #RRGGBB épaisseur ». `#959292 3.3` sur la carte Canva, comme les flyers d'origine |

## Les 4 cartes

| Carte | Destination | Données | Rendu |
|---|---|---|---|
| `1_slides_projets` | Template Slides, diapo « Footprint of 250+ projects » | `projets` | Monde ; terres `#303755`, bordures `#182041`, projets `#4361EE` |
| `2_site_web` | Site WordPress (**SVG**) | `projets` | Monde ; terres `#F9F9F9`, bordures `#4361EE` 0,25 px (blanches entre pays colorés), projets `#4361EE` |
| `3_slides_presence` | Template Slides, diapo présence (collègues et bureaux) | `equipe` | Europe + Afrique ; terres `#F1F1F1`, bordures blanches, bureau `#001CA2`, présence `#4361EE` |
| `4_canva` | Flyers Canva (exportés en PDF dans le Drive) | `equipe+projets` | Europe + Afrique ; bureau et présence `#182041`, projets `#4361EE` |
| `5_slides_presence_clair` | Template Slides, diapos présence sur **fond clair** | `equipe` | Comme `3_slides_presence`, mais terres `#CCCCCC` (relevé sur la carte Figma envoyée par la référente le 15/12/2026) |

Décision de l'équipe communication : la carte du site affiche **exactement les mêmes pays** que la carte projets des slides. L'ancienne carte du site (`docs/references/ref_2_site_web.svg`) colorait aussi les États-Unis, la Finlande et les pays de présence : c'est abandonné.

Les légendes (« Bluesquare presence / office ») restent dans les mises en page (Slides, Canva), pas dans les images.

## Projection et cadrages (15/12/2026 : identiques aux cartes Figma)
- **Fond de carte** : `data/monde_figma.geojson`, les 279 formes exactes des cartes Figma d'origine (Natural Earth 1:110m), extraites de `ref_2_site_web.svg` par `scripts/extraire_fond_figma.py`, dans l'ordre de dessin Figma. Pas d'Antarctique. Un pays du Sheet absent de ce fond (petite île) est pris dans Natural Earth 1:50m (`data/ne_50m_admin_0_countries.geojson`).
- **Projection Winkel Tripel**, méridien central 0°, pour toutes les cartes (c'est celle des cartes Figma : écart < 0,001 pixel sur la carte du site).
- **Crimée et Kaliningrad** sont des formes à part de la Russie (comme dans Figma) : elles gardent la couleur des terres, même quand l'Ukraine est colorée.
- Chaque cadrage reprend la taille et la position exactes d'une carte d'origine (relevées par superposition) :

| Cadrage | Carte d'origine | Taille | Superposition (mêmes pays coloriés) |
|---|---|---|---|
| `monde` | `ref_1_slides_projets.png` (étirée de 8 % en hauteur dans Figma, reproduit) | 4675 × 2746 | 99,7 % des pixels |
| `monde_site` | `ref_2_site_web.svg` | 1023 × 555 | 99,7 % |
| `europe_afrique` | `ref_3_slides_presence.png` | 556 × 922 | 98,1 % |
| `europe_afrique_canva` | `ref_4_canva.png` (même dessin, décalé de 4 px, ombre portée) | 735 × 930 | 98,0 % |

  Les écarts restants sont le lissage des bords (moins d'un pixel).
- **Europe + Afrique** : seuls les pays de l'original sont dessinés : Europe sans la Russie (avec Kaliningrad et la Crimée), Afrique, Asie de l'Ouest (Turquie, Caucase, Proche-Orient, péninsule arabique) et Iran. L'**Islande** est agrandie et rapprochée comme dans Figma (ajustement dans `CADRAGES`).
- Bordures : `stroke-linejoin="bevel"`, `stroke-linecap="square"`, comme l'export Figma.

## Références visuelles (`docs/references/`)
- `ref_1_slides_projets.png`, `ref_2_site_web.svg`, `ref_3_slides_presence.png`, `ref_4_canva.png` : cartes actuelles faites à la main dans Figma. Le **style** fait foi ; leurs **listes de pays** ne sont pas fiables (elles divergent entre elles), seul le Sheet fait foi.
- `diapo_footprint_projets.png`, `diapo_presence_bluesquare.png` : les diapos où les cartes sont utilisées (pour la seconde, seule la partie carte est conservée).
- `apercu_prototype.png` : rendu actuel du script, validé par l'équipe communication.

## Données de référence au moment du transfert
- 42 pays projets (dont l'Ukraine, ajoutée à la demande de l'équipe communication).
- 8 bureaux : Belgique, Sénégal, Niger, Burkina Faso, Côte d'Ivoire, Cameroun, RDC, Burundi (Burundi à confirmer).
- Présence : France, Allemagne, Pays-Bas, Portugal, Mali, Guinée, Bénin, Kenya, Zimbabwe (Mali et Guinée à confirmer).
