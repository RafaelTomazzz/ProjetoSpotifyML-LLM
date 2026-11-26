import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import euclidean_distances


POPULARIDADE_MINIMA = 80
QUANTIDADE_MUSICAS_PROXIMAS = 5

X = pd.read_csv("dataset/dataset_processado.csv")
meta = pd.read_csv("dataset/dataset_meta.csv")
popularidade_por_faixa = (
    pd.read_csv(
        "dataset/dataset.csv",
        usecols=["track_id", "popularity"],
    )
    .drop_duplicates("track_id")
    .set_index("track_id")["popularity"]
)

if len(X) != len(meta):
    raise ValueError(
        "dataset_processado.csv e dataset_meta.csv precisam ter a mesma "
        "quantidade de linhas e estar na mesma ordem."
    )

meta["popularity"] = meta["track_id"].map(popularidade_por_faixa)
if meta["popularity"].isna().any():
    raise ValueError("Não foi possível encontrar a popularidade de todas as faixas.")

faixas_populares = meta.index[
    meta["popularity"] >= POPULARIDADE_MINIMA
]
if faixas_populares.empty:
    raise ValueError(
        f"Nenhuma faixa encontrada com popularidade >= {POPULARIDADE_MINIMA}."
    )

indice_escolhido = int(np.random.choice(faixas_populares.to_numpy()))
faixa_escolhida = meta.iloc[indice_escolhido]

print(
    f"Faixa popular escolhida aleatoriamente "
    f"(popularidade {int(faixa_escolhida['popularity'])}):"
)
print(f"{faixa_escolhida['track_name']} — {faixa_escolhida['artists']}")

for quantidade_clusters in (6, 8):
    modelo = KMeans(
        n_clusters=quantidade_clusters,
        random_state=42,
        n_init=10,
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
        f"\nSilhouette Score do modelo K-Means (k={quantidade_clusters}): "
        f"{score:.4f}"
    )

    cluster_escolhido = modelo.labels_[indice_escolhido]
    indices_cluster = np.flatnonzero(modelo.labels_ == cluster_escolhido)
    indices_candidatos = indices_cluster[
        indices_cluster != indice_escolhido
    ]

    print(f"\n5 faixas mais próximas no modelo K-Means (k={quantidade_clusters}):")
    if len(indices_candidatos) == 0:
        print("Não há outras faixas no mesmo cluster.")
        continue

    distancias = euclidean_distances(
        X.iloc[indices_candidatos],
        X.iloc[[indice_escolhido]],
    ).ravel()
    indices_mais_proximos = np.argsort(distancias)[
        :QUANTIDADE_MUSICAS_PROXIMAS
    ]

    for posicao, indice_distancia in enumerate(indices_mais_proximos, start=1):
        indice_faixa = indices_candidatos[indice_distancia]
        faixa = meta.iloc[indice_faixa]
        print(
            f"{posicao}. {faixa['track_name']} — {faixa['artists']} "
            f"(distância: {distancias[indice_distancia]:.3f})"
        )
