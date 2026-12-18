# Rapport — Lab 6 : CI/CD/CT de bout en bout

Auteur : Hamza Mami · Fork : `HamzaMami/mlops-cours-2026` · Dataset : `german-credit`

## 1. Architecture

```text
Code/model (branche Lab 6)
  └─ push/PR → GitHub Actions : Ruff + pytest → image scoring-api
       └─ main seulement : push GHCR → commit du tag staging
            └─ Argo CD tire k8s/overlays/staging → KServe staging

Décision CT
  └─ Evidently → rapport + lot étiqueté dans MLflow
       └─ webhook local (Bearer token) → KFP ct-pipeline
            └─ validation / entraînement / gate métrique + coût → @champion MLflow
                 └─ GitOps commit → CI / staging → Argo CD tire les overlays
                      └─ KServe prod : canary 10 % → promotion 100 % ou rollback
```

La CI construit et publie l'image ; elle ne contacte pas le cluster. Argo CD tire les
overlays depuis Git toutes les 60 secondes. Le webhook s'exécute sur le poste, reçoit le lot
et le rapport depuis MLflow, puis soumet le pipeline à KFP via son port-forward.

## 2. Temps du cycle

| Étape | Durée observée |
|---|---:|
| Ruff + format + pytest local | 53,79 s pour pytest ; Ruff et format terminés avec succès |
| Dérive détectée → workflow KFP démarré | 7 s |
| Pipeline CT (ingest → gate) | 45 min 48 s ; run `02522889-9f43-4dc7-abb8-95acf065b382` |
| Commit du modèle → image publiée | Non mesuré : aucun workflow Actions exécuté |
| Image publiée → staging servi | Non mesuré |
| Canary 10 % → promotion 100 % | Non mesuré |
| **Cycle complet** | **Non mesuré** |

Le lot simulé contient 1 000 lignes ; Evidently a détecté `duration`, `credit_amount` et
`age`, soit 15 % des variables. Le rapport et le lot ont été enregistrés dans MLflow, puis le
webhook authentifié a soumis le run KFP indiqué ci-dessus en 7 s. Le workflow a terminé
avec succès ; le challenger v17 a passé la gate (`roc_auc=0.8094`, coût métier `108`) et
est devenu `@champion`, en remplacement de v16. La chaîne CI → staging → canary attend une
fusion sur `main`, donc aucun temps de CI ou de canary n'est inventé. La vérification locale
a donné **29 tests réussis et 8 ignorés**.

## 3. Gates et décisions

- **Gate du modèle** : le challenger doit atteindre `metrics.primary >=
  metrics.promotion_threshold` et son coût métier doit rester inférieur ou égal au coût du
  champion (tolérance par défaut : 0 %). Sans champion enregistré, seule la règle de métrique
  s'applique.
- **Canary** : le déploiement GitOps commence à 10 %. Le contrôle prévu exécute 50 prédictions
  sur la nouvelle révision ; succès = promotion à 100 %, échec = retour à 0 % et restauration
  de `@champion` si le modèle retiré était le champion courant.
- **Résultat réel** : le run KFP `02522889-9f43-4dc7-abb8-95acf065b382` a réussi.
  La gate a promu le challenger v17 (`roc_auc=0.8094`, coût métier `108`) au rang de
  `@champion`, après le baseline v16. Aucun canary n'a été exécuté.

## 4. Points d'attention

- Le webhook exige `CT_WEBHOOK_TOKEN`, stocké dans `.env` (ignoré par Git), vérifié avec une
  comparaison constante et écoutant uniquement sur `127.0.0.1`.
- Le jeton KFP et l'accès MLflow restent ceux du poste ; les données et le rapport de dérive
  sont conservés comme artefacts MLflow.
- Le serveur MLflow du cluster était encore configuré avec un chemin d'artefacts local
  inaccessible au poste. Le déploiement `infra/mlflow` a été réappliqué pour activer le proxy
  S3 ; l'expérience de test créée avant la correction a été renommée et conservée.
- Les versions v1 à v14 du registre avaient des références de modèle sans artefact `MLmodel`.
  Le baseline a été réentraîné depuis les données d'origine et enregistré en v16 avant le run
  CT réussi ; v17 a ensuite remplacé ce champion.
- Le pipeline ne promeut qu'après validation de la métrique et du coût. Pour un modèle de
  crédit en production, une approbation humaine et une PR du bot seraient préférables à une
  promotion automatique.
- La CI utilise `GITHUB_TOKEN` avec `packages: write` pour publier l'image ; le déploiement
  reste confié à Argo CD, pas à un accès Kubernetes depuis GitHub Actions.

## 5. Différences avec la production

Une mise en production réelle devrait utiliser des secrets managés et un bot limité par
GitHub App, ouvrir une PR pour les changements de modèle et d'overlay, ajouter un audit des
décisions, des métriques métier et des alertes, ainsi que des procédures de sauvegarde et de
reprise après sinistre. Le lot récent devrait être représentatif, étiqueté et soumis à une
revue de qualité avant l'entraînement.

## 6. Captures et état de validation

- `uv run --no-sync ruff check .` : réussi.
- `uv run --no-sync ruff format --check .` : réussi, 72 fichiers déjà formatés.
- `uv run --no-sync pytest -q` : **29 passed, 8 skipped**, en 53,79 s.
- `uvx --quiet check-jsonschema@0.38.2 --builtin-schema vendor.github-workflows
  .github/workflows/ci.yml` : réussi.
- `make argocd` : Argo CD v3.5.3 installé ; les quatre composants requis (`redis`,
  `repo-server`, `server`, `application-controller`) sont `Running` et prêts.
- Evidently : dérive détectée sur `duration`, `credit_amount`, `age` (15 %) ; rapport et
  lot stockés dans MLflow. Webhook : réponse `triggered` avec le run KFP ci-dessus.
- KFP : run `02522889-9f43-4dc7-abb8-95acf065b382` terminé avec succès ; promotion passée,
  `@champion` = v17 (ancien champion v16). Durée observée : 45 min 48 s.
- Webhook lancé avec `CT_AUTO_RELEASE=0` : la promotion automatique vers `main` est
  désactivée tant que le code Lab 6 n'est pas fusionné.
- Les Applications ne sont pas appliquées : elles suivent `main`, où la branche Lab 6 n'est
  pas fusionnée.
- Captures d'écran Actions, KFP et canary : aucune, car les étapes correspondantes n'ont pas
  été exécutées.

Commandes de validation et de lancement prévues depuis la racine du dépôt :

```bash
make kfp-ui
uv run python -m pipelines.trigger_ct simulate
uv run python -m pipelines.trigger_ct detect
uv run python -m pipelines.trigger_ct serve
make check-m6
```
