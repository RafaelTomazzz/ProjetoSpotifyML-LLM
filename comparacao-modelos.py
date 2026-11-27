from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import euclidean_distances


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"
JOBLIBS_DIR = BASE_DIR / "joblibs"
ARQUIVO_RESULTADOS = BASE_DIR / "resultados" / "comparacao_modelos.csv"

K = 10
PERCENTUAL_POPULAR = 0.01
SEED = 42


def ordenar_ponderado(
    indices: np.ndarray,
    distancias: np.ndarray,
    gerador: np.random.Generator,
) -> list[tuple[int, float, int]]:
    """Ordena sem reposição, favorecendo faixas de menor distância."""
    escala = float(distancias.max())
    if escala == 0:
        pesos = np.ones(len(distancias), dtype=float)
    else:
        pesos = np.exp(-distancias / escala)

    posicoes_originais = np.arange(1, len(indices) + 1)
    restantes = np.arange(len(indices))
    ordem = []
    while len(restantes):
        probabilidades = pesos[restantes]
        probabilidades = probabilidades / probabilidades.sum()
        posicao = int(gerador.choice(restantes, p=probabilidades))
        ordem.append(
            (
                int(indices[posicao]),
                float(distancias[posicao]),
                int(posicoes_originais[posicao]),
            )
        )
        restantes = restantes[restantes != posicao]

    return ordem


def main() -> None:
    X = pd.read_csv(DATASET_DIR / "dataset_processado.csv")
    meta = pd.read_csv(DATASET_DIR / "dataset_meta.csv")
    popularidade_por_faixa = (
        pd.read_csv(
            DATASET_DIR / "dataset_com_language.csv",
            usecols=["track_id", "popularity"],
        )
        .drop_duplicates("track_id")
        .set_index("track_id")["popularity"]
    )

    if len(X) != len(meta):
        raise ValueError(
            "dataset_processado.csv e dataset_meta.csv precisam ter a mesma "
            "quantidade de linhas e estar na mesma ordem."
        )

    meta["popularity"] = meta["track_id"].map(popularidade_por_faixa)
    if meta["popularity"].isna().any():
        raise ValueError("Não foi possível encontrar a popularidade de todas as faixas.")

    modelo_neighbors = joblib.load(JOBLIBS_DIR / "modelo_neighbors.joblib")
    modelo_kmeans = joblib.load(JOBLIBS_DIR / "modelo_kmeans.joblib")

    if modelo_neighbors.n_features_in_ != X.shape[1]:
        raise ValueError("O modelo NearestNeighbors não corresponde às features do dataset.")
    if modelo_neighbors.n_samples_fit_ != len(X):
        raise ValueError("O modelo NearestNeighbors não corresponde às faixas do dataset.")
    if modelo_kmeans.n_features_in_ != X.shape[1]:
        raise ValueError("O modelo K-Means não corresponde às features do dataset.")
    if len(modelo_kmeans.labels_) != len(X):
        raise ValueError("O modelo K-Means não corresponde às faixas do dataset.")

    quantidade_populares = max(1, int(np.ceil(len(meta) * PERCENTUAL_POPULAR)))
    indices_populares = meta["popularity"].nlargest(quantidade_populares).index.to_numpy()
    if len(indices_populares) < K:
        raise ValueError(f"São necessárias ao menos {K} faixas populares para o experimento.")

    gerador = np.random.default_rng(SEED)
    indices_consulta = gerador.choice(indices_populares, size=K, replace=False)
    registros = []

    for repeticao, indice_consulta in enumerate(indices_consulta, start=1):
        indice_consulta = int(indice_consulta)
        consulta = X.iloc[[indice_consulta]]
        faixa_consulta = meta.iloc[indice_consulta]

        distancias_nn, indices_nn = modelo_neighbors.kneighbors(
            consulta,
            n_neighbors=min(K + 1, modelo_neighbors.n_samples_fit_),
        )
        vizinhos_nn = [
            (int(indice), float(distancia))
            for indice, distancia in zip(indices_nn[0], distancias_nn[0])
            if indice != indice_consulta
        ][:K]

        cluster = modelo_kmeans.labels_[indice_consulta]
        indices_cluster = np.flatnonzero(modelo_kmeans.labels_ == cluster)
        indices_cluster = indices_cluster[indices_cluster != indice_consulta]
        distancias_cluster = euclidean_distances(
            X.iloc[indices_cluster],
            consulta,
        ).ravel()
        vizinhos_proximos = np.argsort(distancias_cluster)[:K]
        vizinhos_kmeans = [
            (int(indices_cluster[posicao]), float(distancias_cluster[posicao]))
            for posicao in vizinhos_proximos
        ]

        for nome_modelo, vizinhos in (
            ("NearestNeighbors", vizinhos_nn),
            ("KMeans", vizinhos_kmeans),
        ):
            indices_vizinhos = np.array([indice for indice, _ in vizinhos])
            distancias_vizinhos = np.array([distancia for _, distancia in vizinhos])
            ordem_ponderada = ordenar_ponderado(
                indices_vizinhos,
                distancias_vizinhos,
                gerador,
            )

            for posicao_ponderada, (
                indice_faixa,
                distancia,
                posicao_original,
            ) in enumerate(
                ordem_ponderada,
                start=1,
            ):
                faixa = meta.iloc[indice_faixa]
                registros.append(
                    {
                        "repeticao": repeticao,
                        "modelo": nome_modelo,
                        "consulta_track_id": faixa_consulta["track_id"],
                        "consulta_track_name": faixa_consulta["track_name"],
                        "consulta_artists": faixa_consulta["artists"],
                        "consulta_popularity": int(faixa_consulta["popularity"]),
                        "posicao_original": posicao_original,
                        "posicao_apos_ordenacao_ponderada": posicao_ponderada,
                        "recomendacao_track_id": faixa["track_id"],
                        "recomendacao_track_name": faixa["track_name"],
                        "recomendacao_artists": faixa["artists"],
                        "distancia": distancia,
                    }
                )

    ARQUIVO_RESULTADOS.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(registros).to_csv(ARQUIVO_RESULTADOS, index=False)
    print(f"Experimento concluído: {K} faixas-semente, {K} vizinhas por modelo.")
    print(f"Resultados salvos em: {ARQUIVO_RESULTADOS}")


if __name__ == "__main__":
    main()