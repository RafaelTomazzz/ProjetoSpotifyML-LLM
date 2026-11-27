from pathlib import Path

import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, FunctionTransformer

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


# Pipeline 1: padronização
pipeline_padronizar = Pipeline([
    ("bool_para_num", FunctionTransformer(bool_para_int,
                                          feature_names_out="one-to-one")),
    ("scaler", StandardScaler()),
])

pipeline_binarias = Pipeline([
    ("bool_para_num", FunctionTransformer(bool_para_int,
                                          feature_names_out="one-to-one")),
])

preprocessador = ColumnTransformer(
    transformers=[
        ("padronizar", pipeline_padronizar, cols_padronizar),
        ("binarias", pipeline_binarias, cols_binarias),
        ("generos", "passthrough", [col_generos]),
        ("artists", "passthrough", [col_artistas]),
        ("language", "passthrough", [col_language]),
    ],
)

# Aplica o pré-processamento
X_transformado = preprocessador.fit_transform(X)
print("Formato da matriz:", X_transformado.shape)

# Monta o DataFrame e gera arquivos próprios para esta versão
nomes = preprocessador.get_feature_names_out()
df_processado = pd.DataFrame(X_transformado, columns=nomes)
df_processado.to_csv(DATASET_DIR / "dataset_processado.csv", index=False)
meta.to_csv(DATASET_DIR / "dataset_meta.csv", index=False)
