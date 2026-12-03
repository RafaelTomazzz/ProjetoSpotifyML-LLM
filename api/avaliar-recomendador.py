"""Compara o baseline (NearestNeighbors em 312 dimensões) com o novo motor.

Pedidos sintéticos imitam a LLM: partem de uma faixa real (não regional),
informam 3 atributos de áudio e, em 60% dos casos, um gênero da faixa; o
resto fica ``null``. Métricas (top-10, média sobre os pedidos):

  regional      fração de faixas de região fora do escopo (k-pop, bollywood...)
  acerto_genero fração de recomendações que têm o gênero pedido
  erro_audio    |z recomendada - z pedido| médio nos atributos informados
  artistas      artistas distintos no top-10
  cobertura     faixas distintas / posições recomendadas (anti-hubness)
  tempo_ms      latência por pedido

Também mede o contraste relativo e a dimensionalidade intrínseca do espaço
original de 312 dimensões vs. o novo (12 de áudio + gêneros esparsos).

Uso:  python avaliar-recomendador.py [n_pedidos]
Saída: resultados/avaliacao_backend.csv
"""

import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from model.recomendador import (
    CAMPOS_NUMERICOS,
    Alvo,
    _padronizadores,
    carregar_catalogo,
    consulta_de_song,
    recomendar,
)
from model.song import Song

warnings.filterwarnings("ignore")
BASE_DIR = Path(__file__).resolve().parent
SAIDA = BASE_DIR / "resultados" / "avaliacao_backend.csv"
CAMPOS_PEDIDO = ("danceability", "energy", "valence", "acousticness", "tempo", "loudness")
SEMENTE = 42


def montar_pedidos(catalogo, n, gerador):
    media, desvio = _padronizadores()
    candidatas = np.flatnonzero(
        (catalogo.codigo_regiao == 0) & (catalogo.idiomas == "en")
    )
    pedidos = []
    while len(pedidos) < n:
        i = int(gerador.choice(candidatas))
        campos = gerador.choice(CAMPOS_PEDIDO, size=3, replace=False)
        valores = {
            c: float(catalogo.num[i, CAMPOS_NUMERICOS.index(c)]
                     * desvio[CAMPOS_NUMERICOS.index(c)]
                     + media[CAMPOS_NUMERICOS.index(c)])
            for c in campos
        }
        genero = None
        especificos = [g for g in catalogo.generos[i] if not g.startswith("main_")]
        if especificos and gerador.random() < 0.6:
            genero = especificos[int(gerador.integers(len(especificos)))]
            valores["genres"] = [genero]
        pedidos.append((i, valores, genero))
    return pedidos


def metricas(catalogo, pedidos, resultados, tempos, nome):
    regional, acerto, erro, artistas, vistas, total = [], [], [], [], set(), 0
    for (i, valores, genero), r in zip(pedidos, resultados):
        indices = [catalogo.id_para_indice[x] for x in r["id"]]
        regional.append(np.mean(catalogo.codigo_regiao[indices] > 0))
        if genero:
            acerto.append(np.mean([genero in catalogo.generos[j] for j in indices]))
        z = [
            abs(catalogo.num[j, CAMPOS_NUMERICOS.index(c)]
                - (valores[c] - _padronizadores()[0][CAMPOS_NUMERICOS.index(c)])
                / _padronizadores()[1][CAMPOS_NUMERICOS.index(c)])
            for j in indices for c in valores if c != "genres"
        ]
        erro.append(np.mean(z))
        artistas.append(len({catalogo.artistas[j][0] if catalogo.artistas[j] else "" for j in indices}))
        vistas.update(indices)
        total += len(indices)
    return {
        "modelo": nome,
        "regional": round(float(np.mean(regional)), 4),
        "acerto_genero": round(float(np.mean(acerto)), 3),
        "erro_audio": round(float(np.mean(erro)), 3),
        "artistas": round(float(np.mean(artistas)), 2),
        "cobertura": round(len(vistas) / total, 3),
        "tempo_ms": round(float(np.mean(tempos)) * 1000, 1),
    }


def dimensionalidade(catalogo, gerador, n_consultas=200):
    """Contraste relativo e dimensionalidade intrínseca (μ²/2σ²)."""
    def calcular(distancias):
        rc = (distancias.max() - np.partition(distancias, 1)[1]) / max(
            np.partition(distancias, 1)[1], 1e-6
        )
        return rc, distancias.mean() ** 2 / (2 * distancias.var())

    linhas = []
    pontos = gerador.choice(len(catalogo), n_consultas, replace=False)
    # novo espaço: áudio + gêneros esparsos
    rcs, ids = [], []
    for p in pontos:
        genero = np.asarray(catalogo.gen[p].todense()).ravel()
        alvo = Alvo(catalogo.num[p], tuple(range(len(CAMPOS_NUMERICOS))),
                    genero if genero.any() else None)
        d = catalogo.distancias(alvo)
        d[p] = np.inf
        d = d[np.isfinite(d)]
        rc, idim = calcular(d)
        rcs.append(rc), ids.append(idim)
    linhas.append({"espaco": "novo: 12 áudio + 764 gêneros esparsos (cosseno/IDF)",
                   "contraste_relativo": round(float(np.median(rcs)), 1),
                   "dim_intrinseca": round(float(np.mean(ids)), 1)})

    import joblib
    X = np.asarray(joblib.load(BASE_DIR / "joblibs" / "modelo_neighbors.joblib")._fit_X)
    sq = np.einsum("ij,ij->i", X, X)
    rcs, ids = [], []
    for p in pontos:
        d = np.sqrt(np.maximum(sq - 2 * X @ X[p] + sq[p], 0))
        d[p] = np.inf
        d = d[np.isfinite(d)]
        rc, idim = calcular(d)
        rcs.append(rc), ids.append(idim)
    linhas.append({"espaco": "baseline: 312 dimensões densas (SVD) euclidiano",
                   "contraste_relativo": round(float(np.median(rcs)), 1),
                   "dim_intrinseca": round(float(np.mean(ids)), 1)})
    return pd.DataFrame(linhas)


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    gerador = np.random.default_rng(SEMENTE)
    catalogo = carregar_catalogo()
    pedidos = montar_pedidos(catalogo, n, gerador)

    from recomendar import recomendar_musicas_por_song_baseline

    linhas = []
    for nome, funcao in (
        ("baseline (NN 312d + imputação)", recomendar_musicas_por_song_baseline),
        ("novo motor", lambda s: recomendar(catalogo, consulta_de_song(catalogo, s))),
    ):
        resultados, tempos = [], []
        for _, valores, _ in pedidos:
            inicio = time.perf_counter()
            resultados.append(funcao(Song(**valores)))
            tempos.append(time.perf_counter() - inicio)
        linhas.append(metricas(catalogo, pedidos, resultados, tempos, nome))
        print(linhas[-1], flush=True)

    tabela = pd.DataFrame(linhas)
    SAIDA.parent.mkdir(exist_ok=True)
    tabela.to_csv(SAIDA, index=False)
    print("\n" + tabela.to_string(index=False))

    dim = dimensionalidade(catalogo, gerador)
    dim.to_csv(SAIDA.with_name("avaliacao_dimensionalidade.csv"), index=False)
    print("\n" + dim.to_string(index=False))


if __name__ == "__main__":
    main()
