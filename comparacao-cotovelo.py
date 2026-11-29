from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import euclidean_distances

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"

X = pd.read_csv(DATASET_DIR / "songs-processado.csv")
meta = pd.read_csv(DATASET_DIR / "songs-meta.csv", usecols=["id"])

if len(X) != len(meta):
    raise ValueError(
        "songs-processado.csv e songs-meta.csv precisam ter a mesma "
        "quantidade de linhas e estar na mesma ordem."
    )

inertias = []
silhouette_scores = []
quantidades_clusters = range(5, 30)

for quantidade in quantidades_clusters:
    modelo = KMeans(
        n_clusters=quantidade,
        random_state=42,
        n_init=3,
        max_iter=300,
        init="k-means++",
        algorithm="elkan",
    )
    modelo.fit(X)

    score = silhouette_score(
        X,
        modelo.labels_,
        sample_size=min(5000, len(X)),
        random_state=42,
    )
    print(
        f"\nSilhouette Score do modelo K-Means (k={quantidade}): "
        f"{score:.4f}"
    )

    inertias.append(modelo.inertia_)
    silhouette_scores.append(score)

plt.plot(quantidades_clusters, inertias, marker="o")
plt.title("Método do Cotovelo")
plt.xlabel("Quantidade de clusters (k)")
plt.ylabel("Inércia")
plt.xticks(list(quantidades_clusters))
plt.grid(True)
plt.tight_layout()
plt.show()

melhor_indice = int(np.argmax(silhouette_scores))
print(
    "\nMelhor resultado de silhouette_score: "
    f"k={list(quantidades_clusters)[melhor_indice]}, "
    f"score={silhouette_scores[melhor_indice]:.4f}"
)