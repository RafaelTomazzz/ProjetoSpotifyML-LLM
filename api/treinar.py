from pathlib import Path

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

df = pd.read_csv(DATASET_DIR / "dataset_com_language.csv")

musicas_por_genero = (
    df.groupby("track_genre")["track_id"]
    .nunique()
    .sort_index()
)

print("Quantidade de músicas por gênero:")
print(musicas_por_genero.to_string())
print(f"\nQuantidade de gêneros existentes: {df['track_genre'].nunique(dropna=True)}")

X = pd.read_csv(DATASET_DIR / "dataset_processado.csv")

# Metodo do cotovelo para determinar número de grupos

inertias = []
silhouette_scores = []
valores_k = range(4, 13)
sample_size = min(5000, len(X))

for k in valores_k:

    # Instanciar o modelo
    modelo = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=3,
        max_iter=100,
        init='k-means++',
        algorithm='elkan'
    )

    # Treinar
    modelo.fit(X)

    inertias.append(modelo.inertia_)
    score = silhouette_score(
        X,
        modelo.labels_,
        sample_size=sample_size,
        random_state=42
    )
    silhouette_scores.append(score)

    print(f"Rodada número: {k} | Silhouette Score amostral: {score:.4f}")

plt.figure(figsize=(10, 5))

plt.plot(
    valores_k,
    inertias,
    marker='o'
)

plt.xlabel('Quantidade de clusters (K)')
plt.ylabel('Inércia')
plt.title('Método do Cotovelo - K-Means')

ax = plt.gca()
ax.set_xticks(range(4, 13))
ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
ax.grid(axis='y', linestyle='--', alpha=0.7)
plt.show()

plt.figure(figsize=(10, 5))
plt.plot(
    valores_k,
    silhouette_scores,
    marker='o'
)
plt.xlabel('Quantidade de clusters (K)')
plt.ylabel('Silhouette Score')
plt.title('Silhouette Score por K (amostra de até 5.000 faixas)')

ax = plt.gca()
ax.set_xticks(range(4, 13))
ax.grid(axis='y', linestyle='--', alpha=0.7)
plt.show()