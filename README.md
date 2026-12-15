# Cartes pays Bluesquare

Ce dépôt fabrique automatiquement les cartes « pays où nous travaillons » de Bluesquare à partir d'**un seul Google Sheet**. Vous modifiez le Sheet, les cartes se mettent à jour partout.

---

## 1. Modifier les pays (la seule chose à faire au quotidien)

Ouvrez le Google Sheet :
https://docs.google.com/spreadsheets/d/13kvDS7KkNTK3dwobGDuGsjX5GujeCKgxbyrl4vsE4yA/edit

> ⚠️ **Les onglets `pays` et `cartes` sont publiés sur le web** (Fichier → Partager → Publier sur le web) : c'est ainsi que la mise à jour automatique les lit, sans compte Google. Toute personne qui a le lien peut les lire. **N'y mettez jamais d'information confidentielle.** Si besoin, utilisez un autre onglet : il n'est pas publié. Ne désactivez pas la publication et ne la restreignez pas aux comptes Bluesquare : les cartes ne se mettraient plus à jour.
>
> Une modification du Sheet est visible par la mise à jour automatique au bout de **5 minutes environ**.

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

### Onglet `cartes` : réglages des cartes

Couleurs, cadrage, taille… **N'y touchez pas** sans en parler à la personne qui maintient ce dépôt : c'est le style validé des cartes.

---

## 2. Quand les cartes se mettent-elles à jour ?

- **Automatiquement chaque nuit** : GitHub fabrique les cartes vers 4 h du matin, heure de Paris (5 h en été), et met à jour le site web. Vers 6 h, un script Google met à jour le Drive et les modèles Slides. À 7 h 13, une tâche Claude remplace la carte dans les designs Canva et exporte les PDF des flyers ; le script Google remplace ces PDF dans le Drive dans l'heure qui suit.
- **À la demande** : voir ci-dessous.
- Si rien n'a changé dans le Sheet, rien n'est republié.

### Relancer la mise à jour à la main

1. Allez sur la page GitHub de ce dépôt, onglet **Actions**.
2. Dans la colonne de gauche, cliquez sur **Cartes**.
3. Cliquez sur le bouton **Run workflow** (à droite), puis à nouveau sur **Run workflow**.
   La case « Republier même si les cartes n'ont pas changé » sert seulement en cas de souci : laissez-la décochée.
4. Attendez 3 à 5 minutes : une coche verte ✅ = tout s'est bien passé (le Drive et le modèle Slides suivront le lendemain matin ; pour les mettre à jour tout de suite, voir [apps-script/LISEZMOI.md](apps-script/LISEZMOI.md), « Au quotidien »). Une croix rouge ❌ = cliquez dessus pour lire le message d'erreur (il est en français et indique quoi corriger dans le Sheet).

---

## 3. Où arrivent les cartes ?

| Carte | Où | Mise à jour |
|---|---|---|
| `1_slides_projets` | Template Google Slides, diapo « Footprint of 250+ projects » | Automatique (le matin) |
| `2_site_web` | Site web Bluesquare, depuis l'adresse fixe https://viz.bluesquare.org/cartes-bluesquare/2_site_web.svg | Automatique (≈ 10 min de délai) |
| `3_slides_presence` | Template Google Slides, diapo présence (collègues et bureaux) | Automatique (le matin) |
| `4_canva` | Flyers Canva (7 designs) et leurs PDF dans le Drive | Automatique (le matin), voir § 4 |
| `5_slides_presence_clair` | Template Google Slides, diapos présence sur fond clair (terres plus foncées) | Automatique (le matin) |

Les cartes (PNG transparents) sont aussi déposées dans le dossier Google Drive **« Cartes »**. Les fichiers sont remplacés sur place : leurs liens ne changent jamais.

Toutes les cartes (PNG et SVG) sont visibles sur https://viz.bluesquare.org/cartes-bluesquare/ : ces adresses ne changent jamais. (L'ancienne adresse https://blsq.github.io/cartes-bluesquare/ y redirige.)

> ⚠️ **Google Slides** : seules les **nouvelles** présentations créées depuis la galerie de modèles auront les cartes à jour. Les présentations déjà créées ne changent pas.

