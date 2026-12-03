PARAMETROS

1. n_neighbors (padrão: 5)

É o K: quantos vizinhos kneighbors retorna por consulta.

python
nn = NearestNeighbors(n_neighbors=11)
nn.kneighbors(consulta, n_neighbors=20)  # sobrescreve só nesta chamada
K pequeno traz só as mais parecidas, com pouca variedade.
K grande traz mais variedade, mas inclui músicas menos parecidas.
Não pode ser maior que o número de amostras.
Se a consulta é uma música do próprio dataset, ela costuma aparecer no resultado. Para obter 10 recomendações, peça 11.

2. radius (padrão: 1.0)

Em vez de "as K mais próximas", busca todas dentro de uma distância máxima.

python
dist, ind = nn.radius_neighbors(consulta, radius=0.5)
Só vale para radius_neighbors e radius_neighbors_graph. O kneighbors o ignora.
A quantidade de resultados varia, podendo ser zero.
O valor adequado depende da métrica e da escala dos dados.

3. algorithm (padrão: 'auto')

Define como procurar os vizinhos.

Valor	Como funciona	Quando costuma ir bem
'brute'	Compara com todas as amostras	Poucos dados, muitas colunas, matrizes esparsas, cosseno
'kd_tree'	Divide o espaço por eixos	Poucas colunas
'ball_tree'	Agrupa pontos em esferas aninhadas	Dimensão moderada ou métricas que a KD-Tree não suporta
'auto'	Escolhe conforme os dados e a métrica	Na maioria dos casos

Os três métodos são exatos. O que muda é principalmente o desempenho (em empates, a ordem pode variar).

4. leaf_size (padrão: 30)

Número de pontos em que a árvore para de se dividir e passa a comparar um a um.

Menor: árvore mais profunda, com mais memória.
Maior: árvore mais rasa, com mais comparações diretas.
Afeta a velocidade de construção e consulta, não a qualidade.
É ignorado com 'brute'.

5. metric (padrão: 'minkowski')

Define o que significa "estar perto". É o parâmetro que mais muda as recomendações.

Métrica	O que mede
'euclidean'	Distância em linha reta
'manhattan'	Soma das diferenças absolutas
'chebyshev'	A maior diferença entre as colunas
'cosine'	1 menos a similaridade do cosseno (compara a direção, não o tamanho)
'precomputed'	Você fornece as distâncias já calculadas

Também aceita uma função própria, mas costuma ficar bem mais lento.

python
nn = NearestNeighbors(metric="cosine", algorithm="brute")

6. p (padrão: 2)

Expoente da distância de Minkowski:

$$d(a,b)=\left(\sum_{i=1}^{n}|a_i-b_i|^p\right)^{1/p}$$
p=1: Manhattan
p=2: Euclidiana
Quanto maior o p, mais pesa a maior diferença (no limite, vira Chebyshev)

Só tem efeito com metric='minkowski'.

7. metric_params (padrão: None)

Dicionário com argumentos extras para a métrica. Um uso é dar pesos às colunas:

python
import numpy as np

pesos = np.array([2.0, 1.0, 0.5])  # um peso por coluna
nn = NearestNeighbors(metric="minkowski", p=2, metric_params={"w": pesos})

Assim a primeira característica influencia mais a distância. O suporte a w depende de versões razoavelmente recentes das bibliotecas.

8. n_jobs (padrão: None)

Número de processos paralelos na busca de vizinhos.

None: normalmente 1
-1: todos os núcleos
Não muda o resultado, e em bases pequenas pode nem compensar.