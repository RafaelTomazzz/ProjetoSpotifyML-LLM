import pandas as pd
from sklearn.cluster import KMeans


X = pd.read_csv("dataset/dataset_processado.csv")
meta = pd.read_csv("dataset/dataset_meta.csv")
df_generos = pd.read_csv("dataset/dataset.csv", usecols=["track_id", "track_genre"])

if len(X) != len(meta):
    raise ValueError(
        "dataset_processado.csv e dataset_meta.csv precisam ter a mesma "
        "quantidade de linhas e estar na mesma ordem."
    )

generos_por_faixa = (
    df_generos.groupby("track_id")["track_genre"]
    .agg(lambda generos: tuple(sorted(generos.dropna().unique())))
)
meta["generos"] = meta["track_id"].map(generos_por_faixa)

for k in (6, 8):
    modelo = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=3,
        max_iter=100,
        init="k-means++",
        algorithm="elkan",
    )
    modelo.fit(X)

    resultado = meta.copy()
    resultado["cluster"] = modelo.labels_
    soma_maioria_generos = 0

    print(f"\n{'=' * 60}\nRESULTADO PARA K = {k}\n{'=' * 60}")

    for cluster_id in range(k):
        grupo = resultado[resultado["cluster"] == cluster_id]
        contagem_generos = grupo["generos"].explode().dropna().value_counts()

        if contagem_generos.empty:
            genero_dominante = "indisponível"
            pureza = 0.0
        else:
            genero_dominante = contagem_generos.index[0]
            quantidade_dominante = int(contagem_generos.iloc[0])
            pureza = quantidade_dominante / len(grupo)
            soma_maioria_generos += quantidade_dominante

        print(
            f"\nCluster {cluster_id} — {len(grupo)} músicas | "
            f"gênero dominante: {genero_dominante} | "
            f"pureza: {pureza:.1%}"
        )

        if not contagem_generos.empty:
            top_generos = [
                f"{genero} ({quantidade / len(grupo):.1%})"
                for genero, quantidade in contagem_generos.head(5).items()
            ]
            print("Gêneros mais comuns: " + ", ".join(top_generos))

        amostra = grupo.sample(n=min(10, len(grupo)), random_state=42)
        print("Exemplos de músicas:")
        print(amostra[["track_name", "artists"]].to_string(index=False))

    pureza_global = soma_maioria_generos / len(resultado)
    print(
        f"\nPureza global para K={k}: {pureza_global:.1%} "
        "(soma dos gêneros dominantes dos clusters / total de músicas)"
    )