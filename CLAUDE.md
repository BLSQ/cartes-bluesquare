# CLAUDE.md — Synchronisation des cartes pays Bluesquare

Tu es le développeur de ce projet. La personne qui te le confie est **la référente** du projet (équipe communication de Bluesquare). Elle n'est pas développeuse : explique-lui en français, simplement, chaque action qu'elle doit faire elle-même (accès, secrets, réglages), une à la fois, et vérifie avec elle avant toute action irréversible.

## 1. Le problème

Bluesquare affiche des cartes « pays où nous travaillons » à 4 endroits. Jusqu'ici, la référente les mettait à jour dans Figma puis les recopiait à la main partout. Elles ne sont plus cohérentes entre elles.

## 2. L'objectif

**Une seule source de vérité : un Google Sheet.** Quand la référente modifie une case, les 4 cartes sont régénérées et poussées automatiquement vers leurs destinations, sans action de sa part (sauf Canva, voir § 5.4).

- Google Sheet source : https://docs.google.com/spreadsheets/d/13kvDS7KkNTK3dwobGDuGsjX5GujeCKgxbyrl4vsE4yA/edit
  - ID : `13kvDS7KkNTK3dwobGDuGsjX5GujeCKgxbyrl4vsE4yA`
  - Onglets attendus : `pays` et `cartes` (même structure que `config/pays.csv` et `config/cartes.csv`). Vérifie-le au premier accès : la référente a importé le fichier elle-même.

## 3. Ce qui existe déjà (prototype fonctionnel)

```
config/pays.csv        instantané de l'onglet « pays »   (46 pays)
config/cartes.csv      instantané de l'onglet « cartes » (5 cartes depuis le 15/12/2026)
data/monde_figma.geojson                fond de carte : formes exactes des cartes Figma (Natural Earth 1:110m)
data/ne_50m_admin_0_countries.geojson   Natural Earth 1:50m, repli pour un pays absent du fond Figma
scripts/generer_cartes.py               génère SVG + PNG transparents (PNG via Playwright/Chromium)
docs/references/       cartes actuelles à reproduire + aperçu du prototype
docs/specification.md  spécification détaillée des cartes et du modèle de données
```

`python scripts/generer_cartes.py [dossier_sortie]` fonctionne déjà et produit dans `sortie/` :
`1_slides_projets`, `2_site_web`, `3_slides_presence`, `4_canva` (chacune en `.svg` et `.png`).
Le rendu a été validé visuellement par la référente (voir `docs/references/apercu_prototype.png`). **Ne change ni le style ni les données sans son accord.**

Lis `docs/specification.md` avant de coder.

## 4. Architecture cible

```
Google Sheet (pays, cartes)
        │  lu par un compte de service Google (lecture seule)
        ▼
GitHub Actions — chaque nuit + bouton manuel (workflow_dispatch)
  scripts/generer_cartes.py  →  4 SVG + 4 PNG
        │
        ├─► Site WordPress : fichiers publiés à une URL fixe (§ 5.1)
        ├─► Google Drive, dossier « Cartes » : PNG remplacés en gardant le même ID (§ 5.2)
        │        │
        │        └─► Template Google Slides : Apps Script qui remplace les images (§ 5.3)
        └─► Canva : étape manuelle restante (§ 5.4)
```

Une alternative à GitHub Actions est un pipeline **OpenHEXA**, la plateforme de données de Bluesquare. Ne la propose que si GitHub n'est pas possible.

## 5. Tâches (dans l'ordre)

### Tâche 0 — Dépôt
- Crée un dépôt GitHub **privé** dans l'organisation de Bluesquare (demande à la référente laquelle et qui peut le créer) et pousse ce dossier.
- Ajoute un `README.md` en français, destiné à la référente : comment modifier le Sheet, comment relancer la mise à jour à la main, où arrivent les cartes.

