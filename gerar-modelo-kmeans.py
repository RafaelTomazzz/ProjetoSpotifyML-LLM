from pathlib import Path

import pandas as pd
import joblib
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"
JOBLIBS_DIR = BASE_DIR / "joblibs"
JOBLIBS_DIR.mkdir(exist_ok=True)

X = pd.read_csv(DATASET_DIR / "dataset_processado.csv")
quantidade_faixas = len(
    pd.read_csv(DATASET_DIR / "dataset_meta.csv", usecols=["track_id"])
)
if len(X) != quantidade_faixas:
    raise ValueError(
        "dataset_processado.csv e dataset_meta.csv precisam ter a mesma "
        "quantidade de linhas."
    )

clusters = 6
random_state = 42

modelo = KMeans(
    n_clusters=clusters,
    random_state=42,
    n_init=10,
    init="k-means++",
)

modelo.fit(X)

joblib.dump(modelo, JOBLIBS_DIR / "modelo_kmeans.joblib")


print("Modelo salvo com sucesso!")

silhouette = silhouette_score(
    X,
    modelo.labels_,
    sample_size=min(5000, len(X)),
    random_state=random_state,
)
print(f"Silhouette Score amostral: {silhouette:.4f}")
