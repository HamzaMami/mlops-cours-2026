"""Create benign and scanner-only malicious pickle samples. Never load these files."""

import json
import os
import pickle
from pathlib import Path

import mlflow

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

meta = json.loads((ROOT / "packaging/model/metadata.json").read_text())
mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
model = mlflow.sklearn.load_model(f"models:/{meta['model_name']}/{meta['model_version']}")


class Payload:
    """Pickle would invoke this harmless echo only if an unsafe loader unpickled it."""

    def __reduce__(self):
        return (os.system, ("echo '[pickle demo] inert scan sample'",))


with (HERE / "model.pkl").open("wb") as file:
    pickle.dump(model, file)
with (HERE / "malicious.pkl").open("wb") as file:
    pickle.dump({"model": model, "metadata": Payload()}, file)
print(f"Written: {HERE.relative_to(ROOT)}/model.pkl, {HERE.relative_to(ROOT)}/malicious.pkl")
