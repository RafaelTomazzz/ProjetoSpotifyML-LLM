import argparse
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "datasets" / "songs_language_genres.csv"
TAMANHO_LOTE = 50_000


def verificar_dataset(caminho, tamanho_lote=TAMANHO_LOTE):
    colunas = pd.read_csv(caminho, nrows=0).columns.tolist()
    if "id" not in colunas:
        raise ValueError(f"O arquivo {caminho} não contém a coluna 'id'.")

    valores_nulos = dict.fromkeys(colunas, 0)
    ids_vistos = set()
    ids_duplicados = set()
    linhas_id_duplicado = 0
    total_linhas = 0

    for lote in pd.read_csv(
        caminho,
        chunksize=tamanho_lote,
        dtype={"id": "string"},
    ):
        total_linhas += len(lote)
        nulos_lote = lote.isna().sum()

        for coluna in lote.select_dtypes(include=["object", "string"]):
            em_branco = lote[coluna].str.strip().eq("").fillna(False)
            nulos_lote[coluna] += int(em_branco.sum())

        for coluna, quantidade in nulos_lote.items():
            valores_nulos[coluna] += int(quantidade)

        ids = lote["id"].dropna().str.strip()
        for identificador in ids[ids.ne("")]:
            if identificador in ids_vistos:
                linhas_id_duplicado += 1
                ids_duplicados.add(identificador)
            else:
                ids_vistos.add(identificador)

    return {
        "total_linhas": total_linhas,
        "valores_nulos": valores_nulos,
        "linhas_id_duplicado": linhas_id_duplicado,
        "ids_duplicados": ids_duplicados,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Verifica IDs duplicados e valores nulos em um CSV."
    )
    parser.add_argument(
        "arquivo",
        nargs="?",
        type=Path,
        default=DATASET_PATH,
        help=f"CSV a verificar (padrão: {DATASET_PATH})",
    )
    args = parser.parse_args()

    resultado = verificar_dataset(args.arquivo)
    print(f"Arquivo: {args.arquivo}")
    print(f"Linhas verificadas: {resultado['total_linhas']}")
    print(
        "Linhas com ID duplicado: "
        f"{resultado['linhas_id_duplicado']}"
    )
    if resultado["ids_duplicados"]:
        amostra = sorted(resultado["ids_duplicados"])[:10]
        print(f"IDs duplicados (amostra): {amostra}")

    print("Valores nulos ou em branco por coluna:")
    for coluna, quantidade in resultado["valores_nulos"].items():
        print(f"  {coluna}: {quantidade}")

    tem_nulos = any(resultado["valores_nulos"].values())
    tem_duplicados = resultado["linhas_id_duplicado"] > 0
    if tem_nulos or tem_duplicados:
        print("Resultado: foram encontrados problemas.")
        raise SystemExit(1)

    print("Resultado: nenhum ID duplicado ou valor nulo/em branco.")


if __name__ == "__main__":
    main()
