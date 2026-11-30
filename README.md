# Cartes pays Bluesquare

Ce dépôt fabrique automatiquement les 4 cartes « pays où nous travaillons » de Bluesquare à partir d'**un seul Google Sheet**. Vous modifiez le Sheet, les cartes se mettent à jour partout.

> 🚧 **Mise en place en cours.** Certaines étapes ci-dessous (lecture du Sheet, mise à jour automatique, Drive, Slides, site) sont en cours de construction. Ce document sera complété au fur et à mesure.

---

## 1. Modifier les pays (la seule chose à faire au quotidien)

Ouvrez le Google Sheet :
https://docs.google.com/spreadsheets/d/13kvDS7KkNTK3dwobGDuGsjX5GujeCKgxbyrl4vsE4yA/edit

### Onglet `pays` : une ligne par pays

| Colonne | Que mettre |
|---|---|
| `pays` | Le nom du pays en français (pour vous repérer, il n'est pas affiché sur les cartes) |
| `code` | Le code à 3 lettres du pays (voir l'encadré ci-dessous) |
| `region` | La région (ex. « Afrique de l'Ouest ») |
| `projets` | `X` si Bluesquare a des projets dans ce pays, sinon laisser vide |
| `equipe` | `bureau`, `présence` (des collègues sans bureau), ou vide |

- **Ajouter un pays** : ajoutez une ligne et remplissez au minimum `pays`, `code` et `projets` et/ou `equipe`.
- **Retirer un pays** : videz ses cases `projets` et `equipe` (ou supprimez la ligne).
- Majuscules / minuscules : peu importe.

> ℹ️ **Le code pays** suit la liste « Natural Earth » (ADM0_A3). C'est presque toujours le code ISO habituel (`SEN` pour le Sénégal, `COD` pour la RDC…), avec quelques exceptions, par exemple `SDS` pour le Soudan du Sud. Si un code est faux, la mise à jour s'arrête et un message vous dit lequel corriger.

### Onglet `cartes` : réglages des 4 cartes

Couleurs, cadrage, taille… **N'y touchez pas** sans en parler à la personne qui maintient ce dépôt : c'est le style validé des cartes.

---

## 2. Quand les cartes se mettent-elles à jour ?

- **Automatiquement chaque nuit** (vers 4 h du matin, heure de Paris ; 5 h en été).
- **À la demande** : voir ci-dessous.
- Si rien n'a changé dans le Sheet, rien n'est republié.

### Relancer la mise à jour à la main

1. Allez sur la page GitHub de ce dépôt, onglet **Actions**.
2. Dans la colonne de gauche, cliquez sur **Cartes**.
3. Cliquez sur le bouton **Run workflow** (à droite), puis à nouveau sur **Run workflow**.
   La case « Republier même si les cartes n'ont pas changé » sert seulement en cas de souci : laissez-la décochée.
4. Attendez 3 à 5 minutes : une coche verte ✅ = tout s'est bien passé. Une croix rouge ❌ = cliquez dessus pour lire le message d'erreur (il est en français et indique quoi corriger dans le Sheet).

---

## 3. Où arrivent les cartes ?

| Carte | Où | Mise à jour |
|---|---|---|
| `1_slides_projets` | Template Google Slides, diapo « Footprint of 250+ projects » | Automatique (le matin) |
| `2_site_web` | Site web Bluesquare | Automatique (≈ 10 min de délai) |
| `3_slides_presence` | Template Google Slides, diapo présence (collègues et bureaux) | Automatique (le matin) |
| `4_canva` | Flyers Canva | **Manuelle**, voir § 4 |

Les 4 cartes (PNG transparents, et SVG) sont aussi déposées dans le dossier Google Drive **« Cartes »**. Les fichiers sont remplacés sur place : leurs liens ne changent jamais.

> ⚠️ **Google Slides** : seules les **nouvelles** présentations créées depuis la galerie de modèles auront les cartes à jour. Les présentations déjà créées ne changent pas.

---

## 4. Canva (étape manuelle)

Canva ne permet pas de remplacer une image automatiquement avec notre abonnement (Canva Pro). Après une modification du Sheet, pour chaque flyer :

1. Ouvrez le flyer dans Canva.
2. Cliquez sur la carte → **Remplacer**.
3. Choisissez **Google Drive** → dossier **Cartes** → `4_canva.png`.
4. Vérifiez la mise en page, puis **Partager → Télécharger → PDF** et déposez le PDF dans le Drive.

---

## 5. Pour la personne qui maintient le dépôt

- Générer les cartes en local :
  ```bash
  pip install -r requirements.txt
  playwright install chromium
  python scripts/generer_cartes.py                 # lit le Google Sheet (accès : voir docs/acces-google.md)
  python scripts/generer_cartes.py --source csv    # lit config/*.csv, sans réseau
  ```
  Les fichiers arrivent dans `sortie/`. Options utiles : `--verifier` (contrôle les données sans rien générer), `--sans-png` (SVG seulement, sans navigateur).
- Si le Sheet contient une erreur (onglet ou colonne manquant, code pays inconnu ou en double, valeur sans couleur…), le script s'arrête **sans rien générer** et indique l'onglet, la ligne et quoi corriger.
- Tests (hors ligne) : `python -m unittest discover tests`
- Mise à jour automatique : `.github/workflows/cartes.yml` (chaque nuit à 3 h UTC + bouton manuel). Les cartes ne sont republiées que si l'empreinte des SVG diffère de `etat/empreinte.txt` (fichier mis à jour par le workflow lui-même). Les cartes de chaque exécution sont téléchargeables 30 jours (section « Artifacts » de l'exécution). **Première publication** après l'ajout d'une destination : lancer le workflow avec « Republier… » coché.
- Spécification détaillée : `docs/specification.md`. Consignes de développement : `CLAUDE.md`.
- Aucun secret (clé de compte de service, jeton) ne doit être déposé dans ce dépôt : ils vont dans les secrets GitHub ou les propriétés Apps Script.
