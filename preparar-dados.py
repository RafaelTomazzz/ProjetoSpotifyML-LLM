import ast
import json
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from model.song import _analisar_itens, _converter_float32


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"
JOBLIBS_DIR = BASE_DIR / "joblibs"
COLS_PADRONIZAR = [
    "danceability",
    "energy",
    "loudness",
    "speechiness",
    "acousticness",
    "instrumentalness",
    "liveness",
    "valence",
    "tempo",
    "year"
    # "popularity"
]
COLS_META = [
    "id",
    "name",
    "album_name",
    "key",
    "duration_ms",
    "lyrics",
    "popularity",
]


def _ler_lista(valor, coluna, aceitar_texto_simples=False):
    if pd.isna(valor) or not str(valor).strip():
        return []

    texto = str(valor).strip()
    try:
        itens = json.loads(texto)
    except json.JSONDecodeError:
        try:
            itens = ast.literal_eval(texto)
        except (ValueError, SyntaxError):
            if aceitar_texto_simples:
                itens = [texto]
            else:
                raise ValueError(
                    f"Valor inválido na coluna '{coluna}': {texto!r}"
                )

    if not isinstance(itens, list):
        itens = [itens]

    return [
        str(item).strip()
        for item in itens
        if item is not None and str(item).strip()
    ]


def _para_lista_de_um(valor):
    if pd.isna(valor) or not str(valor).strip():
        return []
    return [str(valor).strip()]


def _criar_preprocessador():
    pipeline_padronizar = Pipeline([
        ("conversao_float", FunctionTransformer(
            _converter_float32,
            feature_names_out="one-to-one",
        )),
        ("scaler", StandardScaler()),
    ])

    pipeline_artistas = Pipeline([
        ("multihot", CountVectorizer(
            analyzer=_analisar_itens,
            binary=True,
            lowercase=False,
            dtype=np.float32,
        )),
        ("svd", TruncatedSVD(n_components=200, random_state=42)),
    ])

    pipeline_generos = Pipeline([
        ("multihot", CountVectorizer(
            analyzer=_analisar_itens,
            binary=True,
            lowercase=False,
            dtype=np.float32,
        )),
        ("svd", TruncatedSVD(n_components=100, random_state=42)),
    ])

    pipeline_language = Pipeline([
        ("multihot", CountVectorizer(
            analyzer=_para_lista_de_um,
            binary=True,
            lowercase=False,
            dtype=np.float32,
        )),
    ])

    return ColumnTransformer(
        transformers=[
            ("padronizar", pipeline_padronizar, COLS_PADRONIZAR),
            ("popularity", pipeline_padronizar, ["popularity"]),
            ("mode", "passthrough", ["mode"]),
            ("artists", pipeline_artistas, "artists"),
            ("genres", pipeline_generos, "genres"),
        ],
        transformer_weights={
            "padronizar": 1.0,
            "mode": 1.0,
            "artists": 3.0,
            "genres": 2.0,
            "popularity": 1.0
        },
    )


def preparar_dataframe(df):
    linhas_antes = len(df)
    df = df.dropna().reset_index(drop=True)
    linhas_removidas = linhas_antes - len(df)
    print(f"Linhas removidas por valores nulos: {linhas_removidas}")
    if df.empty:
        raise ValueError("Não há linhas sem valores nulos para processar.")

    df["artists"] = df["artists"].map(
        lambda valor: _ler_lista(
            valor,
            "artists",
            aceitar_texto_simples=True,
        )
    )
    df["genres"] = df["genres"].map(
        lambda valor: _ler_lista(valor, "genres")
    )
    df["language"] = df["language"].fillna("desconhecido").astype(str)
    df["mode"] = pd.to_numeric(df["mode"], errors="raise").astype(np.float32)

    meta = df[COLS_META].reset_index(drop=True)
    colunas_entrada = list(dict.fromkeys(
        COLS_PADRONIZAR
        + ["popularity", "mode", "artists", "genres", "language"]
    ))
    X = df[colunas_entrada].reset_index(drop=True)

    preprocessador = _criar_preprocessador()
    X_transformado = preprocessador.fit_transform(X)
    nomes = preprocessador.get_feature_names_out()
    processado = pd.DataFrame(X_transformado, columns=nomes)

    return processado, meta, preprocessador


def main():
    colunas_entrada = list(dict.fromkeys(
        COLS_PADRONIZAR
        + COLS_META
        + ["year", "mode", "genres", "artists", "language"]
    ))
    df = pd.read_csv(
        DATASET_DIR / "songs_language_genres.csv",
        usecols=colunas_entrada,
        dtype={
            coluna: np.float32
            for coluna in COLS_PADRONIZAR + ["year", "mode"]
        },
    )

    processado, meta, preprocessador = preparar_dataframe(df)
    JOBLIBS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(preprocessador, JOBLIBS_DIR / "preprocessador.joblib")

    caminho_processado = DATASET_DIR / "songs-processado.csv"
    caminho_meta = DATASET_DIR / "songs-meta.csv"
    processado.to_csv(caminho_processado, index=False)
    meta.to_csv(caminho_meta, index=False)

    print(f"Faixas processadas: {len(processado)}")
    print(f"Dimensões da matriz: {processado.shape}")
    print(f"Arquivo processado: {caminho_processado}")
    print(f"Arquivo de metadados: {caminho_meta}")


if __name__ == "__main__":
    main()
