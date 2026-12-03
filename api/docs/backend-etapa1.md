# Etapa 1 — Backend: bolha regional, dimensionalidade e content-based

Registro técnico para o artigo (seções de metodologia, experimentos e resultados).

## 1. Problemas diagnosticados

Dataset: 550.600 faixas; 98,6% com idioma detectado `en`. O baseline era um
`NearestNeighbors` (euclidiano, força bruta) sobre 312 dimensões: 12 de áudio
padronizado + SVD de 200 componentes dos artistas (peso 3) + SVD de 100
componentes dos gêneros (peso 2).

| Sintoma | Causa encontrada |
| --- | --- |
| Recomenda k-pop, j-pop, bollywood | (a) o idioma **não entrava** no vetor (o pipeline de `language` existia, mas não estava no `ColumnTransformer`); (b) a detecção de idioma erra (faixas de c-pop e bollywood detectadas como `en`); (c) áudio de pop asiático é próximo ao de pop ocidental. Num pedido "treino animado", 40% do top-10 era c-pop/bollywood. |
| "Dimensionalidade" | O SVD de 764 gêneros para 100 componentes **apaga gêneros raros**: pedir `k-pop` retornava blues. O SVD de 69 mil artistas para 200 componentes tem norma média 0,48 contra 3,3 do áudio, ou seja, quase sem sinal. Atributos `null` da LLM eram imputados com a média, o que colocava a consulta numa região vazia (pedido sem nada → só `main_blues`/zydeco). O modelo ocupava ~2 GB (matriz densa 687 MB + joblib 1,37 GB). |

## 2. Solução (`model/recomendador.py`)

1. **Subespaço da consulta.** Distância só nas dimensões que o pedido informa.
   `Song.campos_especificados()` diz quais; o resto não entra mais.
2. **Representação.** Áudio: 12 colunas z-score (inalterado). Gêneros:
   multi-hot **exato** (764 colunas esparsas) com peso IDF. Similaridade =
   0,6·cobertura + 0,4·cosseno (cobertura: fração do peso dos gêneros pedidos
   que a faixa tem; assim `rock` não penaliza `classic rock + rock`).
   Distância² = Σ Δz² + 4·2·(1 − sim). Artistas viram centróide das suas
   faixas (referência), não mais um bloco SVD.
3. **Bolha regional** (`model/regioes.py`). Cada faixa recebe uma região
   (`asia_oriental`, `sul_asia`, `sudeste_asia`, `oriente_medio` ou nenhuma)
   por regex nos gêneros (prioridade) e, se não houver, pelo idioma. 14.121
   faixas (2,6%) são marcadas. Regiões ficam **bloqueadas por padrão** e são
   liberadas se o pedido (gênero, idioma, artista) ou o perfil as incluir.
   Idioma explícito vira filtro rígido quando há ≥ 30 faixas elegíveis.
4. **Content-based filtering.** Perfil = vários *interesses* (um por grupo de
   gênero principal das faixas curtidas, por artista curtido e por gênero
   curtido). Score do perfil = menor distância normalizada a qualquer
   interesse (um gosto jazz + metal não vira uma média sem sentido). Com
   consulta e perfil: `score = 0,65·d_consulta + 0,35·d_perfil` (cada
   distância dividida pela sua média no catálogo). Faixas já curtidas são
   excluídas. Popularidade fica fora do perfil (evita viés para hits).
5. **Diversidade.** Remove versões repetidas da mesma faixa, máx. 2 faixas por
   artista e limite por interesse (com segunda passada para completar a lista).

Artefatos: `gerar-catalogo.py` cria `joblibs/matriz_features.npy` (550.600 × 12,
25 MB) e `datasets/songs-catalogo.pkl`. **Memória:** catálogo carregado ≈ 590 MB
(matrizes ≈ 58 MB; o resto são os metadados) contra > 2 GB antes. Latência
≈ 21 ms por pedido contra ≈ 330 ms.

## 3. Experimento (`avaliar-recomendador.py`, 200 pedidos, semente 42)

Pedidos sintéticos parecidos com os da LLM: partem de uma faixa real não
regional, informam 3 atributos de áudio e, em 60% dos casos, um gênero.

| Modelo | regional | acerto de gênero | erro de áudio (z) | artistas distintos | cobertura | tempo |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline (NN 312d + imputação) | 1,6% | 43,1% | 0,352 | 8,32 | 49,5% | 314 ms |
| Novo motor | 0,0% | 100% | 0,111 | 8,78 | 99,5% | 21 ms |

Espaço (200 pontos, contraste relativo mediano e dimensionalidade intrínseca μ²/2σ²):
baseline 10,8 / 21,6; novo 8,6 / 15,9 (`resultados/avaliacao_dimensionalidade.csv`).

### Ressalvas honestas (para a seção de limitações)

- As métricas "acerto de gênero" e "erro de áudio" são alinhadas ao método
  novo (ele otimiza exatamente isso), então o ganho é parcialmente por
  construção. Não há rótulo de "gosto real"; a validação com pessoas (ou
  hit-rate com favoritos reais) é o próximo passo.
- O 1,6% regional do baseline é em pedidos *sem* pedido regional; no cenário
  "treino animado" (poucos atributos) o vazamento chegou a 40%.
- A queda de dimensionalidade intrínseca é pequena; o ganho principal vem de
  preservar gêneros raros e de não imputar atributos ausentes, não da redução
  de dimensão em si.
- Perfis multi-interesse: um interesse com distâncias normalizadas menores
  (só gênero) pode dominar a lista; o limite por interesse atenua, não elimina.
- A região depende de regex de gêneros e da detecção de idioma, que erra.
- Artistas sem gêneros no dataset (só `main_*`) têm pouca informação.

## 4. Como reproduzir

```powershell
python gerar-catalogo.py          # após preparar-dados.py + gerar-modelo-neighbors.py
python avaliar-recomendador.py 200
python -m unittest discover -s tests
```
