import ast
import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"
ARQUIVO_ENTRADA = DATASET_DIR / "songs_language_genres.csv"
ARQUIVO_SAIDA = DATASET_DIR / "artists_distintos.csv"
ARQUIVO_GENEROS_SAIDA = DATASET_DIR / "genres_distintos.csv"
TAMANHO_LOTE = 20_000


def _ler_valores_distintos(
    valor: object,
    coluna: str,
    numero_linha: int,
) -> list[str]:
    if pd.isna(valor) or not str(valor).strip():
        return []

    texto = str(valor).strip()
    try:
        artistas = json.loads(texto)
    except json.JSONDecodeError:
        if texto.startswith(("[", "{")):
            try:
                artistas = ast.literal_eval(texto)
            except (SyntaxError, ValueError) as erro:
                raise ValueError(
                    f"Valor inválido na coluna {coluna!r}, linha {numero_linha}."
                ) from erro
        else:
            artistas = [texto]

    if isinstance(artistas, str):
        artistas = [artistas]

    if not isinstance(artistas, list):
        raise ValueError(
            f"A coluna {coluna!r} precisa conter um array na linha "
            f"{numero_linha}."
        )

    nomes = []
    for item in artistas:
        if not isinstance(item, str):
            raise ValueError(
                f"Valor inválido na coluna {coluna!r}, linha {numero_linha}: "
                f"{item!r}."
            )
        nome = item.strip()
        if nome:
            nomes.append(nome)
    return nomes


def main() -> None:
    artistas_distintos = set()
    generos_distintos = set()

    for lote in pd.read_csv(
        ARQUIVO_ENTRADA,
        usecols=["artists", "genres"],
        chunksize=TAMANHO_LOTE,
    ):
        for indice, (artistas, generos) in zip(
            lote.index,
            lote[["artists", "genres"]].itertuples(index=False, name=None),
        ):
            artistas_distintos.update(
                _ler_valores_distintos(artistas, "artists", indice + 2)
            )
            generos_distintos.update(
                _ler_valores_distintos(generos, "genres", indice + 2)
            )

    pd.DataFrame({"artists": sorted(artistas_distintos)}).to_csv(
        ARQUIVO_SAIDA,
        index=False,
        encoding="utf-8",
    )
    pd.DataFrame({"genres": sorted(generos_distintos)}).to_csv(
        ARQUIVO_GENEROS_SAIDA,
        index=False,
        encoding="utf-8",
    )
    print(f"CSV salvo em: {ARQUIVO_SAIDA}")
    print(f"Artistas distintos: {len(artistas_distintos)}")
    print(f"CSV salvo em: {ARQUIVO_GENEROS_SAIDA}")
    print(f"Gêneros distintos: {len(generos_distintos)}")


if __name__ == "__main__":
    main()
