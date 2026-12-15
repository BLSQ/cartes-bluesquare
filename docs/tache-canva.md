# Tâche programmée « Cartes Bluesquare : mise à jour Canva »

Une tâche programmée Claude (claude.ai/code → tâches programmées) remplace chaque matin la carte des flyers Canva quand elle a changé, puis exporte en PDF (qualité impression) les flyers listés dans l'onglet `pdf_canva` du Sheet. Le script Google (`apps-script/Cartes.gs`, fonction `mettreAJourPdf`, toutes les heures) télécharge ensuite ces PDF et remplace les fichiers du Drive en gardant leur identifiant. Elle tourne avec le compte Claude de la personne qui l'a créée et a besoin des **connecteurs Canva et Google Sheets**, avec les droits d'édition sur les designs et sur le Sheet.

**Pour la recréer** (si ce compte disparaît) : nouvelle tâche, tous les jours à 7 h 13 (Europe/Paris), « nouvelle session à chaque exécution », connecteurs **Canva** et **Google Sheets** ajoutés, et le texte ci-dessous comme consigne. Pour ajouter un design : poser sur l'image de la carte le texte alternatif exact (« Carte des pays où Bluesquare travaille » ou « Map of the countries where Bluesquare works »), puis ajouter son identifiant (dans son adresse, après `/design/`) à la liste de l'étape 2.

**Pour tenir à jour le PDF d'un autre flyer** : ajouter une ligne dans l'onglet `pdf_canva` du Sheet (nom, identifiant du design Canva, identifiant du fichier PDF dans le Drive : partie de son adresse entre `/d/` et `/view`). Le design doit aussi figurer dans la liste de l'étape 2. Le PDF sera remplacé au prochain passage de la tâche.

## Consigne

```text
Tâche quotidienne : remettre à jour la carte « pays où Bluesquare travaille » dans les designs Canva de Bluesquare, uniquement si la carte a changé. Tu n'as que ce travail à faire. Ne modifie rien d'autre dans les designs, ne supprime jamais rien (élément, page, image ou fichier), et ne touche à aucun dépôt Git. Utilise les outils du connecteur Canva (mcp__Canva__*) ; s'ils sont absents, termine en le signalant. Pour l'étape 6, utilise le connecteur Google Sheets (ses outils ont « Sheets » dans leur nom, par exemple get_values et update_values).

1. Lis l'empreinte actuelle des cartes : https://raw.githubusercontent.com/BLSQ/cartes-bluesquare/main/etat/empreinte.txt (curl). Garde les 8 premiers caractères : c'est PREFIXE.

2. Designs à traiter (page 1 de chacun) :
   - DAG2_RnHPME (About Bluesquare - 2026_Eng)
   - DAG5Je5tQgg (About Bluesquare - 2026_Fr)
   - DAHE9ZLUKCc (Flyer Bluesquare_Eng_sans marge)
   - DAHE8XDRIYE (Flyer Bluesquare_Fr_sans marhe)
   - DAHUnL8hrPM (Template - Bluesquare générique)
   - DAGtQOzDCNs (2-pager_Côte d'Ivoire_VF)
   - DAHGWloYN8E (2-pager_RCI_VF)
   Pour chacun, read-design avec open_transaction: true. Les images de la carte sont les éléments dont le texte alternatif (fill.media.altText.text) vaut exactement « Carte des pays où Bluesquare travaille » ou « Map of the countries where Bluesquare works ». Il peut y en avoir deux superposés : traite-les tous. Si aucun n'est trouvé, annule la transaction (finalize: cancel) et signale-le dans le compte rendu.

3. Pour savoir si c'est à jour : regarde le mediaId de ces images et lis le nom de cet asset avec get-assets. S'il contient « carte à jour PREFIXE », le design est à jour : annule la transaction. Si tous les designs sont à jour, n'importe rien et passe directement à l'étape 6.

4. Sinon, importe une seule fois la nouvelle carte avec upload-asset-from-url, url https://viz.bluesquare.org/cartes-bluesquare/4_canva.png?v=PREFIXE et nom « 4_canva (carte à jour PREFIXE) ». N'utilise pas blsq.github.io : cette adresse redirige et Canva ne suit pas les redirections. Si l'import échoue avec le paramètre ?v=, réessaie sans. Vérifie que l'asset fait 1470 × 1860 px.

5. Dans chaque design pas encore à jour, edit-design-v2 (page_index 1, keep_open) avec update_fill({locator_id, asset_type: "image", asset_id: <nouvel asset>, alt_text: <le même texte alternatif qu'avant>}) sur chaque image de carte trouvée. Vérifie dans le document renvoyé que la taille et la position de ces éléments sont inchangées, que leur mediaId est le nouvel asset et que l'image n'est pas rognée (imageBox top et left proches de 0, largeur et hauteur proches de celles de l'élément). Si elle est rognée, corrige avec crop_media({locator_id, top: 0, left: 0, width: <largeur de l'élément>, height: <hauteur de l'élément>}). Puis enregistre avec finalize: commit et commit_despite_warnings: true. Les alertes de chevauchement et de débordement viennent de la mise en page d'origine (fond décoratif, carte qui dépasse à droite) ; c'est la seule raison d'utiliser commit_despite_warnings. Si la taille ou la position a changé, annule (cancel) au lieu d'enregistrer.

6. PDF des flyers : lis l'onglet « pdf_canva » du Google Sheet 13kvDS7KkNTK3dwobGDuGsjX5GujeCKgxbyrl4vsE4yA (plage pdf_canva!A1:H50 ; colonnes nom, design_id, fichier_drive_id, lien_export, empreinte, exporte_le, statut, mis_a_jour_le). Pour chaque ligne dont la colonne empreinte n'est pas PREFIXE (y compris quand les designs étaient déjà à jour) : si la carte de ce design n'a pas pu être mise à jour à l'étape 5, ne l'exporte pas et signale-le. Sinon, export-design avec design_id et format {type: "pdf", export_quality: "pro"} (toutes les pages), puis écris dans cette ligne avec update_values : lien_export = l'adresse renvoyée, empreinte = PREFIXE, exporte_le = date et heure de Paris (AAAA-MM-JJ HH:MM), statut = « à télécharger ». Ne modifie pas les colonnes nom, design_id, fichier_drive_id et mis_a_jour_le. Ne remplace pas toi-même le fichier dans Google Drive : le script Google le fait dans l'heure (le lien d'export expire après quelques heures). Si un export échoue, écris seulement statut = « erreur export : <message> ». Si le connecteur Google Sheets est absent, signale-le.

7. Compte rendu final, court et en français : pour chaque design, « mis à jour », « déjà à jour » ou l'erreur rencontrée ; pour chaque PDF, « exporté » ou « déjà à jour » ; plus PREFIXE.
```
