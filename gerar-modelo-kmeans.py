import pandas as pd
import joblib
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

X = pd.read_csv("dataset/dataset_processado.csv")

clusters = 6
random_state = 42

modelo = KMeans(
    n_clusters=6,
    random_state=42,
    n_init=10,
    init="k-means++",
)

modelo.fit(X)

X['cluster'] = modelo.labels_

joblib.dump(modelo, r"joblibs\modelo_kmeans.joblib")


print("Modelo salvo com sucesso!")

print(f"Silhouette Score: {silhouette_score(X, modelo.labels_):.4f}")

print(f"Centroides:\n{modelo.cluster_centers_}")

print(f"Inércia: {modelo.inertia_:.4f}")
