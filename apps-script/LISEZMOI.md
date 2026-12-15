# Script Google : mise à jour du Drive et du modèle Slides

`Cartes.gs` récupère chaque matin les cartes publiées par GitHub et :

- remplace les PNG du dossier Drive **« Cartes »** en gardant leur identifiant (les liens ne changent pas) ;
- remplace les cartes des **modèles Google Slides** de la liste, repérées par leur texte alternatif `carte:<nom>` ;
- toutes les heures (fonction `mettreAJourPdf`), remplace les **PDF des flyers Canva** dans le Drive : la tâche Canva exporte les PDF et note leur lien dans l'onglet `pdf_canva` du Sheet (statut « à télécharger ») ; le script télécharge chaque PDF et remplace le fichier Drive en gardant son identifiant, puis met le statut à « à jour » (ou « erreur : … »).

Il tourne avec le compte de la personne qui l'installe. Aucun compte de service, aucune clé.

> Seules les **nouvelles** présentations créées depuis la galerie de modèles auront les cartes à jour. Les présentations déjà créées ne changent pas.

## Installation (une seule fois, ≈ 15 minutes)

**Avant** : le workflow GitHub « Cartes » doit avoir publié les cartes au moins une fois. Ouvrez https://viz.bluesquare.org/cartes-bluesquare/ : les cartes doivent s'afficher.

1. **Repérer les cartes dans le modèle Slides.** Ouvrez le modèle (https://docs.google.com/presentation/d/1zHDCkarj0r5PKqWgzj-UA0tCKt3NP3W4pDL6JhsQ_jc/edit). Pour chaque carte : clic droit sur l'image → **Texte alternatif**. Dans la description, tapez le repère correspondant, puis **OK** :
   - diapo « Footprint of 250+ projects » : `carte:1_slides_projets`
   - diapo présence (collègues et bureaux) : `carte:3_slides_presence`
   - diapo présence sur fond clair (terres gris foncé) : `carte:5_slides_presence_clair`
   - et, si le modèle les contient : `carte:2_site_web` (carte du site) ou `carte:4_canva` (carte du flyer)

   Vous pouvez écrire une vraie description avant le repère, par exemple « Carte des pays où Bluesquare travaille. carte:1_slides_projets ».
2. **Créer le script.** Allez sur https://script.google.com → **Nouveau projet**. Renommez-le « Cartes Bluesquare ».
3. **Copier le code.** Effacez le contenu de `Code.gs` et collez celui de [`Cartes.gs`](Cartes.gs).
4. **Activer le service Drive.** Dans la colonne de gauche : **Services** (+) → **Drive API** → **Ajouter**.
5. **Enregistrer** (icône disquette). Les identifiants du dossier Drive « Cartes » et du modèle « cartes » sont déjà dans le code (`DOSSIER_CARTES_ID`, `MODELES_SLIDES_IDS`).
6. **Premier lancement.** Choisissez la fonction `forcerMiseAJour` dans la liste en haut, puis **Exécuter**. Google demande d'autoriser le script : choisissez votre compte et acceptez. Le journal en bas doit indiquer « Mise à jour terminée ». Vérifiez le dossier Drive et le modèle Slides.
7. **Programmer chaque matin.** Choisissez la fonction `installerDeclencheur`, puis **Exécuter**. Le script tournera ensuite chaque jour vers 6 h (heure de Paris), après le workflow GitHub de la nuit, et vérifiera toutes les heures s'il y a des PDF Canva à remplacer. Après chaque nouvelle version du code, relancez `installerDeclencheur` : il remplace les anciens déclencheurs sans créer de doublon. La première fois, Google demande une autorisation de plus (accès au Sheet) : acceptez.

## Ajouter un autre modèle Slides

1. Dans ce modèle, posez le texte alternatif `carte:<nom>` sur chaque carte (étape 1).
2. Dans le script, ajoutez son identifiant (partie de l'adresse entre `/d/` et `/edit`) à la liste `MODELES_SLIDES_IDS`, entre apostrophes, suivi d'une virgule. Enregistrez.
3. Lancez `forcerMiseAJour` une fois pour le mettre à jour tout de suite.

Vous devez avoir les droits d'édition sur ce modèle.

## PDF des flyers Canva

L'onglet `pdf_canva` du Sheet (non publié) liste les flyers dont le PDF est tenu à jour : `nom`, `design_id` (identifiant Canva, dans l'adresse après `/design/`), `fichier_drive_id` (identifiant du PDF dans le Drive, entre `/d/` et `/view`). Les autres colonnes sont remplies automatiquement. Pour ajouter un flyer : une ligne de plus (le design doit aussi être dans la liste de la tâche Canva, voir `docs/tache-canva.md`). Le fichier Drive doit déjà exister et être un PDF : le script ne remplace jamais un autre type de fichier.

## Au quotidien

Rien à faire. Si le script échoue, Google envoie un e-mail à la personne qui l'a installé. Pour relancer à la main : ouvrir le script → fonction `forcerMiseAJour` → **Exécuter**.

## Si la personne qui l'a installé quitte Bluesquare

Les cartes déjà en place restent (les images sont copiées dans Drive et dans le modèle, pas liées). Seules les mises à jour s'arrêtent. Une autre personne refait simplement les étapes 2 à 7. Elle doit avoir les droits d'édition sur le dossier « Cartes » et sur le modèle.
