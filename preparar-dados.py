from collections import Counter
from math import ceil
from pathlib import Path

import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import StandardScaler, FunctionTransformer, OneHotEncoder
from sklearn.feature_extraction.text import CountVectorizer

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

# Leitura
df = pd.read_csv(DATASET_DIR / "dataset_com_language.csv")

# Colunas que devem ser iguais entre as cópias de um mesmo track_id
cols_conferir = ["popularity", "explicit", "tempo"]
variacao = df.groupby("track_id")[cols_conferir].nunique()

# Agrupa os gêneros de cada faixa em uma lista
generos_por_faixa = (
    df.groupby("track_id")["track_genre"]
      .agg(lambda s: sorted(s.dropna().unique()))
)

# Uma linha por faixa (mantém a primeira cópia) + lista de gêneros
df_unico = df.drop_duplicates(subset="track_id", keep="first").copy()
df_unico["track_genres"] = df_unico["track_id"].map(generos_por_faixa)
print("Linhas após agrupar por track_id:", len(df_unico))

# Colunas
cols_padronizar = ["popularity", "tempo", "danceability", "energy", "loudness", "speechiness", "acousticness", "instrumentalness", "valence"]
cols_binarias = ["explicit", "mode"]
col_generos = "track_genres"
col_artistas = "artists"
col_language = "language"
cols_usadas = cols_padronizar + cols_binarias + [
    col_generos,
    col_artistas,
    col_language,
]

# Remove linhas com nulo apenas nas colunas usadas
linhas_antes = len(df_unico)
df_unico = df_unico.dropna(subset=cols_usadas)
print(f"Linhas removidas: {linhas_antes - len(df_unico)}")

# Metadados para mapear a linha da matriz de volta à faixa
meta = df_unico[
    ["track_id", "track_name", "artists", col_language]
].reset_index(drop=True)
X = df_unico[cols_usadas].reset_index(drop=True)

# Funções (nomeadas, para poderem ser salvas com joblib)
def bool_para_int(X):
    return X.astype(float)


def separar_artistas(valor):
    return [a.strip() for a in str(valor).split(";") if a.strip()]


def lista_generos(valor):
    # O valor já é uma lista de gêneros
    return list(valor)

artistas_por_genero = {}
for genero, faixas in df.groupby("track_genre"):
    quantidade_top_5_porcento = max(1, ceil(len(faixas) * 0.05))
    faixas_mais_populares = faixas.nlargest(
        quantidade_top_5_porcento, "popularity"
    )
    frequencia_artistas = Counter()
    for artistas in faixas_mais_populares["artists"].dropna():
        frequencia_artistas.update(set(separar_artistas(artistas)))

    artistas_por_genero[genero] = [
        artista
        for artista, _ in sorted(
            frequencia_artistas.items(),
            key=lambda item: (-item[1], item[0]),
        )[:10]
    ]

vocabulario_artistas = sorted({
    artista
    for artistas in artistas_por_genero.values()
    for artista in artistas
})
print("Artistas selecionados por gênero:", len(artistas_por_genero))
print("Artistas distintos selecionados:", len(vocabulario_artistas))


# Pipeline 1: padronização
pipeline_padronizar = Pipeline([
    ("bool_para_num", FunctionTransformer(bool_para_int,
                                          feature_names_out="one-to-one")),
    ("scaler", StandardScaler()),
])

# Pipeline 2: multi-hot para gêneros (lista por faixa)
pipeline_generos = Pipeline([
    ("multihot", CountVectorizer(
        analyzer=lista_generos,
        binary=True,
    )),
])

pipeline_language = Pipeline([
    ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
])

# Pipeline 3: multi-hot para artistas separados por ";"
pipeline_artists = Pipeline([
    ("multihot", CountVectorizer(
        analyzer=separar_artistas,
        binary=True,
        lowercase=False,
        vocabulary={
            artista: indice
            for indice, artista in enumerate(vocabulario_artistas)
        },
    )),
    ("svd", TruncatedSVD(n_components=200, random_state=42)),
])

pipeline_binarias = Pipeline([
    ("bool_para_num", FunctionTransformer(bool_para_int,
                                          feature_names_out="one-to-one")),
])

preprocessador = ColumnTransformer(
    transformers=[
        ("padronizar", pipeline_padronizar, cols_padronizar),
        ("binarias", pipeline_binarias, cols_binarias),
        ("generos", pipeline_generos, col_generos),   # string, não lista
        ("artists", pipeline_artists, col_artistas),  # string, não lista
        ("language", pipeline_language, [col_language]),
    ],
        transformer_weights={
        "padronizar": 1.0,
        "binarias": 1.0,
        "generos": 2.0,
        "artists": 1.5,
        "language": 3.0,
    },
)

# Aplica o pré-processamento
X_transformado = preprocessador.fit_transform(X)
print("Formato da matriz:", X_transformado.shape)

# Converte para denso (necessário para o CSV)
if hasattr(X_transformado, "toarray"):
    X_transformado = X_transformado.toarray()

# Monta o DataFrame e gera os CSVs (mesma ordem de linhas nos dois)
nomes = preprocessador.get_feature_names_out()
df_processado = pd.DataFrame(X_transformado, columns=nomes)
df_processado.to_csv(DATASET_DIR / "dataset_processado.csv", index=False)
meta.to_csv(DATASET_DIR / "dataset_meta.csv", index=False)