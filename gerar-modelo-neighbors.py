from pathlib import Path

import pandas as pd
import joblib
from sklearn.neighbors import NearestNeighbors
import time

joblibs_dir = Path(__file__).resolve().parent / "joblibs"
joblibs_dir.mkdir(exist_ok=True)

X = pd.read_csv("dataset/dataset_processado.csv")

modelo = NearestNeighbors(n_neighbors=10, algorithm='brute', metric='euclidean')

inicio = time.perf_counter()

modelo.fit(X)

fim = time.perf_counter()

tempo = fim - inicio

joblib.dump(modelo, joblibs_dir / "modelo_neighbors.joblib")

print("Modelo salvo com sucesso!")
print(f"Tempo de treinamento: {tempo:.6f} segundos")