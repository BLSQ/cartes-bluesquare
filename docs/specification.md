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
| `cadrage` | `monde`, `europe_afrique` ou `afrique` (emprises définies dans `CADRAGES` du script) |
| `fond` | `transparent` ou une couleur |
| `couleur_terre` | Pays non colorés |
| `couleur_bordure`, `epaisseur_bordure` | Frontières |
| `couleur_bordure_coloree` | Facultatif : frontières des pays colorés (vide = `couleur_bordure`). Blanc sur la carte du site, comme la carte Figma d'origine |
| `couleurs` | Correspondance valeur → couleur, ex. `bureau=#001CA2;présence=#4361EE`. `*=#…` = toute valeur non vide |
| `largeur_px` | Largeur du SVG ; le PNG est rendu en ×2 |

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

## Projection et cadrages
- Antarctique exclu partout. La Crimée est dessinée avec l'Ukraine (comme sur les cartes Figma).
- `monde` : projection de Miller (cylindrique), lon −170 → 190 (l'extrême est de la Russie et les Fidji sont recollés à droite), lat −57 → 83.
- `europe_afrique` : projection **Winkel Tripel**, emprise projetée dans `CADRAGES_WINKEL`, calée sur `ref_3_slides_presence.png` (95 % de recouvrement, 15/12/2026). Seuls les pays de l'original sont dessinés (`PAYS_DESSINES`) : Europe sans la Russie (Kaliningrad gardé), Afrique, Asie de l'Ouest (Moyen-Orient, Caucase) et Iran. L'Islande, déplacée à la main dans Figma, reste à sa place réelle.
- `afrique` : lon −26 → 62, lat −37 → 44 (non utilisé actuellement).

## Références visuelles (`docs/references/`)
- `ref_1_slides_projets.png`, `ref_2_site_web.svg`, `ref_3_slides_presence.png`, `ref_4_canva.png` : cartes actuelles faites à la main dans Figma. Le **style** fait foi ; leurs **listes de pays** ne sont pas fiables (elles divergent entre elles), seul le Sheet fait foi.
- `diapo_footprint_projets.png`, `diapo_presence_bluesquare.png` : les diapos où les cartes sont utilisées (pour la seconde, seule la partie carte est conservée).
- `apercu_prototype.png` : rendu actuel du script, validé par l'équipe communication.

## Données de référence au moment du transfert
- 42 pays projets (dont l'Ukraine, ajoutée à la demande de l'équipe communication).
- 8 bureaux : Belgique, Sénégal, Niger, Burkina Faso, Côte d'Ivoire, Cameroun, RDC, Burundi (Burundi à confirmer).
- Présence : France, Allemagne, Pays-Bas, Portugal, Mali, Guinée, Bénin, Kenya, Zimbabwe (Mali et Guinée à confirmer).
