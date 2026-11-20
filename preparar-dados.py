import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder, FunctionTransformer
from sklearn.feature_extraction.text import CountVectorizer

# Leitura e seleção de colunas
df = pd.read_csv("dataset/dataset.csv")
X = df.drop(columns=["track_id", "track_name", "duration_ms", "album_name",
                     "key", "time_signature", "liveness"])

# Colunas com valores vazios
print("Colunas com valores vazios:")
print(X.isnull().sum()[lambda s: s > 0])

# Remove as linhas com qualquer valor nulo
linhas_antes = len(X)
X = X.dropna()
print(f"Linhas removidas: {linhas_antes - len(X)}")

# Colunas
cols_padronizar = ["popularity", "explicit", "tempo"]
cols_onehot = ["track_genre"]

# Funções (nomeadas, para poderem ser salvas com joblib)
def bool_para_int(X):
    return X.astype(float)

def separar_artistas(valor):
    return [a.strip() for a in str(valor).split(";")]

# Pipeline 1: padronização
pipeline_padronizar = Pipeline([
    ("bool_para_num", FunctionTransformer(bool_para_int,
                                          feature_names_out="one-to-one")),
    ("scaler", StandardScaler()),
])

# Pipeline 2: one hot encoding
pipeline_onehot = Pipeline([
    ("onehot", OneHotEncoder(handle_unknown="ignore")),
])

# Pipeline 3: multi-hot para artistas separados por ";"
pipeline_artists = Pipeline([
    ("multihot", CountVectorizer(
        analyzer=separar_artistas,
        binary=True,
        min_df=20,   # ignora artistas com menos de 20 faixas
    )),
])

preprocessador = ColumnTransformer(
    transformers=[
        ("padronizar", pipeline_padronizar, cols_padronizar),
        ("onehot", pipeline_onehot, cols_onehot),
        ("artists", pipeline_artists, "artists"),  # string, não lista
    ]
)

# Aplica o pré-processamento
X_transformado = preprocessador.fit_transform(X)
print("Formato da matriz:", X_transformado.shape)

# Converte para denso (necessário para o CSV)
if hasattr(X_transformado, "toarray"):
    X_transformado = X_transformado.toarray()

# Monta o DataFrame e gera o CSV
nomes = preprocessador.get_feature_names_out()
df_processado = pd.DataFrame(X_transformado, columns=nomes, index=X.index)
df_processado.to_csv("dataset/dataset_processado.csv", index=False)