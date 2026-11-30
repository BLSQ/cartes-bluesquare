# Accès Google sans clé (fédération d'identité GitHub → Google Cloud)

> ℹ️ **Non utilisé actuellement** (décision du 30/11/2026) : la mise à jour lit les onglets du Sheet publiés sur le web, et un script Google met à jour Drive et Slides (voir `apps-script/LISEZMOI.md`). Ce guide reste valable si l'on revient un jour à un compte de service.

Document destiné à la personne qui administre Google Cloud chez Bluesquare. Durée : environ 15 minutes, **une seule fois**.

## Principe

Le workflow GitHub Actions de ce dépôt doit **lire** le Google Sheet des cartes, puis **mettre à jour** les fichiers du dossier Drive « Cartes ». Au lieu d'une clé JSON (un secret à protéger et à faire tourner), on utilise la fédération d'identité (*Workload Identity Federation*) :

- GitHub présente à Google un jeton signé qui prouve « je suis un workflow du dépôt `ORG/cartes-bluesquare` » ;
- Google l'échange contre un accès temporaire (1 h) au compte de service `cartes-bluesquare` ;
- seule la branche `main` de ce dépôt est acceptée : une copie (fork) ou une autre branche n'obtient rien ;
- aucune clé n'existe, rien à stocker ni à faire tourner. Fonctionne même si la création de clés est interdite dans l'organisation.

Le compte de service **n'a aucun rôle sur le projet Google Cloud**. Il n'accède qu'aux fichiers explicitement partagés avec lui (le Sheet en lecteur, le dossier « Cartes » en éditeur).

## Commandes

À lancer dans Cloud Shell (ou avec `gcloud`), en remplaçant les deux premières valeurs :

```bash
PROJECT_ID=projet-google-cloud-de-bluesquare
DEPOT=organisation-github/cartes-bluesquare

# 1. API nécessaires
gcloud services enable sheets.googleapis.com drive.googleapis.com \
  iamcredentials.googleapis.com sts.googleapis.com --project "$PROJECT_ID"

# 2. Compte de service, sans clé et sans rôle sur le projet
gcloud iam service-accounts create cartes-bluesquare --project "$PROJECT_ID" \
  --display-name "Cartes Bluesquare (GitHub Actions)"

# 3. Pool et fournisseur d'identité GitHub, limités à ce seul dépôt
gcloud iam workload-identity-pools create github --project "$PROJECT_ID" \
  --location global --display-name "GitHub Actions"
gcloud iam workload-identity-pools providers create-oidc cartes-bluesquare --project "$PROJECT_ID" \
  --location global --workload-identity-pool github \
  --issuer-uri "https://token.actions.githubusercontent.com" \
  --attribute-mapping "google.subject=assertion.sub,attribute.repository=assertion.repository" \
  --attribute-condition "assertion.repository == '$DEPOT' && assertion.ref == 'refs/heads/main'"

# 4. Autoriser ce dépôt (et lui seul) à utiliser le compte de service
POOL=$(gcloud iam workload-identity-pools describe github --project "$PROJECT_ID" \
  --location global --format 'value(name)')
gcloud iam service-accounts add-iam-policy-binding \
  "cartes-bluesquare@$PROJECT_ID.iam.gserviceaccount.com" --project "$PROJECT_ID" \
  --role roles/iam.workloadIdentityUser \
  --member "principalSet://iam.googleapis.com/$POOL/attribute.repository/$DEPOT"

# 5. Valeurs à transmettre (non secrètes)
gcloud iam workload-identity-pools providers describe cartes-bluesquare --project "$PROJECT_ID" \
  --location global --workload-identity-pool github --format 'value(name)'
echo "cartes-bluesquare@$PROJECT_ID.iam.gserviceaccount.com"
```

Si un pool `github` existe déjà dans le projet, on peut le réutiliser : ne créer que le fournisseur (étape 3, seconde commande) et l'autorisation (étape 4).

## Côté GitHub

Dans le dépôt : *Settings → Secrets and variables → Actions → onglet **Variables** → New repository variable* :

| Nom | Valeur |
|---|---|
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | résultat de l'étape 5, de la forme `projects/123456789/locations/global/workloadIdentityPools/github/providers/cartes-bluesquare` |
| `GCP_SERVICE_ACCOUNT` | `cartes-bluesquare@PROJECT_ID.iam.gserviceaccount.com` |

Ce sont des **variables**, pas des secrets : elles ne donnent aucun accès à elles seules.

## Côté Google Drive (référente communication)

- Google Sheet des cartes : *Partager* → adresse du compte de service → **Lecteur** (décocher « Envoyer une notification »).
- Dossier Drive « Cartes » : *Partager* → même adresse → **Éditeur**.

## Révoquer l'accès

Supprimer le fournisseur `cartes-bluesquare` du pool (ou le compte de service) : le workflow ne peut plus rien lire ni écrire.
