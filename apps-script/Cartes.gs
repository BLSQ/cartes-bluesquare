/**
 * Cartes pays Bluesquare : mise à jour du dossier Drive « Cartes » et du modèle Google Slides.
 *
 * Chaque matin, ce script :
 *   1. lit l'empreinte des cartes publiées par GitHub (empreinte.txt) ; si elle n'a pas changé
 *      depuis la dernière fois, il s'arrête : rien à faire ;
 *   2. télécharge les cartes PNG depuis leurs adresses fixes (GitHub Pages) ; la liste des cartes
 *      (cartes.txt) suit l'onglet « cartes » du Sheet : une carte ajoutée y est prise en compte ;
 *   3. remplace le contenu des fichiers du dossier Drive « Cartes » en gardant leur identifiant
 *      (les liens existants restent valides). Un fichier absent est créé la première fois ;
 *   4. remplace, dans chaque modèle Google Slides de la liste, chaque image dont le texte
 *      alternatif contient « carte:<nom> » (ex. carte:1_slides_projets), en gardant sa position
 *      et sa taille.
 *
 * Il fonctionne avec le compte de la personne qui l'a installé : aucun compte de service,
 * aucune clé. Mode d'emploi : apps-script/LISEZMOI.md
 */

const CONFIG = {
  // Adresse fixe des cartes publiées par le workflow GitHub « Cartes »
  URL_CARTES: 'https://blsq.github.io/cartes-bluesquare/',
  // Identifiant du dossier Drive « Cartes » (dans son adresse, après /folders/)
  DOSSIER_CARTES_ID: '196WkVcJCHV9YHmvZmLMomfcGy6c6gWaB',
  // Identifiants des modèles Google Slides à mettre à jour (dans leur adresse, entre /d/ et /edit).
  // Pour en ajouter un : ajoutez son identifiant entre apostrophes, séparé par une virgule.
  MODELES_SLIDES_IDS: [
    '1zHDCkarj0r5PKqWgzj-UA0tCKt3NP3W4pDL6JhsQ_jc', // modèle « cartes »
    '1OByE3anuIrZ4h7DEyh0Yg58nNaNY-_5_zKCoY1939iw', // galerie de modèles
    '1QqH3bwQfJOMK7upynfUlm9-miFxecaohRETdeN-tz48', // galerie de modèles
    '1djWXw5me4i8KMqzJ-X557lQ6dikxD1H9ndbmUZ4BbEk', // galerie de modèles (ajoutés le 15/12/2026)
    '1X68eS1aE9DYTzlgjEPq42wepXYiZ29dW_9jR7mjL_6I',
    '18zy8Dw53as2Kf5-Bns2Xqr0U7C7jJ081Jxy7vRl1BZM',
    '1SbndUmTo5DO3R8o2tBsPhULOGSTg1cP-nzwv6GP1blU',
    '1SjzuMQ0fA82fyK9Tt0rnMZvypXz1t6CrLlrVYwx_tzc',
    '1wSGy4fev9IBM2BNUvF6tEv75igEk3OSe6TGeJ3kZk-U',
    '14IWEhlnqhem_oe_DQ6nk6EV3HRtfHlzMvKPxbglHlqM',
    '1oA3ccEXoQYU5zCxI123k50GqSkqhcvGSh9PxVmwZnYw',
    '1G6fSpuu1ryyjGlQdzy_su66UkGtP6fuJ7YNWJ3tLe9k',
    '1J5Hi5f-q7sUWmh_2ZdBXOJMctndik6zjt2Rs92amBiw',
  ],
};

/** Mise à jour normale (lancée chaque matin par le déclencheur). */
function mettreAJourCartes() {
  miseAJour_(false);
}

/** Mise à jour même si les cartes n'ont pas changé (à lancer à la main en cas de souci). */
function forcerMiseAJour() {
  miseAJour_(true);
}

/** À lancer une seule fois : programme la mise à jour chaque jour vers 6 h (heure de Paris). */
function installerDeclencheur() {
  ScriptApp.getProjectTriggers()
    .filter((d) => d.getHandlerFunction() === 'mettreAJourCartes')
    .forEach((d) => ScriptApp.deleteTrigger(d)); // jamais deux déclencheurs en double
  ScriptApp.newTrigger('mettreAJourCartes')
    .timeBased().everyDays(1).atHour(6).inTimezone('Europe/Paris')
    .create();
  console.log('Déclencheur installé : mise à jour chaque jour vers 6 h (Europe/Paris).');
}

// ------------------------------------------------------------------ fonctionnement interne

