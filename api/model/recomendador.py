"""Motor de recomendação: vizinhos mais próximos + filtragem baseada em conteúdo.

Diferenças em relação ao NearestNeighbors sobre as 312 dimensões do
``preparar-dados.py`` (o baseline, mantido em ``recomendar.py`` legado):

1. **Dimensionalidade.** Os blocos SVD de gêneros (764 -> 100) e artistas
   (69 mil -> 200) apagavam gêneros raros (k-pop pedido explicitamente
   recuperava blues) e quase não tinham sinal. Aqui o áudio continua com 12
   dimensões padronizadas e os gêneros usam o multi-hot *exato* (764
   dimensões esparsas, ponderadas por IDF, distância de cosseno). Artistas
   viram centróides de suas faixas.
2. **Subespaço da consulta.** A distância só considera as dimensões que o
   pedido informa; atributos ``null`` da LLM não são mais imputados com a
   média (o que deslocava a consulta para uma região vazia do espaço).
3. **Bolha regional.** Faixas de regiões fora do escopo do usuário (k-pop,
   j-pop, bollywood...) são bloqueadas, salvo se pedido ou perfil as incluam.
4. **Content-based filtering.** A consulta é combinada com o perfil do
   usuário (centróide das faixas, gêneros e artistas curtidos).
5. Deduplica versões da mesma faixa e limita faixas por artista.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy import sparse

from model.regioes import regiao_de_generos, regiao_de_idioma

BASE_DIR = Path(__file__).resolve().parent.parent
MATRIZ_PATH = BASE_DIR / "joblibs" / "matriz_features.npy"
CATALOGO_PATH = BASE_DIR / "datasets" / "songs-catalogo.pkl"

CAMPOS_NUMERICOS = (
    "danceability", "energy", "loudness", "speechiness", "acousticness",
    "instrumentalness", "liveness", "valence", "tempo", "year",
    "popularity", "mode",
)
N_NUM = len(CAMPOS_NUMERICOS)
COL_POPULARIDADE = CAMPOS_NUMERICOS.index("popularity")
#: popularidade não entra no perfil: viraria viés de "só os hits".
COLUNAS_PERFIL = tuple(i for i in range(N_NUM) if i != COL_POPULARIDADE)

#: distância² = Σ (Δz)² nas colunas de áudio ativas + PESO_GEN · 2(1 − sim_gêneros).
PESO_GEN = 4.0
#: peso da cobertura (vs. cosseno) na similaridade de gêneros.
ALFA_COBERTURA = 0.6
#: peso do perfil quando há consulta *e* perfil.
LAMBDA_PERFIL = 0.35
#: peso das faixas dos artistas citados ao preencher o que o pedido não disse.
PESO_ARTISTA_REFERENCIA = 0.5
#: desconto máximo (fração da distância média) dado às faixas mais populares.
BONUS_POPULARIDADE = 0.05
QUANTIDADE_PADRAO = 10
MAX_POR_ARTISTA = 2
CANDIDATOS = 400
MIN_FAIXAS_IDIOMA = 30
FAIXAS_POR_ARTISTA = 15
MAX_INTERESSES = 12
MAX_INTERESSES_FAIXAS = 4

IDIOMAS_POR_NOME = {
    "portugues": "pt", "português": "pt", "portuguese": "pt",
    "ingles": "en", "inglês": "en", "english": "en",
    "espanhol": "es", "spanish": "es", "español": "es",
    "frances": "fr", "francês": "fr", "french": "fr",
    "italiano": "it", "italian": "it", "alemao": "de", "alemão": "de",
    "german": "de", "japones": "ja", "japonês": "ja", "japanese": "ja",
    "coreano": "ko", "korean": "ko", "chines": "zh", "chinês": "zh",
    "chinese": "zh", "hindi": "hi",
}


def normalizar_idioma(idioma: str | None) -> str | None:
    if not isinstance(idioma, str) or not idioma.strip():
        return None
    chave = idioma.strip().casefold()
    return IDIOMAS_POR_NOME.get(chave, chave[:2] if len(chave) > 3 else chave)


def _chave_titulo(nome: str) -> str:
    nome = str(nome).casefold().split(" - ")[0]
    nome = re.sub(r"[\(\[].*?[\)\]]", "", nome)
    return re.sub(r"\s+", " ", nome).strip()


def _nomes(itens: Iterable[Any] | None) -> list[str]:
    """Aceita strings ou dicts do front (``{"name": ...}``)."""
    saida = []
    for item in itens or []:
        if isinstance(item, dict):
            item = next(
                (item[c] for c in ("name", "nome", "genre") if c in item), None
            )
        if item is not None and str(item).strip():
            saida.append(str(item).strip())
    return saida


def _ids(itens: Iterable[Any] | None) -> list[str]:
    saida = []
    for item in itens or []:
        if isinstance(item, dict):
            item = item.get("id")
        if item is not None and str(item).strip():
            saida.append(str(item).strip())
    return saida


GENEROS_PRINCIPAIS = frozenset({
    "rock", "pop", "hip-hop", "electronic", "r&b", "country", "jazz",
    "blues", "classical", "folk", "metal", "punk", "reggae",
})


@dataclass
class Alvo:
    """Ponto de consulta: áudio (z-scores) + gêneros + regiões permitidas."""

    num: np.ndarray = field(default_factory=lambda: np.zeros(N_NUM, np.float32))
    colunas: tuple[int, ...] = ()
    genero: np.ndarray | None = None
    regioes: set[str] = field(default_factory=set)

    @property
    def vazio(self) -> bool:
        return not self.colunas and self.genero is None


@dataclass
class Perfil:
    """Perfil content-based: o que o usuário já curtiu."""

    interesses: list[Alvo] = field(default_factory=list)
    ids_curtidos: set[str] = field(default_factory=set)
    resumo: dict[str, Any] = field(default_factory=dict)

    @property
    def vazio(self) -> bool:
        return not any(not i.vazio for i in self.interesses)

    @property
    def regioes(self) -> set[str]:
        return set().union(*(i.regioes for i in self.interesses)) if self.interesses else set()


class Catalogo:
    """Faixas com áudio padronizado, gêneros esparsos e metadados."""

    def __init__(
        self,
        num: np.ndarray,
        meta: pd.DataFrame,
        artistas: list[list[str]],
        generos: list[list[str]],
        idiomas: Iterable[str],
        regioes: Iterable[str | None],
    ) -> None:
        num = np.ascontiguousarray(num, dtype=np.float32)
        if num.ndim != 2 or num.shape[1] != N_NUM:
            raise ValueError(f"O bloco de áudio deve ter {N_NUM} colunas.")
        if not (len(num) == len(meta) == len(artistas) == len(generos)):
            raise ValueError("Matriz e metadados precisam estar alinhados.")
        self.num = num
        self.meta = meta.reset_index(drop=True)
        self.artistas = artistas
        self.generos = generos
        self.idiomas = np.asarray(list(idiomas), dtype=object)

        regioes = [r if isinstance(r, str) else None for r in regioes]
        self.nomes_regiao = sorted({r for r in regioes if r})
        codigos = {r: i + 1 for i, r in enumerate(self.nomes_regiao)}
        self._codigos = codigos
        self.codigo_regiao = np.array(
            [codigos.get(r, 0) for r in regioes], dtype=np.int8
        )

        self.ids = self.meta["id"].astype(str).to_numpy()
        self.id_para_indice = {i: n for n, i in enumerate(self.ids)}
        self.popularidade = self.meta["popularity"].to_numpy(dtype=np.float32)
        self._indice_artistas: dict[str, np.ndarray] | None = None
        self._construir_generos()

    def __len__(self) -> int:
        return len(self.meta)

    # ---- gêneros: multi-hot esparso, ponderado por IDF, norma 1 ---------
    def _construir_generos(self) -> None:
        vocabulario: dict[str, int] = {}
        linhas, colunas = [], []
        for i, lista in enumerate(self.generos):
            for g in set(lista):
                linhas.append(i)
                colunas.append(vocabulario.setdefault(g, len(vocabulario)))
        n_generos = max(len(vocabulario), 1)
        binaria = sparse.csr_matrix(
            (np.ones(len(linhas), np.float32), (linhas, colunas)),
            shape=(len(self), n_generos),
        )
        frequencia = np.maximum(np.asarray(binaria.sum(axis=0)).ravel(), 1.0)
        self.idf = (np.log(len(self) / frequencia) + 1.0).astype(np.float32)
        self.gen_bin = binaria
        ponderada = binaria.multiply(self.idf[None, :]).tocsr()
        normas = np.sqrt(np.asarray(ponderada.multiply(ponderada).sum(axis=1)).ravel())
        normas[normas == 0] = 1.0
        self.gen = sparse.diags(1.0 / normas).dot(ponderada).tocsr().astype(np.float32)
        self.vocabulario_generos = vocabulario

    def vetor_generos(self, nomes: Iterable[str]) -> np.ndarray | None:
        """Vetor unitário (n_generos) dos gêneros conhecidos; None se nenhum."""
        v = np.zeros(self.gen.shape[1], dtype=np.float32)
        for nome in nomes:
            base = str(nome).strip().casefold()
            for candidato in (base, f"main_{base}"):
                coluna = self.vocabulario_generos.get(candidato)
                if coluna is not None:
                    v[coluna] += self.idf[coluna]
        norma = float(np.linalg.norm(v))
        return v / norma if norma else None

    # ---- consultas auxiliares -------------------------------------------
    def regiao(self, indice: int) -> str | None:
        codigo = int(self.codigo_regiao[indice])
        return self.nomes_regiao[codigo - 1] if codigo else None

    def mascara_regioes(self, permitidas: Iterable[str]) -> np.ndarray:
        """True onde a faixa não é regional ou a região é permitida."""
        codigos = [self._codigos[r] for r in permitidas if r in self._codigos]
        return (self.codigo_regiao == 0) | np.isin(self.codigo_regiao, codigos)

    def indices_do_artista(self, nome: str) -> np.ndarray:
        if self._indice_artistas is None:
            construido: dict[str, list[int]] = {}
            for i, lista in enumerate(self.artistas):
                for artista in lista:
                    construido.setdefault(artista.casefold(), []).append(i)
            self._indice_artistas = {
                k: np.asarray(v, dtype=np.int64) for k, v in construido.items()
            }
        return self._indice_artistas.get(
            nome.strip().casefold(), np.empty(0, dtype=np.int64)
        )

    def melhores_do_artista(self, nome: str, n: int = FAIXAS_POR_ARTISTA) -> np.ndarray:
        faixas = self.indices_do_artista(nome)
        return faixas[np.argsort(-self.popularidade[faixas])[:n]]

    # ---- vitrine: registros, busca, populares, gêneros -------------------
    def registros(self, indices) -> pd.DataFrame:
        """Faixas no mesmo formato devolvido pelas recomendações."""
        indices = [int(i) for i in indices]
        quadro = self.meta.iloc[indices][
            ["id", "name", "album_name", "popularity"]
        ].copy()
        quadro["artists"] = [self.artistas[i] for i in indices]
        quadro["genres"] = [_generos_legiveis(self.generos[i]) for i in indices]
        quadro["language"] = [self.idiomas[i] for i in indices]
        quadro["regiao"] = [self.regiao(i) for i in indices]
        return quadro.reset_index(drop=True)

    def buscar(self, texto: str, limite: int = 20) -> pd.DataFrame:
        """Busca por nome da faixa ou artista (todas as palavras), por popularidade."""
        palavras = [p for p in str(texto).casefold().split() if p]
        if not palavras:
            return self.registros([])
        if getattr(self, "_texto_busca", None) is None:
            self._texto_busca = pd.Series(
                [
                    f"{n} {', '.join(a)}".casefold()
                    for n, a in zip(self.meta["name"].fillna(""), self.artistas)
                ]
            )
        achou = np.ones(len(self), dtype=bool)
        for palavra in palavras:
            achou &= self._texto_busca.str.contains(
                palavra, regex=False
            ).to_numpy()
        candidatos = np.flatnonzero(achou)
        melhores = candidatos[np.argsort(-self.popularidade[candidatos])[: limite * 3]]
        return self._sem_repeticoes(melhores, limite)

    def populares(self, limite: int = 24, genero: str | None = None) -> pd.DataFrame:
        """Mais populares fora de regiões regionais, no máx. 1 por artista."""
        valido = self.codigo_regiao == 0
        if genero:
            vetor = self.vetor_generos([genero])
            if vetor is None:
                return self.registros([])
            valido &= np.asarray(self.gen_bin @ (vetor > 0).astype(np.float32)).ravel() > 0
        natal = self.vocabulario_generos.get("christmas")
        if natal is not None and (genero or "").casefold() != "christmas":
            valido &= self.gen_bin[:, natal].toarray().ravel() == 0  # sazonal
        candidatos = np.flatnonzero(valido)
        melhores = candidatos[np.argsort(-self.popularidade[candidatos])[: limite * 20]]
        return self._sem_repeticoes(melhores, limite, max_por_artista=1)

    def _sem_repeticoes(self, indices, limite, max_por_artista=3) -> pd.DataFrame:
        escolhidos, titulos, por_artista = [], set(), {}
        for i in map(int, indices):
            artistas = self.artistas[i]
            principal = artistas[0].casefold() if artistas else ""
            chave = (_chave_titulo(self.meta.at[i, "name"]), principal)
            if chave in titulos or por_artista.get(principal, 0) >= max_por_artista:
                continue
            titulos.add(chave)
            por_artista[principal] = por_artista.get(principal, 0) + 1
            escolhidos.append(i)
            if len(escolhidos) == limite:
                break
        return self.registros(escolhidos)

    def generos_populares(
        self, limite: int = 40, principais: bool = False
    ) -> list[dict[str, Any]]:
        """Gêneros mais frequentes (sem os regionais), com nome para exibição.

        Com ``principais=True`` retorna só os gêneros amplos (rock, pop,
        hip-hop...), sem subgêneros como post-hardcore ou yacht rock.
        """
        frequencia = np.asarray(self.gen_bin.sum(axis=0)).ravel()
        nomes = sorted(self.vocabulario_generos, key=self.vocabulario_generos.get)
        saida = []
        for coluna in np.argsort(-frequencia):
            nome = nomes[int(coluna)]
            base = nome[len("main_"):] if nome.startswith("main_") else nome
            if regiao_de_generos([base]) or any(s["valor"] == base for s in saida):
                continue
            if principais and base not in GENEROS_PRINCIPAIS:
                continue
            saida.append({"valor": base, "faixas": int(frequencia[coluna])})
            if len(saida) == limite:
                break
        return saida

    def distancias(self, alvo: Alvo) -> np.ndarray:
        """√(Σ Δz² nas colunas ativas + PESO_GEN · 2(1 − sim_gêneros))."""
        total = np.zeros(len(self), dtype=np.float32)
        if alvo.colunas:
            cols = list(alvo.colunas)
            diff = self.num[:, cols] - alvo.num[cols][None, :]
            total += np.einsum("ij,ij->i", diff, diff)
        if alvo.genero is not None:
            total += PESO_GEN * 2.0 * (1.0 - self.similaridade_generos(alvo.genero))
        return np.sqrt(np.maximum(total, 0.0))

    def similaridade_generos(self, q: np.ndarray) -> np.ndarray:
        """Mistura de cobertura (fração do peso dos gêneros pedidos que a
        faixa possui; gêneros extras da faixa não penalizam) e cosseno."""
        massa = float(q.sum())
        cobertura = np.asarray(self.gen_bin @ (q / massa)).ravel() if massa > 0 else 0.0
        cosseno = np.asarray(self.gen @ q).ravel()
        return ALFA_COBERTURA * cobertura + (1.0 - ALFA_COBERTURA) * cosseno


# --------------------------------------------------------------------------
# Perfil (content-based) e consulta
# --------------------------------------------------------------------------
def _alvo_de_faixas(catalogo: Catalogo, indices, pesos, colunas) -> Alvo:
    idx = np.asarray(indices)
    w = np.asarray(pesos, dtype=np.float32)
    w = w / w.sum()
    num = (w @ catalogo.num[idx]).astype(np.float32)
    gen = np.asarray(catalogo.gen[idx].T @ w).ravel().astype(np.float32)
    norma = float(np.linalg.norm(gen))
    regioes = {
        r for r in (catalogo.regiao(int(i)) for i in idx) if r
    }
    return Alvo(num, tuple(colunas), gen / norma if norma else None, regioes)


def construir_perfil(
    catalogo: Catalogo,
    musicas: Iterable[Any] | None = None,
    generos: Iterable[Any] | None = None,
    artistas: Iterable[Any] | None = None,
) -> Perfil:
    """Centróide das faixas curtidas (peso 1) e das melhores faixas dos
    artistas curtidos (peso 0,5), misturado ao vetor dos gêneros curtidos."""
    ids = _ids(musicas)
    nomes_artistas = _nomes(artistas)
    nomes_generos = _nomes(generos)

    indices, pesos = [], []
    for i in ids:
        if i in catalogo.id_para_indice:
            indices.append(catalogo.id_para_indice[i])
            pesos.append(1.0)
    n_faixas = len(indices)
    encontrados, ausentes = [], []
    for artista in nomes_artistas:
        melhores = catalogo.melhores_do_artista(artista)
        if len(melhores):
            encontrados.append(artista)
            indices.extend(int(i) for i in melhores)
            pesos.extend([PESO_ARTISTA_REFERENCIA] * len(melhores))
        else:
            ausentes.append(artista)

    # Um interesse por grupo de gênero principal das faixas curtidas, por
    # artista e por gênero declarado: a média de gostos distintos (jazz +
    # metal) não representa nenhum deles, então o perfil é multimodal.
    interesses: list[Alvo] = []
    grupos: dict[str, list[int]] = {}
    for i in indices[:n_faixas]:
        principal = next(
            (g for g in catalogo.generos[i] if g.startswith("main_")), "main_?"
        )
        grupos.setdefault(principal, []).append(i)
    for faixas in sorted(grupos.values(), key=len, reverse=True)[:MAX_INTERESSES_FAIXAS]:
        interesses.append(
            _alvo_de_faixas(catalogo, faixas, [1.0] * len(faixas), COLUNAS_PERFIL)
        )
    for artista in encontrados:
        melhores = catalogo.melhores_do_artista(artista)
        interesses.append(
            _alvo_de_faixas(
                catalogo, melhores, [1.0] * len(melhores), COLUNAS_PERFIL
            )
        )
    desconhecidos = []
    for g in nomes_generos:
        vetor = catalogo.vetor_generos([g])
        if vetor is None:
            desconhecidos.append(g)
            continue
        regioes = {regiao_de_generos([g])} - {None}
        interesses.append(Alvo(genero=vetor, regioes=regioes))
    interesses = interesses[:MAX_INTERESSES]

    contagem: dict[str, int] = {}
    for i in indices[:n_faixas]:
        for g in catalogo.generos[i]:
            if not g.startswith("main_"):
                contagem[g] = contagem.get(g, 0) + 1
    perfil = Perfil(interesses, set(ids))
    centroide = (
        _alvo_de_faixas(catalogo, indices[:n_faixas], [1.0] * n_faixas, COLUNAS_PERFIL)
        if n_faixas else Alvo()
    )
    perfil.resumo = {
        "faixas_curtidas": n_faixas,
        "artistas_curtidos": encontrados,
        "artistas_fora_do_catalogo": ausentes,
        "generos_curtidos": nomes_generos,
        "generos_fora_do_catalogo": desconhecidos,
        "generos_frequentes": [
            g for g, _ in sorted(contagem.items(), key=lambda x: -x[1])[:5]
        ],
        "interesses": len(interesses),
        "regioes": sorted(perfil.regioes),
        "tracos_de_audio": _descrever_audio(centroide),
    }
    return perfil


def _descrever_audio(alvo: Alvo) -> dict[str, str]:
    """Descreve o centróide em desvios-padrão da média do catálogo."""
    if not alvo.colunas:
        return {}
    saida = {}
    for campo in ("danceability", "energy", "valence", "acousticness", "tempo"):
        z = float(alvo.num[CAMPOS_NUMERICOS.index(campo)])
        saida[campo] = (
            "acima da média" if z > 0.4 else "abaixo da média" if z < -0.4 else "na média"
        )
    return saida


@lru_cache(maxsize=1)
def _padronizadores() -> tuple[np.ndarray, np.ndarray]:
    """Média e desvio dos 12 campos numéricos, tirados do preprocessador."""
    from model.song import _carregar_preprocessador

    pre = _carregar_preprocessador()
    media = np.zeros(N_NUM, dtype=np.float64)
    desvio = np.ones(N_NUM, dtype=np.float64)
    for nome in ("padronizar", "popularity"):
        scaler = pre.named_transformers_[nome].named_steps["scaler"]
        for campo, m, s in zip(scaler.feature_names_in_, scaler.mean_, scaler.scale_):
            media[CAMPOS_NUMERICOS.index(campo)] = m
            desvio[CAMPOS_NUMERICOS.index(campo)] = s
    return media, desvio  # 'mode' passa direto (0/1)


def _valor_numerico(song: Any, campo: str):
    valor = getattr(song, campo, None)
    return None if valor is None or pd.isna(valor) else float(valor)


def consulta_de_song(catalogo: Catalogo, song: Any) -> Alvo:
    """Converte o ``Song`` montado pela LLM em um alvo no subespaço informado.

    Atributos informados valem como estão. Artistas citados funcionam como
    referência: o que o pedido não disse (áudio e gêneros) é preenchido com o
    centróide das faixas desses artistas.
    """
    media, desvio = _padronizadores()
    num = np.zeros(N_NUM, dtype=np.float32)
    colunas = []
    for i, campo in enumerate(CAMPOS_NUMERICOS):
        valor = _valor_numerico(song, campo)
        if valor is not None:
            num[i] = (valor - media[i]) / desvio[i]
            colunas.append(i)

    generos = _nomes(song.genres)
    genero = catalogo.vetor_generos(generos)
    regioes: set[str] = set()
    for g in generos:
        regiao = regiao_de_generos([g])
        if regiao:
            regioes.add(regiao)
    regiao_idioma = regiao_de_idioma(normalizar_idioma(song.language))
    if regiao_idioma:
        regioes.add(regiao_idioma)

    indices = []
    for artista in _nomes(song.artists):
        indices.extend(int(i) for i in catalogo.melhores_do_artista(artista))
    if indices:
        referencia = _alvo_de_faixas(
            catalogo, indices, [PESO_ARTISTA_REFERENCIA] * len(indices), COLUNAS_PERFIL
        )
        regioes |= referencia.regioes
        for i in referencia.colunas:
            if i not in colunas:
                num[i] = referencia.num[i]
                colunas.append(i)
        if genero is None:
            genero = referencia.genero
        elif referencia.genero is not None:
            misto = 0.7 * genero + 0.3 * referencia.genero
            genero = misto / np.linalg.norm(misto)
    return Alvo(num, tuple(sorted(colunas)), genero, regioes)


# --------------------------------------------------------------------------
# Recomendação
# --------------------------------------------------------------------------
def _generos_legiveis(generos: list[str], limite: int = 5) -> list[str]:
    """Gêneros específicos; se só houver o principal, mostra-o sem o prefixo."""
    especificos = [g for g in generos if not g.startswith("main_")]
    base = especificos or [g[len("main_"):] for g in generos]
    return base[:limite]


def _distancia_perfil(
    catalogo: Catalogo, perfil: Perfil
) -> tuple[np.ndarray, np.ndarray]:
    """Menor distância (normalizada pela média) entre a faixa e qualquer
    interesse do perfil, e qual interesse foi o mais próximo."""
    melhor = np.full(len(catalogo), np.inf, dtype=np.float32)
    quem = np.zeros(len(catalogo), dtype=np.int16)
    for j, interesse in enumerate(perfil.interesses):
        if interesse.vazio:
            continue
        d = catalogo.distancias(interesse)
        d = d / max(float(d.mean()), 1e-9)
        mais_perto = d < melhor
        melhor = np.where(mais_perto, d, melhor)
        quem = np.where(mais_perto, j, quem)
    return melhor, quem


def recomendar(
    catalogo: Catalogo,
    consulta: Alvo | None = None,
    perfil: Perfil | None = None,
    quantidade: int = QUANTIDADE_PADRAO,
    idioma: str | None = None,
    lambda_perfil: float = LAMBDA_PERFIL,
    max_por_artista: int = MAX_POR_ARTISTA,
    excluir_ids: Iterable[str] = (),
    permitir_regionais: bool = False,
) -> pd.DataFrame:
    """Top-N. Sem consulta usa só o perfil; sem ambos, as mais populares."""
    usa_consulta = consulta is not None and not consulta.vazio
    usa_perfil = perfil is not None and not perfil.vazio
    n = len(catalogo)

    interesse_da_faixa = None
    if usa_perfil:
        dp, interesse_da_faixa = _distancia_perfil(catalogo, perfil)
    if usa_consulta and usa_perfil:
        dq = catalogo.distancias(consulta)
        score = (
            (1 - lambda_perfil) * dq / max(float(dq.mean()), 1e-9)
            + lambda_perfil * dp
        )
    elif usa_consulta:
        score = catalogo.distancias(consulta)
    elif usa_perfil:
        score = dp
    else:
        score = (100.0 - catalogo.popularidade).astype(np.float32)

    if usa_consulta or usa_perfil:
        # Desempate por popularidade: sem isso, faixas com distância idêntica
        # (ex.: só o gênero foi informado) saem na ordem do dataset.
        escala = max(float(np.mean(score)), 1e-6)
        score = score - BONUS_POPULARIDADE * escala * (catalogo.popularidade / 100.0)

    valido = np.ones(n, dtype=bool)
    if not permitir_regionais:
        permitidas: set[str] = set()
        if usa_consulta:
            permitidas |= consulta.regioes
        if perfil is not None:
            permitidas |= perfil.regioes
        valido &= catalogo.mascara_regioes(permitidas)

    idioma_aplicado = False
    codigo_idioma = normalizar_idioma(idioma)
    if codigo_idioma:
        do_idioma = catalogo.idiomas == codigo_idioma
        if int((do_idioma & valido).sum()) >= MIN_FAIXAS_IDIOMA:
            valido &= do_idioma
            idioma_aplicado = True

    proibidos = set(excluir_ids)
    if perfil is not None:
        proibidos |= perfil.ids_curtidos
    for i in proibidos:
        indice = catalogo.id_para_indice.get(i)
        if indice is not None:
            valido[indice] = False

    total_validos = int(valido.sum())
    if total_validos == 0:
        raise ValueError("Nenhuma faixa atende às restrições do pedido.")
    score = np.where(valido, score, np.inf)
    k = min(CANDIDATOS, total_validos)
    candidatos = np.argpartition(score, k - 1)[:k]
    candidatos = candidatos[np.argsort(score[candidatos], kind="stable")]

    n_interesses = len(perfil.interesses) if usa_perfil else 1
    limite_interesse = max(2, -(-quantidade // n_interesses) + 1)
    por_interesse: dict[int, int] = {}
    escolhidos: list[int] = []
    titulos: set[tuple[str, str]] = set()
    por_artista: dict[str, int] = {}
    # 1ª passada respeita o limite por interesse; a 2ª completa a lista.
    for respeitar_interesses in (True, False):
        for i in map(int, candidatos):
            if len(escolhidos) == quantidade:
                break
            if i in escolhidos:
                continue
            artistas = catalogo.artistas[i]
            principal = artistas[0].casefold() if artistas else ""
            chave = (_chave_titulo(catalogo.meta.at[i, "name"]), principal)
            if chave in titulos or por_artista.get(principal, 0) >= max_por_artista:
                continue
            j = int(interesse_da_faixa[i]) if interesse_da_faixa is not None else 0
            if respeitar_interesses and por_interesse.get(j, 0) >= limite_interesse:
                continue
            titulos.add(chave)
            por_artista[principal] = por_artista.get(principal, 0) + 1
            por_interesse[j] = por_interesse.get(j, 0) + 1
            escolhidos.append(i)

    resultado = catalogo.meta.iloc[escolhidos][
        ["id", "name", "album_name", "popularity"]
    ].copy()
    resultado["artists"] = [catalogo.artistas[i] for i in escolhidos]
    resultado["genres"] = [_generos_legiveis(catalogo.generos[i]) for i in escolhidos]
    resultado["language"] = [catalogo.idiomas[i] for i in escolhidos]
    resultado["regiao"] = [catalogo.regiao(i) for i in escolhidos]
    resultado["distancia"] = (
        [float(score[i]) for i in escolhidos]
        if usa_consulta or usa_perfil else [np.nan] * len(escolhidos)
    )
    resultado.attrs["idioma_aplicado"] = idioma_aplicado
    return resultado.reset_index(drop=True)


# --------------------------------------------------------------------------
# Carga dos artefatos em disco e atalhos
# --------------------------------------------------------------------------
@lru_cache(maxsize=1)
def carregar_catalogo() -> Catalogo:
    if not MATRIZ_PATH.is_file() or not CATALOGO_PATH.is_file():
        raise FileNotFoundError(
            "Catálogo não encontrado. Execute gerar-catalogo.py para criar "
            "joblibs/matriz_features.npy e datasets/songs-catalogo.pkl."
        )
    dados = pd.read_pickle(CATALOGO_PATH)
    return Catalogo(
        np.load(MATRIZ_PATH),
        dados[["id", "name", "album_name", "popularity"]],
        dados["artists"].tolist(),
        dados["genres"].tolist(),
        dados["language"].tolist(),
        dados["regiao"].tolist(),
    )


def perfil_do_usuario(musicas=None, generos=None, artistas=None) -> Perfil:
    return construir_perfil(carregar_catalogo(), musicas, generos, artistas)


def recomendar_por_song(
    song: Any, perfil: Perfil | None = None, quantidade: int = QUANTIDADE_PADRAO
) -> pd.DataFrame:
    catalogo = carregar_catalogo()
    return recomendar(
        catalogo,
        consulta_de_song(catalogo, song),
        perfil,
        quantidade=quantidade,
        idioma=song.language,
    )


def recomendar_para_perfil(
    perfil: Perfil, quantidade: int = QUANTIDADE_PADRAO
) -> pd.DataFrame:
    return recomendar(carregar_catalogo(), None, perfil, quantidade=quantidade)
