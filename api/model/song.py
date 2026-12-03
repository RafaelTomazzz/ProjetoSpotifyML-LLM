from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
PREPROCESSADOR_PATH = BASE_DIR / "joblibs" / "preprocessador.joblib"
COLUNAS_NUMERICAS = [
    "danceability",
    "energy",
    "loudness",
    "speechiness",
    "acousticness",
    "instrumentalness",
    "liveness",
    "valence",
    "tempo",
    "year",
    "popularity",
    "mode",
]


def _converter_float32(valores):
    return valores.astype(np.float32)


def _analisar_itens(itens):
    return itens


def _normalizar_lista(valor):
    if valor is None:
        return []
    if isinstance(valor, (list, tuple)):
        return [
            str(item).strip()
            for item in valor
            if item is not None and str(item).strip()
        ]
    if pd.isna(valor):
        return []
    texto = str(valor).strip()
    return [texto] if texto else []


@lru_cache(maxsize=1)
def _carregar_preprocessador():
    if not PREPROCESSADOR_PATH.is_file():
        raise FileNotFoundError(
            "Pré-processador não encontrado. Execute preparar-dados.py "
            "para gerar joblibs/preprocessador.joblib."
        )
    return joblib.load(PREPROCESSADOR_PATH)


def _valor_neutro(preprocessador, coluna):
    if coluna == "mode":
        return 0.5

    nome_transformador = "popularity" if coluna == "popularity" else "padronizar"
    scaler = preprocessador.named_transformers_[nome_transformador].named_steps[
        "scaler"
    ]
    colunas = list(scaler.feature_names_in_)
    if coluna not in colunas:
        raise ValueError(
            f"A coluna {coluna!r} não existe no pré-processador ajustado."
        )
    return float(scaler.mean_[colunas.index(coluna)])


class Song:
    def __init__(
        self,
        danceability=None,
        energy=None,
        loudness=None,
        speechiness=None,
        acousticness=None,
        instrumentalness=None,
        liveness=None,
        valence=None,
        tempo=None,
        year=None,
        popularity=None,
        mode=None,
        artists=None,
        genres=None,
        language=None,
    ):
        self.danceability = danceability
        self.energy = energy
        self.loudness = loudness
        self.speechiness = speechiness
        self.acousticness = acousticness
        self.instrumentalness = instrumentalness
        self.liveness = liveness
        self.valence = valence
        self.tempo = tempo
        self.year = year
        self.popularity = popularity
        self.mode = mode
        self.artists = artists
        self.genres = genres
        self.language = language

    def campos_especificados(self):
        """Campos que o pedido realmente informou (não nulos/vazios)."""
        campos = {
            campo
            for campo in COLUNAS_NUMERICAS
            if getattr(self, campo) is not None
            and not pd.isna(getattr(self, campo))
        }
        if _normalizar_lista(self.artists):
            campos.add("artists")
        if _normalizar_lista(self.genres):
            campos.add("genres")
        return campos

    def para_processado(self):
        """Transforma esta música no mesmo formato de songs-processado.csv."""
        dados = {
            "danceability": [self.danceability],
            "energy": [self.energy],
            "loudness": [self.loudness],
            "speechiness": [self.speechiness],
            "acousticness": [self.acousticness],
            "instrumentalness": [self.instrumentalness],
            "liveness": [self.liveness],
            "valence": [self.valence],
            "tempo": [self.tempo],
            "year": [self.year],
            "popularity": [self.popularity],
            "mode": [self.mode],
            "artists": [_normalizar_lista(self.artists)],
            "genres": [_normalizar_lista(self.genres)],
            "language": [self.language or "desconhecido"],
        }
        entrada = pd.DataFrame(dados)
        preprocessador = _carregar_preprocessador()
        for coluna in COLUNAS_NUMERICAS:
            valor = entrada.at[0, coluna]
            if valor is None or pd.isna(valor):
                entrada.at[0, coluna] = _valor_neutro(preprocessador, coluna)
        entrada["mode"] = pd.to_numeric(
            entrada["mode"],
            errors="raise",
        ).astype(np.float32)
        transformado = preprocessador.transform(entrada)
        return pd.DataFrame(
            transformado,
            columns=preprocessador.get_feature_names_out(),
        )