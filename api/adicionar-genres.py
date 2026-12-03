import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"
TAMANHO_LOTE = 20_000


def _colunas_de_generos(colunas):
    if {"genres", "main_genre"}.issubset(colunas):
        return "genres", "main_genre"
    if {"niche_genres", "genre"}.issubset(colunas):
        return "niche_genres", "genre"
    raise ValueError(
        "O dataset deve conter 'genres' e 'main_genre' ou "
        "'niche_genres' e 'genre'."
    )


def _ler_array_generos(valor):
    if pd.isna(valor) or not str(valor).strip():
        return []

    generos = json.loads(valor)
    if not isinstance(generos, list):
        raise ValueError(f"O valor de genres precisa ser um array: {valor!r}")
    return generos


def main() -> None:
    caminho_entrada = DATASET_DIR / "songs_language.csv"
    caminho_saida = DATASET_DIR / "songs_language_genres.csv"
    colunas = pd.read_csv(caminho_entrada, nrows=0).columns
    coluna_array, coluna_principal = _colunas_de_generos(colunas)
    generos_distintos = set()

    for numero_lote, lote in enumerate(
        pd.read_csv(caminho_entrada, chunksize=TAMANHO_LOTE)
    ):
        lote = lote.rename(columns={coluna_array: "genres"})
        generos_existentes = lote["genres"].map(_ler_array_generos)

        for generos, genero_principal in zip(
            generos_existentes, lote[coluna_principal]
        ):
            if pd.notna(genero_principal) and str(genero_principal).strip():
                generos.append(
                    f"main_{str(genero_principal).strip().lower()}"
                )
            generos_distintos.update(generos)

        lote["genres"] = generos_existentes.map(
            lambda generos: json.dumps(generos, ensure_ascii=False)
        )
        lote = lote.drop(columns=[coluna_principal])
        lote.to_csv(
            caminho_saida,
            index=False,
            mode="w" if numero_lote == 0 else "a",
            header=numero_lote == 0,
        )

    print(f"Dataset salvo em: {caminho_saida}")
    print(f"Quantidade de gêneros distintos: {len(generos_distintos)}")


if __name__ == "__main__":
    main()
