# Rapport — Validation des données et du modèle (Lab 3)

**Binôme :** Hamza Mami et Khaoula Chaouati · **Date :** 2026-12-09 ·
**Environnement :** VM Ubuntu sous Vagrant, cluster kind/Kubeflow Pipelines ·
**Dataset :** German Credit · **Image :** `localhost:5001/scoring-pipeline:1.2.0`

## 1. Objectif

Le Lab 3 ajoute des contrôles bloquants au pipeline de scoring afin d'éviter
de préparer des données invalides, d'entraîner sur un jeu qui dérive ou
d'enregistrer un modèle qui ne respecte pas les critères de validation.
Les rapports HTML des contrôles sont publiés comme artifacts KFP.

## 2. Pipeline et contrôles

Le pipeline KFP comporte huit composants :

```text
ingest → validate-data → prepare → detect-drift → train
                                      ├── evaluate ─────┐
                                      └── validate-model ┴→ register
```

Les trois gates sont :

1. **Données — Great Expectations :** contrat généré depuis `dataset.yaml`,
   versionné dans `gx/` et exécuté avant `prepare`.
2. **Drift — KS/χ², PSI, Wasserstein et Evidently :** compare les données
   d'entraînement et de test avant `train`.
3. **Modèle — Evidently et tests comportementaux :** deux tests Evidently et
   huit tests pytest sont exécutés avant `register`.

La pipeline compilée référence l'image `1.2.0` dans ses huit composants.
Les sorties HTML des trois gates sont disponibles comme artifacts KFP.

## 3. Résultats

| Vérification | Résultat observé |
|---|---|
| Contrat Great Expectations | 67 expectations ; données propres validées sur 1 000 lignes |
| Données corrompues | Run arrêté au gate `validate-data`, avant `prepare-features` |
| Tests comportementaux | 8 tests pytest réussis |
| Validation du modèle | 0 échec sur 10 contrôles ; modèle validé et enregistré |
| Drift simulé | Run réussi avec `Output=true` ; `duration`, `credit_amount` et `age` détectées (3/21 colonnes, 14,29 %, seuil 10 %) |
| Vérification finale | `make check-m3` : **20/20 contrôles réussis** |

### Runs KFP

- `scoring-pipeline` — **SUCCEEDED** : `54bd177f-7e3a-41e9-a3ab-893bd608d027`
- `scoring-drift-demo` — **SUCCEEDED** : `dd4740f3-aa91-4dbd-86b5-3af39d034869`
- `scoring-bad-data-test` — **FAILED attendu au gate `validate-data`** :
  `fe64666e-39af-4fed-bc98-737284dade63`

Les artifacts HTML `validate-data`, `detect-drift` et `validate-model` ont été
retrouvés dans SeaweedFS. Le rapport Evidently du drift a été téléchargé :
[ouvrir le rapport HTML](./kfp/drift-54bd177f.html) (4 291 495 octets).

## 4. Analyse

Les résultats confirment le comportement fail-fast attendu : le pipeline
propre s'exécute jusqu'à l'enregistrement, les données corrompues sont
bloquées avant leur préparation et le jeu de drift est signalé sans faire
échouer la pipeline de démonstration. La validation du modèle complète les
métriques par des tests de comportement avant toute promotion.

Le run complet a pris environ 16 minutes dans le cluster local, plus que
l'estimation du guide ; l'ingestion initiale à elle seule a pris environ
5 minutes 39 secondes. Ces durées dépendent du téléchargement des données,
du démarrage des pods et de la charge de la VM ; elles ne constituent pas
un benchmark de production.

## 5. Conclusion et limites

Le pipeline final applique les trois contrôles au bon endroit et expose
leurs résultats dans KFP. La validation finale est entièrement verte
(20/20), et les scénarios d'échec des données ainsi que de détection de drift
ont été vérifiés.

Les mesures portent sur le dataset German Credit et un cluster kind local.
Elles ne caractérisent ni les performances à grande échelle ni celles d'un
cluster managé. Les seuils de données, de drift et de comportement restent
à adapter pour un autre dataset et ses critères métier.
