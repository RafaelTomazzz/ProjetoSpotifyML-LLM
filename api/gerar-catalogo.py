"""Gera os artefatos leves usados pelo motor de recomendação.

Saídas:
  joblibs/matriz_features.npy      bloco de áudio float32 (n_faixas x 12)
  datasets/songs-catalogo.pkl      id, name, album_name, popularity, artists,
                                   genres, language, regiao (alinhado à matriz)

As 12 primeiras colunas da matriz processada (áudio padronizado, popularidade
e modo) são extraídas do modelo NearestNeighbors já treinado (evita reler os
2,2 GB de songs-processado.csv); se ele não existir, lê o CSV processado.
Os blocos SVD de artistas e gêneros (300 colunas) não são usados pelo motor.
Execute depois de preparar-dados.py (e novamente sempre que ele rodar).
"""

import ast
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from model.regioes import regiao_da_faixa

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"
JOBLIBS_DIR = BASE_DIR / "joblibs"
N_AUDIO = 12


def _ler_lista(valor, aceitar_texto_simples=False):
    """Mesma regra de leitura de preparar-dados.py."""
    if pd.isna(valor) or not str(valor).strip():
        return []
    texto = str(valor).strip()
    try:
        itens = json.loads(texto)
    except json.JSONDecodeError:
        try:
            itens = ast.literal_eval(texto)
        except (ValueError, SyntaxError):
            itens = [texto] if aceitar_texto_simples else []
    if not isinstance(itens, list):
        itens = [itens]
    return [str(i).strip() for i in itens if i is not None and str(i).strip()]


def _carregar_matriz() -> np.ndarray:
    caminho_modelo = JOBLIBS_DIR / "modelo_neighbors.joblib"
    if caminho_modelo.is_file():
        print("Extraindo a matriz do modelo NearestNeighbors...")
        return np.asarray(
            joblib.load(caminho_modelo)._fit_X[:, :N_AUDIO], dtype=np.float32
        )
    print("Lendo songs-processado.csv...")
    return pd.read_csv(
        DATASET_DIR / "songs-processado.csv",
        usecols=range(N_AUDIO),
        dtype=np.float32,
    ).to_numpy()


def main() -> None:
    meta = pd.read_csv(
        DATASET_DIR / "songs-meta.csv",
        usecols=["id", "name", "album_name", "popularity"],
        dtype={"id": str},
    )
    atributos = pd.read_csv(
        DATASET_DIR / "songs_language_genres.csv",
        usecols=["id", "artists", "genres", "language"],
        dtype={"id": str},
    ).drop_duplicates("id").set_index("id")

    faltantes = ~meta["id"].isin(atributos.index)
    if faltantes.any():
        raise ValueError(f"{int(faltantes.sum())} faixas sem atributos.")
    atributos = atributos.loc[meta["id"]]

    matriz = _carregar_matriz()
    if len(matriz) != len(meta):
        raise ValueError("A matriz e songs-meta.csv têm tamanhos diferentes.")

    meta["artists"] = [
        _ler_lista(v, aceitar_texto_simples=True) for v in atributos["artists"]
    ]
    meta["genres"] = [_ler_lista(v) for v in atributos["genres"]]
    meta["language"] = atributos["language"].fillna("desconhecido").astype(str).to_numpy()
    meta["regiao"] = [
        regiao_da_faixa(g, l) for g, l in zip(meta["genres"], meta["language"])
    ]

    np.save(JOBLIBS_DIR / "matriz_features.npy", matriz)
    meta.to_pickle(DATASET_DIR / "songs-catalogo.pkl")

    print(f"Faixas: {len(meta)} | áudio: {matriz.shape}")
    print("Faixas por região (None = sem marcação regional):")
    print(meta["regiao"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
