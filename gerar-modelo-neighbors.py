from pathlib import Path

import pandas as pd
import joblib
from sklearn.neighbors import NearestNeighbors
import time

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

modelo = NearestNeighbors(n_neighbors=10, algorithm='brute', metric='euclidean')

inicio = time.perf_counter()

modelo.fit(X)

fim = time.perf_counter()

tempo = fim - inicio

joblib.dump(modelo, JOBLIBS_DIR / "modelo_neighbors.joblib")

print("Modelo salvo com sucesso!")
print(f"Tempo de treinamento: {tempo:.6f} segundos")