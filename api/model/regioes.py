"""Classificação de origem regional (nacionalidade) das faixas.

O dataset é ~98,6% inglês. Gêneros e idiomas regionais (k-pop, j-pop,
bollywood, mandopop...) ficam vizinhos de faixas ocidentais no espaço de
atributos de áudio, e fazem a recomendação "sair da bolha" do usuário.

A região de uma faixa vem, em ordem de prioridade, dos seus gêneros (mais
confiável) e do idioma detectado na letra. Faixas sem marcação regional
têm região ``None`` e são sempre elegíveis.
"""

import re
from typing import Iterable

REGIOES_PADRAO = {
    "asia_oriental": re.compile(
        r"\bk-pop\b|\bk-rap\b|\bk-indie\b|\bk-rock\b|\bk-ballad\b|korean|"
        r"\bj-pop\b|\bj-rock\b|\bj-rap\b|\bj-idol\b|\bj-division\b|japanese|"
        r"\banime\b|vocaloid|\benka\b|city pop|visual kei|\bc-pop\b|\bc-rock\b|"
        r"mandopop|cantopop|taiwanese|chinese|hong kong|\bidol\b"
    ),
    "sul_asia": re.compile(
        r"bollywood|\bdesi\b|hindi|indian|tamil|telugu|punjabi|bhangra|"
        r"malayalam|kannada|bengali|bangla|marathi|gujarati|filmi|pakistani|"
        r"urdu|carnatic|hindustani|qawwali|ghazal|nepali|sinhala"
    ),
    "sudeste_asia": re.compile(
        r"\bthai\b|indonesian|malay|vietnamese|\bv-pop\b|filipino|\bopm\b|"
        r"\bt-pop\b|pinoy|dangdut|khmer"
    ),
    "oriente_medio": re.compile(
        r"arab|turkish|arabesk|persian|iranian|hebrew|israeli|mizrahi|"
        r"khaleeji|egyptian|kurdish"
    ),
}

IDIOMA_PARA_REGIAO = {
    **dict.fromkeys(("ko", "ja", "zh", "yue", "wuu"), "asia_oriental"),
    **dict.fromkeys(
        ("hi", "ur", "bn", "ta", "te", "pa", "mr", "gu", "kn", "ml", "ne", "si"),
        "sul_asia",
    ),
    **dict.fromkeys(("th", "vi", "ms", "tl", "fil", "km", "jv", "su"), "sudeste_asia"),
    **dict.fromkeys(("ar", "tr", "fa", "he", "ku", "ckb", "arz"), "oriente_medio"),
}


def regiao_de_generos(generos: Iterable[str]) -> str | None:
    """Região indicada pelos gêneros, ou None se nenhum for regional."""
    for genero in generos:
        genero = str(genero).strip().casefold()
        if genero.startswith("main_"):
            continue
        for regiao, padrao in REGIOES_PADRAO.items():
            if padrao.search(genero):
                return regiao
    return None


def regiao_de_idioma(idioma: str | None) -> str | None:
    if not isinstance(idioma, str):
        return None
    return IDIOMA_PARA_REGIAO.get(idioma.strip().casefold())


def regiao_da_faixa(generos: Iterable[str], idioma: str | None) -> str | None:
    """Gêneros têm prioridade; o idioma só decide quando eles não indicam."""
    return regiao_de_generos(generos) or regiao_de_idioma(idioma)
