import unittest

import numpy as np
import pandas as pd

from model.recomendador import (
    Alvo,
    Catalogo,
    CAMPOS_NUMERICOS,
    construir_perfil,
    recomendar,
)
from model.regioes import regiao_da_faixa

ENERGY = CAMPOS_NUMERICOS.index("energy")


def _catalogo() -> Catalogo:
    faixas = [
        # id, artista, gêneros, idioma, energia(z)
        ("a", "Rock Band", ["rock", "main_rock"], "en", 1.0),
        ("b", "Rock Band", ["rock", "main_rock"], "en", 0.9),
        ("c", "Rock Band", ["rock", "main_rock"], "en", 0.8),
        ("d", "Outra Banda", ["classic rock", "rock", "main_rock"], "en", 0.95),
        ("e", "Jazz Trio", ["jazz", "main_jazz"], "en", -1.0),
        ("f", "Idol Group", ["k-pop", "main_pop"], "ko", 0.95),
        ("g", "Idol Group", ["k-pop", "main_pop"], "en", 0.9),
    ]
    num = np.zeros((len(faixas), len(CAMPOS_NUMERICOS)), dtype=np.float32)
    num[:, ENERGY] = [f[4] for f in faixas]
    meta = pd.DataFrame(
        {
            "id": [f[0] for f in faixas],
            "name": [f"Faixa {f[0]}" for f in faixas],
            "album_name": "Álbum",
            "popularity": [50.0] * len(faixas),
        }
    )
    return Catalogo(
        num,
        meta,
        [[f[1]] for f in faixas],
        [f[2] for f in faixas],
        [f[3] for f in faixas],
        [regiao_da_faixa(f[2], f[3]) for f in faixas],
    )


class RegioesTest(unittest.TestCase):
    def test_regiao_por_genero_e_por_idioma(self) -> None:
        self.assertEqual(regiao_da_faixa(["k-pop", "main_pop"], "en"), "asia_oriental")
        self.assertEqual(regiao_da_faixa(["main_pop"], "hi"), "sul_asia")
        self.assertIsNone(regiao_da_faixa(["rock", "main_rock"], "en"))


class RecomendadorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.catalogo = _catalogo()
        self.alvo = Alvo(
            num=np.array([1.0 if i == ENERGY else 0 for i in range(12)], np.float32),
            colunas=(ENERGY,),
        )

    def test_so_atributos_informados_entram_na_distancia(self) -> None:
        d = self.catalogo.distancias(self.alvo)
        np.testing.assert_allclose(d[0], 0.0, atol=1e-6)
        np.testing.assert_allclose(d[4], 2.0, atol=1e-6)

    def test_bloqueia_regiao_fora_do_escopo_por_padrao(self) -> None:
        r = recomendar(self.catalogo, self.alvo, quantidade=7, max_por_artista=9)
        self.assertNotIn("f", set(r["id"]))
        self.assertNotIn("g", set(r["id"]))

    def test_genero_regional_pedido_libera_a_regiao(self) -> None:
        alvo = Alvo(
            genero=self.catalogo.vetor_generos(["k-pop"]),
            regioes={"asia_oriental"},
        )
        r = recomendar(self.catalogo, alvo, quantidade=2)
        self.assertEqual(set(r["id"]), {"f", "g"})

    def test_genero_pai_cobre_subgeneros(self) -> None:
        alvo = Alvo(genero=self.catalogo.vetor_generos(["rock"]))
        sim = self.catalogo.similaridade_generos(alvo.genero)
        # subgênero (classic rock) quase não é penalizado; outro gênero é.
        self.assertGreater(float(sim[3]), 0.8)
        self.assertLess(float(sim[4]), 0.2)

    def test_limita_faixas_por_artista(self) -> None:
        r = recomendar(self.catalogo, self.alvo, quantidade=4, max_por_artista=2)
        artistas = [a[0] for a in r["artists"]]
        self.assertLessEqual(artistas.count("Rock Band"), 2)

    def test_perfil_exclui_curtidas_e_prioriza_o_gosto(self) -> None:
        perfil = construir_perfil(self.catalogo, musicas=["e"])
        r = recomendar(self.catalogo, perfil=perfil, quantidade=3)
        self.assertNotIn("e", set(r["id"]))

    def test_perfil_multimodal_cobre_gostos_distintos(self) -> None:
        perfil = construir_perfil(self.catalogo, generos=["jazz", "rock"])
        self.assertEqual(perfil.resumo["interesses"], 2)
        r = recomendar(self.catalogo, perfil=perfil, quantidade=4, max_por_artista=9)
        generos = {g for gs in r["genres"] for g in gs}
        self.assertIn("jazz", generos)
        self.assertIn("rock", generos)

    def test_perfil_aceita_dicts_do_front_e_ignora_desconhecidos(self) -> None:
        perfil = construir_perfil(
            self.catalogo,
            musicas=[{"id": "a"}, "inexistente"],
            generos=[{"name": "rock"}, "genero-invalido"],
            artistas=["Ninguém"],
        )
        self.assertEqual(perfil.resumo["faixas_curtidas"], 1)
        self.assertEqual(perfil.resumo["generos_fora_do_catalogo"], ["genero-invalido"])
        self.assertEqual(perfil.resumo["artistas_fora_do_catalogo"], ["Ninguém"])

    def test_perfil_regional_libera_a_regiao(self) -> None:
        perfil = construir_perfil(self.catalogo, musicas=["f"])
        self.assertIn("asia_oriental", perfil.regioes)

    def test_sem_consulta_nem_perfil_retorna_populares(self) -> None:
        r = recomendar(self.catalogo, quantidade=3)
        self.assertEqual(len(r), 3)


if __name__ == "__main__":
    unittest.main()
