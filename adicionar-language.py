from functools import lru_cache
from pathlib import Path

import pandas as pd
from fast_langdetect import detect

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"


@lru_cache(maxsize=None)
def _identificar_idioma_cache(texto):
    idiomas = detect(texto, model="full", k=1)
    if not idiomas:
        return "desconhecido"
    return idiomas[0]["lang"].lower()


def identificar_idioma(texto):
    if pd.isna(texto):
        return "desconhecido"

    texto = str(texto).strip()
    if not texto:
        return "desconhecido"

    return _identificar_idioma_cache(texto)


def identificar_idioma_faixa(lyrics, album_name, track_name):
    if pd.notna(lyrics) and str(lyrics).strip():
        return identificar_idioma(lyrics)

    texto_unico = " ".join(
        str(texto).strip()
        for texto in (album_name, track_name)
        if pd.notna(texto) and str(texto).strip()
    )
    return identificar_idioma(texto_unico)


def main():
    df = pd.read_csv(DATASET_DIR / "songs.csv")
    idiomas_detectados = []
    total_linhas = len(df)

    for numero_linha, (lyrics, album_name, track_name) in enumerate(
        zip(df["lyrics"], df["album_name"], df["name"]),
        start=1,
    ):
        idioma = identificar_idioma_faixa(lyrics, album_name, track_name)
        idiomas_detectados.append(idioma)
        print(
            f"Linha {numero_linha}/{total_linhas} concluida - "
            f"idioma detectado: {idioma}",
            flush=True,
        )

    df["language"] = idiomas_detectados
    df.to_csv(DATASET_DIR / "songs_language.csv", index=False)
    print("Coluna 'language' adicionada com sucesso ao dataset.")
    quantidade_idiomas = df.loc[
        df["language"] != "desconhecido", "language"
    ].nunique()
    print(
        "Quantidade de idiomas distintos identificados: "
        f"{quantidade_idiomas}"
    )


if __name__ == "__main__":
    main()