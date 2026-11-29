from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import euclidean_distances


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"
JOBLIBS_DIR = BASE_DIR / "joblibs"
ARQUIVO_RESULTADOS = BASE_DIR / "resultados" / "comparacao_modelos.csv"
ARQUIVO_DADOS = DATASET_DIR / "songs_language_genres.csv"

K = 10
PERCENTUAL_POPULAR = 0.01
SEED = 42


def main() -> None:
    X = pd.read_csv(
        DATASET_DIR / "songs-processado.csv",
        dtype=np.float32,
    )
    meta = pd.read_csv(
        DATASET_DIR / "songs-meta.csv",
        usecols=["id", "name", "popularity"],
    )

    if len(X) != len(meta):
        raise ValueError(
            "songs-processado.csv e songs-meta.csv precisam ter a mesma "
            "quantidade de linhas e estar na mesma ordem."
        )

    dados_por_faixa = pd.read_csv(
        ARQUIVO_DADOS,
        usecols=["id", "artists", "genres", "language"],
    )
    if dados_por_faixa["id"].duplicated().any():
        raise ValueError("Há IDs duplicados em songs_language_genres.csv.")

    dados_por_faixa = dados_por_faixa.set_index("id")
    for coluna in ("artists", "genres", "language"):
        meta[coluna] = meta["id"].map(dados_por_faixa[coluna])
        if meta[coluna].isna().any():
            raise ValueError(
                f"Não foi possível encontrar '{coluna}' para todas as faixas."
            )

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
            for posicao, (indice_faixa, distancia) in enumerate(vizinhos, start=1):
                faixa = meta.iloc[indice_faixa]
                registros.append(
                    {
                        "repeticao": repeticao,
                        "modelo": nome_modelo,
                        "consulta_track_id": faixa_consulta["id"],
                        "consulta_track_name": faixa_consulta["name"],
                        "consulta_artists": faixa_consulta["artists"],
                        "consulta_popularity": int(faixa_consulta["popularity"]),
                        "posicao_recomendacao": posicao,
                        "recomendacao_track_id": faixa["id"],
                        "recomendacao_track_name": faixa["name"],
                        "recomendacao_artists": faixa["artists"],
                        "recomendacao_generos": faixa["genres"],
                        "recomendacao_language": faixa["language"],
                        "distancia": distancia,
                    }
                )

    ARQUIVO_RESULTADOS.parent.mkdir(parents=True, exist_ok=True)
    grupos = pd.DataFrame(registros).groupby(
        ["repeticao", "modelo"],
        sort=False,
    )
    with ARQUIVO_RESULTADOS.open("w", encoding="utf-8", newline="") as arquivo:
        for indice_grupo, (_, grupo) in enumerate(grupos):
            grupo.to_csv(arquivo, index=False, header=indice_grupo == 0)
            if indice_grupo < grupos.ngroups - 1:
                arquivo.write("\n")
    print(f"Experimento concluído: {K} faixas-semente, {K} vizinhas por modelo.")
    print(f"Resultados salvos em: {ARQUIVO_RESULTADOS}")


if __name__ == "__main__":
    main()