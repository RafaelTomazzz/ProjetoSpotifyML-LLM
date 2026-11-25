import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, FunctionTransformer
from sklearn.feature_extraction.text import CountVectorizer

# Leitura
df = pd.read_csv("dataset/dataset.csv")

# Diagnóstico de duplicatas
print("Linhas com track_id repetido:", df.duplicated(subset="track_id").sum())
print("track_id únicos:", df["track_id"].nunique(), "de", len(df))
print("Linhas 100% idênticas:", df.duplicated().sum())
print("Gêneros por faixa:")
print(df.groupby("track_id")["track_genre"].nunique().value_counts())

# Colunas que devem ser iguais entre as cópias de um mesmo track_id
cols_conferir = ["popularity", "explicit", "tempo"]
variacao = df.groupby("track_id")[cols_conferir].nunique()
print("Faixas com valores diferentes entre cópias:")
print((variacao > 1).sum())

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
cols_usadas = cols_padronizar + cols_binarias + [col_generos, col_artistas]

# Colunas com valores vazios (apenas as que entram no pipeline)
print("Colunas com valores vazios:")
print(df_unico[cols_usadas].isnull().sum()[lambda s: s > 0])

# Remove linhas com nulo apenas nas colunas usadas
linhas_antes = len(df_unico)
df_unico = df_unico.dropna(subset=cols_usadas)
print(f"Linhas removidas: {linhas_antes - len(df_unico)}")

# Metadados para mapear a linha da matriz de volta à faixa
meta = df_unico[["track_id", "track_name", "artists"]].reset_index(drop=True)
X = df_unico[cols_usadas].reset_index(drop=True)


# Funções (nomeadas, para poderem ser salvas com joblib)
def bool_para_int(X):
    return X.astype(float)


def separar_artistas(valor):
    return [a.strip() for a in str(valor).split(";")]


def lista_generos(valor):
    # O valor já é uma lista de gêneros
    return list(valor)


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

# Pipeline 3: multi-hot para artistas separados por ";"
pipeline_artists = Pipeline([
    ("multihot", CountVectorizer(
        analyzer=separar_artistas,
        binary=True,
        min_df=20,   # ignora artistas com menos de 20 faixas
    )),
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
    ],
        transformer_weights={
        "padronizar": 1.0,
        "binarias": 1.0,
        "generos": 2.0,
        "artists": 2.0,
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
df_processado.to_csv("dataset/dataset_processado.csv", index=False)
meta.to_csv("dataset/dataset_meta.csv", index=False)