# Rapport — Lab 5 : serving avec KServe

Binôme : Hamza Mami · Dataset : german-credit · Modèle : `scoring-model` v14 ·
Seuil de décision servi : 0.3182

## 1. Résumé

L'InferenceService `scoring-model` est servi en mode Knative par KServe, via Kourier sur le
port 30080. L'image v1.0.0 a répondu avec le champion MLflow v14 et son seuil de décision
0.3182. L'image v2.0.0, construite avec le même modèle, a été déployée en canary 90/10 puis
promue à 100 % après vérification de ses réponses.

L'installation de KServe a rencontré une erreur dans le webhook d'une configuration LLM
optionnelle. Le contrôleur KServe, Knative, Kourier et les runtimes nécessaires étaient
opérationnels ; metrics-server a été appliqué séparément avec les paramètres prévus par le
script du cours.

## 2. Benchmark de latence

Sortie de `uv run python serving/locust_report.py` (requêtes `/predict` seulement) :

| Run | Requêtes | RPS | P50 (ms) | P95 (ms) | P99 (ms) | Erreurs (%) |
|---|---|---|---|---|---|---|
| run_100 | 7043 | 59.9 | 1300 | 2900 | 4900 | 0.01 |
| run_500 | 15613 | 87.8 | 5200 | 7000 | 7500 | 0.04 |
| run_1000 | 12043 | 67.2 | 9000 | 40000 | 44000 | 0.17 |

Le meilleur débit moyen mesuré est de 87.8 RPS au run 500. À 1 000 utilisateurs, le débit
retombe à 67.2 RPS alors que le P99 monte à 44 s : le service et la capacité du cluster sont
saturés bien avant les ordres de grandeur attendus dans l'énoncé. Les trois runs ont produit
des réponses 502 (1, 6 et 20 respectivement).

## 3. Scale-up observé

Échantillonnage de KPA et CPU des conteneurs pendant les runs ; les pods de remplacement
n'étaient pas toujours Ready au moment de l'échantillon.

| Run | Pods (max observé) | CPU moyen par pod | Temps pour atteindre ce nombre de pods |
|---|---|---|---|
| run_100 | 1 | 340 mCPU | 0 s (pod initial) |
| run_500 | 1 | 502 mCPU | 0 s (pod initial) |
| run_1000 | 2 observés (KPA : 2 désirés, 1 prêt dans les échantillons) | 339 mCPU | 45 s pour observer le second pod |

Scale-to-zero : 378 s avant disparition du dernier pod. Démarrage à froid : 32.25 s ; appel
suivant à chaud : 0.034 s. Ces délais élevés reflètent les limitations observées du cluster :
plusieurs appels Kubernetes ont subi des timeouts et la readiness des pods a parfois tardé.

## 4. Analyse canary

- Répartition observée sur 200 requêtes : 175 × 1.0.0 / 25 × 2.0.0.
- Le split mesuré est 87.5/12.5 ; les 25 réponses v2 sont dans l'intervalle de variance
  indiqué par l'énoncé (12 à 28 réponses sur 200).
- La v2 a répondu `{"version":"2.0.0","model_version":"14"}` lors du test local et via la
  route `latest`. Elle a été promue à 100 % ; l'ancienne révision reste disponible pour un
  rollback.

## 5. Points d'amélioration

- Le débit obtenu est inférieur à la cible KPA de 200 RPS par pod : mesurer avec un générateur
  de charge plus puissant et ajuster `scaleTarget` et `maxReplicas` à la capacité réelle.
- Examiner les timeouts de l'API Kubernetes et les réponses 502 avant d'utiliser ces latences
  comme référence de production.
- L'installation `make kserve` s'est arrêtée sur le webhook
  `llminferenceserviceconfig` (`TrustRemoteCode` absent du type v1alpha2). Ce contrôleur LLM
  optionnel a été arrêté conformément au mode léger de l'installateur ; metrics-server a été
  installé séparément. La vérification finale du lab reste à exécuter.

## 6. Comparatif optionnel et bonus batch

Non réalisés : Triton, BentoML et le benchmark batch sont facultatifs dans l'énoncé. Le temps a
été consacré au déploiement KServe, au canary et aux trois charges requises.
