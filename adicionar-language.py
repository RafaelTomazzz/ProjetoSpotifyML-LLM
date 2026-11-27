
from collections import Counter
from pathlib import Path

import fasttext
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

# Carrega o modelo uma única vez
modelo = fasttext.load_model(str(BASE_DIR / "joblibs" / "lid.176.bin"))

def identificar_idioma(texto):
    if pd.isna(texto) or not str(texto).strip():
        return "desconhecido"

    previsoes = modelo.f.predict(str(texto), 1, 0.0, "strict")

    if not previsoes:
        return "desconhecido"

    return previsoes[0][1].replace("__label__", "")


def identificar_idioma_faixa(artists, album_name, track_name):
    idiomas = [
        identificar_idioma(texto)
        for texto in [*artists, album_name, track_name]
    ]
    idiomas_validos = [idioma for idioma in idiomas if idioma != "desconhecido"]

    if not idiomas_validos:
        return "desconhecido"

    return Counter(idiomas_validos).most_common(1)[0][0]


df = pd.read_csv(DATASET_DIR / "dataset.csv")
df = df.loc[:, ~df.columns.str.startswith("Unnamed")]

df["language"] = df.apply(
    lambda row: identificar_idioma_faixa(
        [row["artists"]] if pd.notna(row["artists"]) else [],
        row["album_name"],
        row["track_name"],
    ),
    axis=1,
)

df.to_csv(DATASET_DIR / "dataset_com_language.csv", index=False)
print("Coluna 'language' adicionada com sucesso ao dataset.")
quantidade_idiomas = df.loc[
    df["language"] != "desconhecido", "language"
].nunique()
print(f"Quantidade de idiomas distintos identificados: {quantidade_idiomas}")

artistas_distintos = (
    df["artists"].dropna().str.split(";").explode().str.strip()
)
quantidade_artistas = artistas_distintos[artistas_distintos.ne("")].nunique()
generos_distintos = df["track_genre"].dropna().str.strip()
quantidade_generos = generos_distintos[generos_distintos.ne("")].nunique()
print(f"Quantidade de artistas distintos: {quantidade_artistas}")
print(f"Quantidade de gêneros distintos: {quantidade_generos}")