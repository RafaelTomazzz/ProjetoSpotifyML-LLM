import csv
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "datasets" / "songs.csv"


def main() -> None:
    with DATASET_PATH.open(encoding="utf-8-sig", newline="") as arquivo:
        colunas = next(csv.reader(arquivo), [])

    for coluna in colunas:
        print(coluna)


if __name__ == "__main__":
    main()
