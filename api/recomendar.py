from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from sklearn.neighbors import NearestNeighbors

from model.song import Song


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"
JOBLIBS_DIR = BASE_DIR / "joblibs"
ARTISTAS_PATH = DATASET_DIR / "artists.csv"
COLUNAS_RETORNO = ["id", "name", "album_name", "popularity"]
QUANTIDADE_RECOMENDACOES = 10


@lru_cache(maxsize=1)
def _carregar_artistas() -> pd.DataFrame:
    artistas = pd.read_csv(
        ARTISTAS_PATH,
        usecols=["id", "name"],
        dtype={"id": str, "name": str},
    )
    artistas["nome_normalizado"] = (
        artistas["name"].fillna("").str.strip().str.casefold()
    )
    return artistas


@lru_cache(maxsize=1)
def _carregar_modelo() -> NearestNeighbors:
    return joblib.load(JOBLIBS_DIR / "modelo_neighbors.joblib")


@lru_cache(maxsize=1)
def _carregar_metadados() -> pd.DataFrame:
    metadados = pd.read_csv(
        DATASET_DIR / "songs-meta.csv",
        usecols=COLUNAS_RETORNO,
        dtype={"id": str},
    )
    if metadados["id"].duplicated().any():
        raise ValueError("Há IDs duplicados em songs-meta.csv.")
    return metadados


def buscar_id_artista(nome_artista: str) -> str:
    """Retorna o ID do primeiro artista com o nome informado."""
    if not isinstance(nome_artista, str) or not nome_artista.strip():
        raise ValueError("O nome do artista não pode ser vazio.")

    nome_normalizado = nome_artista.strip().casefold()
    artistas = _carregar_artistas()
    correspondencias = artistas.loc[
        artistas["nome_normalizado"] == nome_normalizado,
        "id",
    ]
    if correspondencias.empty:
        raise ValueError(f"Não foi encontrado um artista com o nome {nome_artista!r}.")

    return correspondencias.iloc[0]


def recomendar_musicas_por_song(song: Song, perfil=None) -> pd.DataFrame:
    """Recomenda a partir do pedido da LLM (e do perfil do usuário, se houver).

    Usa o motor de model/recomendador.py: subespaço da consulta, bloqueio de
    bolha regional e content-based filtering.
    """
    from model.recomendador import recomendar_por_song

    return recomendar_por_song(song, perfil)


def recomendar_musicas_por_song_baseline(song: Song) -> pd.DataFrame:
    """Baseline original: NearestNeighbors euclidiano em 312 dimensões.

    Mantido apenas para comparação em avaliar-recomendador.py.
    """
    metadados = _carregar_metadados()
    modelo = _carregar_modelo()
    consulta = song.para_processado()

    if modelo.n_samples_fit_ != len(metadados):
        raise ValueError(
            "O modelo NearestNeighbors não corresponde às faixas de songs-meta.csv."
        )
    if modelo.n_features_in_ != consulta.shape[1]:
        raise ValueError(
            "O vetor da música não corresponde às características usadas pelo modelo."
        )

    vizinhos_solicitados = min(QUANTIDADE_RECOMENDACOES, modelo.n_samples_fit_)
    distancias, indices_vizinhos = modelo.kneighbors(
        consulta.to_numpy(),
        n_neighbors=vizinhos_solicitados,
    )
    indices = [int(indice) for indice in indices_vizinhos[0]]
    resultado = metadados.iloc[indices].copy()
    resultado["distancia"] = [float(distancia) for distancia in distancias[0]]
    return resultado.reset_index(drop=True)


def recomendar_musicas(id_musica: str) -> pd.DataFrame:
    """Retorna as 10 faixas mais próximas da faixa informada."""
    metadados = _carregar_metadados()
    indices = metadados.index[metadados["id"] == id_musica]
    if indices.empty:
        raise ValueError(f"Não foi encontrada uma música com o ID {id_musica!r}.")

    modelo = _carregar_modelo()
    if modelo.n_samples_fit_ != len(metadados):
        raise ValueError(
            "O modelo NearestNeighbors não corresponde às faixas de songs-meta.csv."
        )

    indice_musica = int(indices[0])
    vizinhos_solicitados = min(
        QUANTIDADE_RECOMENDACOES + 1,
        modelo.n_samples_fit_,
    )
    distancias, indices_vizinhos = modelo.kneighbors(
        modelo._fit_X[indice_musica:indice_musica + 1],
        n_neighbors=vizinhos_solicitados,
    )

    recomendacoes = [
        (int(indice), float(distancia))
        for indice, distancia in zip(indices_vizinhos[0], distancias[0])
        if indice != indice_musica
    ][:QUANTIDADE_RECOMENDACOES]
    resultado = metadados.iloc[[indice for indice, _ in recomendacoes]].copy()
    resultado["distancia"] = [distancia for _, distancia in recomendacoes]
    return resultado.reset_index(drop=True)


def main() -> None:
    id_musica = input(
        "Informe o ID Spotify da música para recomendações. "
        "Ele deve existir em datasets/songs-meta.csv "
        "(exemplo: 0Prct5TDjAnEgIqbxcldY9): "
    ).strip()
    recomendacoes = recomendar_musicas(id_musica)
    print("\nMúsicas recomendadas:")
    print(recomendacoes.to_string(index=False))


if __name__ == "__main__":
    main()