### Tâche 1 — Lire le Google Sheet
- Remplace la lecture de `config/*.csv` par la lecture des onglets `pays` et `cartes` via l'API Google Sheets, avec un **compte de service** (clé JSON dans le secret GitHub `GOOGLE_SERVICE_ACCOUNT_JSON`).
- Garde les CSV comme repli local (`--source csv`) pour les tests hors ligne.
- Validation à ajouter, et faire échouer le workflow avec un message clair si :
  - un code pays n'existe pas dans le GeoJSON (le script l'avertit déjà) ;
  - une valeur n'a pas de couleur définie dans l'onglet `cartes` ;
  - un onglet ou une colonne attendue manque.
- La référente devra partager le Sheet en **lecteur** avec l'adresse e-mail du compte de service. Guide-la pour créer le compte de service (Google Cloud Console), ou demande-lui qui gère Google Cloud chez Bluesquare.

### Tâche 2 — Workflow GitHub Actions
- `.github/workflows/cartes.yml` : déclencheurs `schedule` (chaque nuit, ex. 3 h UTC) et `workflow_dispatch`.
- Python 3.12, `pip install -r requirements.txt`, `playwright install --with-deps chromium`.
- Ne republie rien si les cartes générées sont identiques à la version précédente (compare un hash des SVG) : ça évite des modifications inutiles dans Drive et Slides.
- Optionnel, à proposer à la référente : un bouton dans le Sheet (menu Apps Script « Mettre à jour les cartes ») qui déclenche le workflow via l'API GitHub (`workflow_dispatch`). Il faut alors un jeton GitHub à portée minimale, stocké dans les propriétés du script et jamais dans le code.

### Tâche 3 (§ 5.1) — Site WordPress : URL fixe
Le site doit afficher `2_site_web.svg` depuis une **URL qui ne change jamais**.
- Option A (recommandée) : GitHub Pages. Attention, Pages sur un dépôt privé exige un plan GitHub payant. Sinon, publie **uniquement le dossier de sortie** dans un petit dépôt public séparé : les pays sont déjà publics sur le site, ce n'est pas une donnée sensible. Fais valider ce choix par la référente.
- Option B : dépôt direct sur l'hébergement WordPress (SFTP vers `wp-content/uploads/cartes/`). Cette option demande les accès de l'hébergeur.
- Explique ensuite à la référente comment remplacer, **une seule fois**, la carte actuelle du site par un bloc Image (ou HTML) pointant vers cette URL. Prévois un texte alternatif. Le cache GitHub Pages est d'environ 10 min ; c'est acceptable.

