
import pandas as pd
import numpy as np
import time
from pathlib import Path

from sklearn.neighbors import NearestNeighbors

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

# Carregar dataset
X = pd.read_csv(DATASET_DIR / "dataset_processado.csv")

# Configurações do experimento
algoritmos = ["brute", "kd_tree", "ball_tree"]

n_neighbors = 11
leaf_size = 30

repeticoes_treino = 3
repeticoes_busca = 5
quantidade_consultas = min(100, len(X))

# Selecionar músicas para as consultas
np.random.seed(42)

indices_teste = np.random.choice(
    len(X),
    size=quantidade_consultas,
    replace=False
)

X_teste = X.iloc[indices_teste]

resultados = []

for algoritmo in algoritmos:

    modelo = NearestNeighbors(
        n_neighbors=n_neighbors,
        algorithm=algoritmo,
        metric="euclidean",
        leaf_size=leaf_size
    )

    # Medir tempo de treinamento
    tempos_treino = []

    for _ in range(repeticoes_treino):

        inicio = time.perf_counter()

        modelo.fit(X)

        fim = time.perf_counter()

        tempos_treino.append(fim - inicio)

    tempo_treino = np.median(tempos_treino)

    # Aquecimento da busca
    modelo.kneighbors(X_teste.iloc[:1])

    # Medir tempo de consulta
    tempos_busca = []

    for _ in range(repeticoes_busca):

        inicio = time.perf_counter()

        distancias, indices = modelo.kneighbors(X_teste)

        fim = time.perf_counter()

        tempos_busca.append(fim - inicio)

    tempo_busca_total = np.median(tempos_busca)

    tempo_busca_medio = (
        tempo_busca_total / quantidade_consultas
    )

    distancias_por_musica = [
        d[i != s][:n_neighbors - 1].mean()
        for d, i, s in zip(distancias, indices, indices_teste)
    ]

    distancia_media = np.mean(distancias_por_musica)

    resultados.append({
        "algoritmo": algoritmo,
        "tempo_treino": tempo_treino,
        "tempo_busca_total": tempo_busca_total,
        "tempo_medio_consulta": tempo_busca_medio,
        "distancia_media": distancia_media
    })

    print(f"\nAlgoritmo: {algoritmo}")
    print(f"Treinamento: {tempo_treino:.6f} segundos")
    print(f"Busca total: {tempo_busca_total:.6f} segundos")
    print(f"Busca por música: {tempo_busca_medio:.6f} segundos")
    print(f"Distância média: {distancia_media:.6f}")


# Organizar resultados
df_resultados = pd.DataFrame(resultados)

df_resultados = df_resultados.sort_values(
    by="tempo_busca_total"
)

print("\n===== RESULTADO FINAL =====")
print(df_resultados.to_string(index=False))

