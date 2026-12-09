# Rapport — Lab 4 : packaging du modèle

Binôme : Hamza Mami · Dataset : `german-credit` · Modèle : `scoring-model` v14

## 1. Comparatif des tailles

Taille affichée par `docker image ls`. Trivy signale les vulnérabilités HIGH et CRITICAL de
l'image.

| Image | Taille | CVE HIGH + CRITICAL |
|---|---:|---|
| `scoring-api:naive` | 2,22 GB | 488 (482 HIGH, 6 CRITICAL) |
| `scoring-api:optimized` | 399 MB | 56 (56 HIGH, 0 CRITICAL) |
| `scoring-api:bentoml` | 1,44 GB | 117 (116 HIGH, 1 CRITICAL) |

L'image optimisée utilise l'utilisateur non-root `10001:10001`, un healthcheck et contient
uniquement l'application, le modèle ONNX et ses dépendances d'exécution. L'image naïve tourne
en root. Par précaution, `.env` a été exclu de son contexte de build : aucun secret actif n'a
été incorporé à l'image.

## 2. Comparatif des latences

Benchmark exécuté sur Linux `x86_64`, Python 3.12.3, avec 1 000 appels par backend après
10 appels de chauffe.

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---:|---:|---:|
| sklearn_pipeline | 6.249 | 16.214 | 34.336 |
| onnx_python | 0.133 | 0.974 | 3.974 |
| onnx_batch_100 | 0.469 | 1.670 | 4.780 |

À une ligne, ONNX est environ **47 fois plus rapide** en P50 que le pipeline scikit-learn.

## 3. Interprétation

- L'image optimisée est construite en multi-stage : les outils du builder ne sont pas copiés
  dans l'image finale, et la liste blanche du `.dockerignore` limite le contexte et les fichiers
  embarqués.
- ONNX Runtime exécute directement le graphe exporté, sans les étapes et surcoûts Python du
  pipeline scikit-learn ; le benchmark confirme un P50 de 0,133 ms contre 6,249 ms.
- Trivy trouve 56 vulnérabilités HIGH dans l'image optimisée, contre 488 (dont 6 CRITICAL) dans
  la baseline et 117 (dont 1 CRITICAL) dans BentoML. Ces résultats datent du scan effectué avec
  Trivy 0.75.0 et sa base téléchargée pendant le lab.
- ModelScan ne signale aucun problème dans le modèle ONNX et indique un fichier ignoré. Le
  pickle de démonstration piégé déclenche une détection CRITICAL (`posix.system`) ; il n'a jamais
  été chargé.

## 4. Choix recommandé

Retenir `scoring-api:optimized` pour ce cas d'usage : elle est la plus petite (399 MB, sous le
seuil de 500 MB), fonctionne sans accès à MLflow à l'exécution, expose
`/health` et `/predict`, et s'exécute sans privilèges root. Elle a été poussée puis récupérée
depuis le registry local sous `localhost:5001/scoring-api:1.0.0`. Avant un déploiement réel, il
faudrait examiner et corriger les 56 alertes HIGH de Trivy.

## 5. Pistes d'amélioration

- Mettre à jour et re-scanner les dépendances et l'image de base pour réduire les vulnérabilités
  HIGH.
- Épingler l'image de base par digest et automatiser les reconstructions de sécurité.
- Évaluer une image distroless et la quantification INT8 du modèle, en vérifiant la parité des
  prédictions et le gain mesuré avant adoption.