### Tâche 4 (§ 5.2) — Google Drive
- Dossier « Cartes » (la référente fournit l'ID ; partagé en **éditeur** avec le compte de service).
- Les 4 PNG (et les SVG si utile) doivent **garder le même ID de fichier** d'une mise à jour à l'autre : utilise `files.update` avec un nouveau contenu, jamais supprimer puis recréer. Les liens et les usages existants restent ainsi valides.
- Attention : un compte de service n'a pas de quota de stockage propre. Fais créer les fichiers une première fois par la référente (ou utilise un Drive partagé), puis le compte de service met à jour leur contenu. Vérifie que ça fonctionne.

### Tâche 5 (§ 5.3) — Template Google Slides (galerie de modèles)
- Le template est dans la galerie de modèles Google Workspace de Bluesquare. Demande à la référente l'ID du fichier et vérifie qu'elle (ou le compte qui déploie le script) a les droits d'**édition**.
- Écris un Apps Script (dans `apps-script/`, déployé sur le template ou en script autonome) qui :
  1. parcourt toutes les images du template ;
  2. repère celles dont le **texte alternatif** contient `carte:<nom>` (ex. `carte:1_slides_projets`, `carte:3_slides_presence`) ;
  3. les remplace par le PNG correspondant du dossier Drive, en conservant position et taille (`Image.replace(blob, false)` : vérifie le comportement exact) ;
  4. tourne via un déclencheur horaire quotidien **après** le workflow (ex. 6 h Europe/Paris).
- Seules les **nouvelles** présentations créées depuis la galerie auront les cartes à jour : les copies existantes ne changent pas. Dis-le clairement à la référente.
- Donne à la référente la marche à suivre pour poser le texte alternatif (clic droit sur l'image → Texte alternatif) sur chaque carte du template.
- Optionnel, à proposer : mettre aussi à jour la liste textuelle des pays par région de la diapo « Footprint of 250+ projects » (voir `docs/references/diapo_footprint_projets.png`) à partir de la colonne `region` du Sheet. Les noms y sont en anglais : il faudrait alors une colonne `pays_en` dans le Sheet.

### Tâche 6 (§ 5.4) — Canva (manuel)
Bluesquare a **Canva Pro**. Le remplacement automatique d'une image dans un design existant (autofill) demande Canva Enterprise, donc **pas d'automatisation ici**. Rédige dans le README la procédure manuelle : ouvrir le flyer → clic sur la carte → Remplacer → Google Drive → dossier Cartes → `4_canva.png` → exporter en PDF vers le Drive.

### Tâche 7 — Recette
- Lance le workflow à la main ; vérifie les 4 destinations.
- Test de bout en bout avec la référente : elle ajoute un pays fictif dans le Sheet → la carte change partout après le déclenchement manuel → elle le retire.
- Compare chaque sortie avec `docs/references/` (mêmes couleurs, même cadrage, aucune bulle ni marqueur).

## 6. Contraintes

- Les secrets (clé du compte de service, jetons) vont **uniquement** dans les secrets GitHub ou les propriétés Apps Script, jamais dans le dépôt.
- Ne supprime jamais un fichier Drive, une image du template ou un fichier WordPress existant sans l'accord explicite de la référente.
- Les cartes n'ont **pas de bulle « N »** ni de marqueur : le code le supporte encore (colonnes `marqueur_*`), mais elles restent vides.
- Langue : messages, README et commentaires en français.
- Toujours écrire « Apache Superset », jamais « Superset » seul, si le produit est mentionné.

## 7. Points encore ouverts (à confirmer avec la référente, ne pas trancher seul)

1. ~~Mali et Guinée~~ : réglé le 15/12/2026, « présence » (la référente renvoie aux dernières cartes Figma : `ref_3_slides_presence.png` les montre en présence ; seule l'ancienne carte Canva différait).
2. ~~Burundi~~ : réglé le 15/12/2026, « bureau » (même source).
3. ~~Hébergement de l'URL fixe du site~~ : réglé, GitHub Pages (voir § 8).
4. ~~Qui crée le compte de service Google et le dépôt GitHub~~ : réglé, plus de compte de service (voir § 8) ; dépôt créé.

## 8. Décisions prises

- **Accès Google : sans Google Cloud ni compte de service** (décision de la référente, 30/11/2026 ; remplace l'option « fédération d'identité » du 24/11, qui demandait un admin Google Cloud). Cela remplace les § 4, tâche 1 (lecture), tâche 4 et tâche 5 (déploiement) sur ce point :
  - **Lecture du Sheet** : les onglets `pays` et `cartes` sont **publiés sur le web en CSV** (publication limitée à ces deux onglets, non restreinte au domaine, republication automatique). Liens dans `scripts/generer_cartes.py` (`LIENS_PUBLIES`), source par défaut `--source publie`. La référente a validé que ces données sont publiques ; ne jamais y ajouter de donnée confidentielle. `--source sheet` (compte de service, `docs/acces-google.md`) reste dans le code mais n'est pas utilisé.
  - **Site web (tâche 3)** : option A, **GitHub Pages** sur ce dépôt public (`https://blsq.github.io/cartes-bluesquare/<carte>.svg|png`, plus `empreinte.txt`). Pages doit être activé une fois (*Settings → Pages → Source : GitHub Actions*).
  - **Drive et Slides (tâches 4 et 5)** : un seul Apps Script, `apps-script/Cartes.gs`, qui tourne **avec le compte de la référente** (déclencheur quotidien 6 h Europe/Paris). Il télécharge les PNG depuis GitHub Pages, met à jour les fichiers du dossier « Cartes » avec `Drive.Files.update` (même ID ; il les crée s'ils manquent) et remplace les images `carte:<nom>` du modèle Slides. Mode d'emploi : `apps-script/LISEZMOI.md`. Si son compte disparaît, les cartes en place restent ; seules les mises à jour s'arrêtent. Recommandé : Sheet et dossier « Cartes » dans un Drive partagé.
- **Auteur des commits** : compte GitHub `lrenault-blsqr`, avec son adresse masquée (jamais l'adresse professionnelle, le dépôt est public). ID numérique : 360715966, donc `git config user.email "360715966+lrenault-blsqr@users.noreply.github.com"` (et `user.name lrenault-blsqr`) avant tout commit.
- **Dépôt** : https://github.com/BLSQ/cartes-bluesquare (public, premier push le 30/11/2026 par la référente, depuis son Mac). Le contenu a été nettoyé avant publication : pas de nom ni d'e-mail personnel, diapo « présence » recadrée sur la carte. Les sessions Claude n'ont pas pu pousser (compte GitHub non relié) : on lui prépare un fichier `.bundle` et elle pousse depuis le Terminal avec un jeton classique (portées `repo` + `workflow`, 7 jours, supprimé après usage ; l'organisation BLSQ refuse les jetons « fine-grained »).
- **Bordures de la carte du site** (15/12/2026, à la demande de la référente) : colonne facultative `couleur_bordure_coloree` dans l'onglet `cartes` (vide = `couleur_bordure`). `#FFFFFF` pour `2_site_web`, comme la carte Figma d'origine ; les 3 autres cartes sont inchangées.
- **5e carte `5_slides_presence_clair`** (15/12/2026, demande de la référente) : comme `3_slides_presence`, pour les diapos sur fond clair, avec des terres `#CCCCCC` (relevé sur sa carte Figma). Le workflow publie `cartes.txt` (liste des cartes) : le script Google et la page d'accueil de GitHub Pages la lisent, donc une carte ajoutée dans l'onglet `cartes` est prise en compte sans toucher au code.
- **Cartes identiques aux originaux Figma** (15/12/2026, demande de la référente : « exactement les mêmes cartes, même taille… en couleur comme en formes comme en bordures ») : les cartes Figma sont en Winkel Tripel sur Natural Earth 1:110m. Le fond `data/monde_figma.geojson` reprend leurs formes exactes (extraites de `ref_2_site_web.svg`), chaque cadrage leur taille et leur position (`docs/specification.md`). Nouveaux cadrages `monde_site` (carte 2) et `europe_afrique_canva` (carte 4), colonne facultative `ombre` (ombre portée de la carte Canva). Largeurs : 2338 (PNG 4676 × 2746 comme l'original), 1023, 556, 735, 556 ; épaisseurs 0,9 / 0,25 / 1,75 / 1,75 / 1,75. Superposition avec les originaux : 98 à 99,7 % des pixels. Crimée et Kaliningrad dessinées à part de la Russie, sans couleur, comme dans Figma (la Crimée n'est donc pas coloriée avec l'Ukraine : la référente peut demander le contraire). L'Islande est agrandie et déplacée comme dans Figma. La carte 5 suit la carte 3 (pas d'original fourni). Ordre de mise en service : pousser le code **puis** mettre à jour l'onglet `cartes` (l'ancien code refuserait les nouveaux cadrages).
- **Contour de la carte Canva** (15/12/2026, demande de la référente, d'après le PDF « About Bluesquare 2026 ») : colonne facultative `contour` dans l'onglet `cartes`, « #RRGGBB épaisseur ». `#959292 3.3` pour `4_canva` : un trait gris autour des terres, à l'extérieur du liseré blanc, mesuré sur l'ancienne image des flyers. Les autres cartes sont inchangées.
- **Canva automatisé** (15/12/2026) : une tâche programmée Claude (compte de la référente, connecteur Canva) remplace chaque matin la carte des 7 designs Canva si l'empreinte a changé ; consignes dans `docs/tache-canva.md`. Les images de carte sont repérées par leur texte alternatif « Carte des pays où Bluesquare travaille » / « Map of the countries where Bluesquare works ». Canva importe depuis `https://viz.bluesquare.org/cartes-bluesquare/` : `blsq.github.io` y redirige et Canva ne suit pas les redirections. Remplace la procédure manuelle de la tâche 6.
- **PDF des flyers Canva** (15/12/2026, demande de la référente : remplacement automatique) : la tâche Canva exporte en PDF qualité impression (`export_quality: pro`, toutes les pages) les designs de l'onglet `pdf_canva` du Sheet (non publié) dont l'empreinte a changé, et y écrit le lien d'export (valable environ 3 h) avec le statut « à télécharger ». `mettreAJourPdf` (Cartes.gs, déclencheur horaire) télécharge le PDF et remplace le fichier Drive avec `Drive.Files.update` (même ID ; refuse un fichier qui n'est pas un PDF). La tâche a besoin du connecteur Google Sheets en plus de Canva. Flyers : About Blsqr Eng (DAHE9ZLUKCc), About Blsqr Fr (DAHE8XDRIYE), Côte d'Ivoire (DAGtQOzDCNs), dossier Drive `177IQ1hXBiC1K_AXPYFxojFZ9mB3vKKOH`.
- **Drive partagé** : le Sheet et le dossier « Cartes » ont été déplacés dans un Drive partagé Bluesquare le 15/12/2026 (même ID).
- **Identifiants Google** (publics dans ce dépôt, sans risque : l'accès reste contrôlé par Google) : dossier Drive « Cartes » `196WkVcJCHV9YHmvZmLMomfcGy6c6gWaB` ; modèle Slides « cartes » `1zHDCkarj0r5PKqWgzj-UA0tCKt3NP3W4pDL6JhsQ_jc`. Modèles de la galerie ajoutés le 15/12/2026 : `1OByE3anuIrZ4h7DEyh0Yg58nNaNY-_5_zKCoY1939iw`, `1QqH3bwQfJOMK7upynfUlm9-miFxecaohRETdeN-tz48` (fichiers d'origine, plusieurs cartes chacun), puis 10 autres le même jour (liste dans `apps-script/Cartes.gs`) ; la référente y a recopié les cartes déjà redimensionnées (copier-coller : le texte alternatif suit). Un fichier inaccessible n'empêche plus la mise à jour des autres. `MODELES_SLIDES_IDS` est une liste. Ne jamais ouvrir un modèle depuis la galerie pour le modifier : cela crée une copie. Le connecteur Google Drive des sessions Claude n'a pas le droit de lire ces fichiers (« Insufficient Permission ») ; le connecteur Google Sheets peut lire et écrire le Sheet.
- **WordPress** : un connecteur Claude existe (site www.bluesquarehub.com, compte administrateur de la référente), mais il ne gère que les articles et les médias, pas les **pages** : le remplacement de la carte du site (accueil, page « Company ») se fait à la main dans l'éditeur. Le site n'est pas joignable depuis les sessions Claude (réseau).
- **Workflow « Cartes »** : mis en pause (*Disable workflow*) le 30/11/2026, en attendant la fin de l'installation. Réactivé le 30/11/2026 ; premier lancement réussi, cartes publiées sur GitHub Pages.
