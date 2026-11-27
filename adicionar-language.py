
from functools import lru_cache
from pathlib import Path

import pandas as pd
from lingua import LanguageDetectorBuilder

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

detector_idioma = LanguageDetectorBuilder.from_all_languages().build()


@lru_cache(maxsize=None)
def _identificar_idioma_cache(texto):
    idioma = detector_idioma.detect_language_of(texto)
    if idioma is None:
        return "desconhecido"
    codigo = idioma.iso_code_639_1
    if codigo is None:
        return "desconhecido"
    return codigo.name.lower()


def identificar_idioma(texto):
    if pd.isna(texto):
        return "desconhecido"

    texto = str(texto).strip()
    if not texto:
        return "desconhecido"

    return _identificar_idioma_cache(texto)


def identificar_idioma_faixa(artists, album_name, track_name):
    texto_unico = " ".join(
        str(texto).strip()
        for texto in (track_name, artists, album_name)
        if pd.notna(texto) and str(texto).strip()
    )
    return identificar_idioma(texto_unico)


df = pd.read_csv(DATASET_DIR / "dataset.csv")
df = df.loc[:, ~df.columns.str.startswith("Unnamed")]

idiomas_detectados = []
total_linhas = len(df)

for numero_linha, (artist, album_name, track_name) in enumerate(
    zip(df["artists"], df["album_name"], df["track_name"]),
    start=1,
):
    idioma = identificar_idioma_faixa(artist, album_name, track_name)
    idiomas_detectados.append(idioma)
    print(
        f"Linha {numero_linha}/{total_linhas} concluida - "
        f"idioma detectado: {idioma}",
        flush=True,
    )

df["language"] = idiomas_detectados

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