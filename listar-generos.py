from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"


def main() -> None:
    generos = (
        pd.read_csv(
            DATASET_DIR / "dataset_com_language.csv",
            usecols=["track_genre"],
        )["track_genre"]
        .dropna()
        .str.strip()
    )

    for genero in sorted(generos[generos.ne("")].unique()):
        print(genero)


if __name__ == "__main__":
    main()