function miseAJour_(forcer) {
  verifierConfig_();
  const empreinte = telecharger_('empreinte.txt').getDataAsString().trim();
  const proprietes = PropertiesService.getScriptProperties();
  if (!forcer && empreinte === proprietes.getProperty('empreinte')) {
    console.log('Cartes identiques à la dernière mise à jour : rien à faire.');
    return;
  }

  const noms = telecharger_('cartes.txt').getDataAsString().split('\n').map((n) => n.trim()).filter(Boolean);
  const images = {};
  noms.forEach((nom) => {
    images[nom] = telecharger_(nom + '.png').setName(nom + '.png');
  });

  mettreAJourDrive_(images);
  // un fichier inaccessible n'empêche pas de mettre à jour les autres ; l'erreur est signalée à la fin
  const echecs = [];
  CONFIG.MODELES_SLIDES_IDS.forEach((id) => {
    try {
      mettreAJourSlides_(id, images);
    } catch (e) {
      console.error('Fichier Slides ' + id + ' : ' + e.message);
      echecs.push(id);
    }
  });
  if (echecs.length) {
    throw new Error(echecs.length + ' fichier(s) Slides non mis à jour (droits d\'édition ? identifiant ?) : ' + echecs.join(', '));
  }
  // enregistrée seulement si tout a réussi : sinon on réessaie le lendemain
  proprietes.setProperty('empreinte', empreinte);
  console.log('Mise à jour terminée.');
}

function verifierConfig_() {
  if (!CONFIG.DOSSIER_CARTES_ID || !CONFIG.MODELES_SLIDES_IDS.length) {
    throw new Error('Configuration incomplète : renseignez DOSSIER_CARTES_ID et MODELES_SLIDES_IDS en haut du script.');
  }
}

function telecharger_(fichier) {
  // paramètre « v » : évite de recevoir une version gardée en cache
  const reponse = UrlFetchApp.fetch(CONFIG.URL_CARTES + fichier + '?v=' + Date.now(), { muteHttpExceptions: true });
  if (reponse.getResponseCode() !== 200) {
    throw new Error('Impossible de télécharger ' + CONFIG.URL_CARTES + fichier + ' (réponse ' +
      reponse.getResponseCode() + '). Le workflow GitHub « Cartes » a-t-il déjà publié les cartes ?');
  }
  return reponse.getBlob();
}

function mettreAJourDrive_(images) {
  const dossier = DriveApp.getFolderById(CONFIG.DOSSIER_CARTES_ID);
  Object.keys(images).forEach((nom) => {
    const fichiers = dossier.getFilesByName(nom + '.png');
    if (fichiers.hasNext()) {
      const fichier = fichiers.next();
      if (fichiers.hasNext()) {
        console.warn('Plusieurs fichiers « ' + nom + '.png » dans le dossier Cartes : seul le premier est mis à jour.');
      }
      // même identifiant de fichier : on remplace seulement le contenu
      Drive.Files.update({}, fichier.getId(), images[nom], { supportsAllDrives: true });
      console.log('Drive : ' + nom + '.png mis à jour.');
    } else {
      Drive.Files.create({ name: nom + '.png', parents: [dossier.getId()] }, images[nom], { supportsAllDrives: true });
      console.log('Drive : ' + nom + '.png créé.');
    }
  });
}

function mettreAJourSlides_(id, images) {
  const presentation = SlidesApp.openById(id);
  const pages = [].concat(presentation.getSlides(), presentation.getLayouts(), presentation.getMasters());
  let remplacees = 0;
  pages.forEach((page) => {
    imagesDe_(page.getPageElements()).forEach((image) => {
      const titre = image.getTitle() || '';
      const description = image.getDescription() || '';
      const repere = (titre + ' ' + description).match(/carte:\s*([0-9a-z_]+)/i);
      if (!repere) return;
      const nom = repere[1].toLowerCase();
      if (!images[nom]) {
        console.warn('Texte alternatif « carte:' + nom + ' » : aucune carte de ce nom.');
        return;
      }
      // false : la nouvelle image est ajustée et centrée dans le cadre de l'ancienne, sans rognage
      const nouvelle = image.replace(images[nom], false);
      nouvelle.setTitle(titre); // on garde le repère « carte:… » pour la prochaine fois
      nouvelle.setDescription(description);
      remplacees++;
    });
  });
  presentation.saveAndClose();
  console.log('Slides « ' + presentation.getName() + ' » : ' + remplacees + ' image(s) remplacée(s).');
  if (remplacees === 0) {
    console.warn('Aucune image du modèle « ' + presentation.getName() + ' » n\'a de texte alternatif « carte:<nom> » : rien n\'y a été remplacé.');
  }
}

/** Images d'une liste d'éléments, y compris celles rangées dans des groupes. */
function imagesDe_(elements) {
  let images = [];
  elements.forEach((e) => {
    const type = e.getPageElementType();
    if (type === SlidesApp.PageElementType.IMAGE) images.push(e.asImage());
    if (type === SlidesApp.PageElementType.GROUP) images = images.concat(imagesDe_(e.asGroup().getChildren()));
  });
  return images;
}
