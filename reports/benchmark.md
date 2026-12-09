# Benchmark de latence — german-credit, modèle v14

1000 appels par backend, après 10 appels de chauffe · x86_64 · Python 3.12.3

| Backend | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---|---|---|
| sklearn_pipeline | 6.249 | 16.214 | 34.336 |
| onnx_python | 0.133 | 0.974 | 3.974 |
| onnx_batch_100 | 0.469 | 1.670 | 4.780 |

Accélération ONNX vs scikit-learn (P50, 1 ligne) : x47.0