---

## 4. Canva et PDF des flyers (automatique)

Une **tâche programmée Claude** (compte de la référente, connecteurs Canva et Google Sheets) tourne chaque matin à 7 h 13. Si la carte a changé, elle :

1. remplace la carte dans les 7 designs Canva (repérée par son texte alternatif exact : « Carte des pays où Bluesquare travaille » ou « Map of the countries where Bluesquare works ») ;
2. exporte en PDF qualité impression les flyers listés dans l'onglet `pdf_canva` du Sheet (non publié), et y note le lien du PDF.

Le script Google (fonction `mettreAJourPdf`, toutes les heures) télécharge ces PDF et remplace les fichiers du Drive en gardant leur identifiant. La colonne « statut » de `pdf_canva` indique « à jour » ou l'erreur rencontrée.

- **Ajouter un design Canva** : poser le texte alternatif exact sur l'image de la carte, puis ajouter l'identifiant du design aux consignes de la tâche ([docs/tache-canva.md](docs/tache-canva.md)).
- **Tenir à jour le PDF d'un autre flyer** : ajouter une ligne dans `pdf_canva` (nom, identifiant Canva, identifiant du PDF dans le Drive).
- **Si la tâche ne tourne plus** (compte désactivé) : la recréer avec [docs/tache-canva.md](docs/tache-canva.md). En attendant, à la main : ouvrir le flyer → clic sur la carte → **Remplacer** → Google Drive → dossier **Cartes** → `4_canva.png`, puis **Partager → Télécharger → PDF** et remplacer le PDF dans le Drive.

---

## 5. Pour la personne qui maintient le dépôt

- Générer les cartes en local :
  ```bash
  pip install -r requirements.txt
  playwright install chromium
  python scripts/generer_cartes.py                 # lit les onglets du Google Sheet publiés sur le web
  python scripts/generer_cartes.py --source csv    # lit config/*.csv, sans réseau
  ```
  Les fichiers arrivent dans `sortie/`. Options utiles : `--verifier` (contrôle les données sans rien générer), `--sans-png` (SVG seulement, sans navigateur).
- Si le Sheet contient une erreur (onglet ou colonne manquant, code pays inconnu ou en double, valeur sans couleur…), le script s'arrête **sans rien générer** et indique l'onglet, la ligne et quoi corriger.
- Tests (hors ligne) : `python -m unittest discover tests`
- Lecture du Sheet : par défaut, les liens « Publier sur le web » (CSV) des onglets `pays` et `cartes`, définis dans `scripts/generer_cartes.py` (ou variables `CARTES_CSV_PAYS` / `CARTES_CSV_CARTES`). Aucun compte Google. L'accès par compte de service (`--source sheet`, `docs/acces-google.md`) reste possible mais n'est pas utilisé.
- Mise à jour automatique : `.github/workflows/cartes.yml` (chaque nuit à 3 h UTC + bouton manuel). Les cartes sont publiées sur **GitHub Pages** (à activer une fois : *Settings → Pages → Source : GitHub Actions*), avec `empreinte.txt`. Les cartes ne sont republiées que si l'empreinte des SVG diffère de `etat/empreinte.txt` (fichier mis à jour par le workflow lui-même). Les cartes de chaque exécution sont téléchargeables 30 jours (section « Artifacts » de l'exécution). **Première publication** après l'ajout d'une destination : lancer le workflow avec « Republier… » coché.
- Drive, modèles Slides et PDF des flyers : script Google `apps-script/Cartes.gs`, qui tourne avec le compte de la personne qui l'a installé (voir [apps-script/LISEZMOI.md](apps-script/LISEZMOI.md)).
- Canva : tâche programmée Claude, consignes complètes dans [docs/tache-canva.md](docs/tache-canva.md).
- Spécification détaillée : `docs/specification.md`. Consignes de développement : `CLAUDE.md`.
- Aucun secret (clé de compte de service, jeton) ne doit être déposé dans ce dépôt : ils vont dans les secrets GitHub ou les propriétés Apps Script.
