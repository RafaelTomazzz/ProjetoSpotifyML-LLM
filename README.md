# MusicAI — Recomendação musical por conversa (ML + LLM)

Sistema acadêmico que recomenda músicas a partir de pedidos em **linguagem natural**
(por exemplo, "quero algo animado para treinar"). Uma **LLM** com chamada de
ferramentas interpreta o pedido e consulta um **motor de recomendação baseado em
conteúdo** sobre um catálogo de 550.600 faixas do Spotify. A LLM só interpreta o
pedido e redige a resposta; quem escolhe as faixas é o modelo de Machine Learning.

> **Uso exclusivamente acadêmico.** O dataset não traz áudio nem capas; o player do
> frontend é demonstrativo.

**Dupla:** Rafael Tomaz de Oliveira Aquino e Murillo Diogo dos Santos Moreira.
**Disciplina:** Ciência de Dados e Sistemas Inteligentes (CARCDSI), TADS, IFSP Caraguatatuba.

## Como funciona

```mermaid
flowchart LR
    A[songs.csv<br/>550.600 faixas] --> B[Idioma e gêneros<br/>adicionar-language.py<br/>adicionar-genres.py]
    B --> C[Pré-processamento<br/>preparar-dados.py]
    C --> D[Baseline: NearestNeighbors<br/>312 dimensões]
    C --> E[Catálogo leve<br/>gerar-catalogo.py<br/>12 atributos + 764 gêneros]
    E --> F[Motor content-based<br/>model/recomendador.py]
    G[Usuário<br/>chat] --> H[API FastAPI<br/>api/main.py]
    H --> I[LLM com ferramentas<br/>model/chat.py]
    I -->|buscar_artista<br/>buscar_genero<br/>recomendar_musicas_por_descricao| F
    F -->|faixas| I
    I --> J[Resposta explicada]
```

- **Pedido → parâmetros.** A LLM transforma o texto em até 12 atributos de áudio,
  gêneros, artistas e idioma. O que o usuário não disse vai como `null`.
- **Verificação.** Antes de recomendar por artista ou gênero, a LLM chama
  `buscar_artista` / `buscar_genero` para confirmar que existem no catálogo.
- **Motor de recomendação.** Distância calculada **só nos atributos informados**,
  gêneros em *multi-hot* exato com peso IDF, **bolha regional** bloqueada por padrão
  (k-pop, bollywood etc.), perfil do usuário com vários interesses e lista final
  diversificada (no máximo 2 faixas por artista).
- **Perfil.** Músicas, gêneros e artistas curtidos entram na recomendação
  (peso 0,35 do perfil contra 0,65 da consulta).

## Resultados

O registro técnico está em [`api/docs/backend-etapa1.md`](api/docs/backend-etapa1.md) e o
artigo em [`artigo/`](artigo/). Experimento com **200 pedidos sintéticos** (top-10, semente 42):

| Modelo | Regional | Acerto de gênero | Erro de áudio (z) | Artistas distintos | Cobertura | Tempo |
|---|---:|---:|---:|---:|---:|---:|
| Baseline (NearestNeighbors, 312 dimensões) | 1,6% | 43,1% | 0,352 | 8,32 | 49,5% | 314 ms |
| **Novo motor** | **0,0%** | **100%** | **0,111** | 8,78 | **99,5%** | **21 ms** |

A memória do catálogo carregado caiu de mais de 2 GB para cerca de 590 MB.

**Ressalvas.** "Acerto de gênero" e "erro de áudio" são alinhados ao método novo, então
parte do ganho é por construção. Não houve avaliação com usuários reais nem avaliação
quantitativa da LLM. Detalhes na seção de limitações do artigo e em `backend-etapa1.md`.

## Estrutura

```text
ProjetoSpotifyML-LLM/
├── api/
│   ├── api/                      # FastAPI (main.py, database.py, SQLite)
│   ├── model/
│   │   ├── recomendador.py       # motor de recomendação content-based
│   │   ├── regioes.py            # bolha regional (gêneros e idioma)
│   │   ├── chat.py               # LLM, ferramentas e prompt de sistema
│   │   └── song.py               # pedido (12 atributos + artistas, gêneros, idioma)
│   ├── Services/                 # integração com Spotify
│   ├── adicionar-language.py     # detecção de idioma da faixa
│   ├── adicionar-genres.py       # junta gênero principal e subgêneros
│   ├── gerar_genres_artists.py   # listas de artistas e gêneros distintos (para a LLM)
│   ├── preparar-dados.py         # pré-processamento (z-score, SVD, multi-hot)
│   ├── gerar-modelo-neighbors.py # baseline NearestNeighbors
│   ├── treinar.py                # K-Means: cotovelo e silhouette
│   ├── gerar-catalogo.py         # artefatos leves usados pelo motor
│   ├── avaliar-recomendador.py   # baseline x novo motor (200 pedidos)
│   ├── teste-chat.py             # chat no terminal
│   ├── tests/                    # testes automatizados
│   ├── docs/                     # API, atributos, experimentos, objetivos da LLM
│   └── requirements.txt
├── frontend/                     # React (Expo, web) + Bootstrap, tema escuro
└── artigo/                       # artigo no formato SBC (LaTeX)
```

> Os dados (`api/datasets/`), os modelos (`api/joblibs/`) e o `.env` **não** são
> versionados (`.gitignore`).

## Instalação

Requisitos: **Python 3.14** (versão usada no desenvolvimento), Node.js para o frontend
e espaço em disco para o dataset (o CSV processado tem cerca de 2,2 GB).

```powershell
cd api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Crie o arquivo `api/.env` com a chave da API da NVIDIA (usada pela LLM):

```text
NVIDIA_API_KEY=sua-chave
```

## Dataset

Baixe o [550K Spotify Songs: Audio, Lyrics and Genres](https://www.kaggle.com/datasets/serkantysz/550k-spotify-songs-audio-lyrics-and-genres)
(Kaggle, requer login) e salve como `api/datasets/songs.csv`. O dicionário de dados está
em [`api/docs/dicionario_spotify.md`](api/docs/dicionario_spotify.md) e os atributos usados em
[`api/docs/atributos.md`](api/docs/atributos.md).

## Uso

Todos os comandos rodam dentro de `api/`, com o ambiente ativado.

```powershell
# 1. Preparação dos dados (executar uma vez, nesta ordem)
python adicionar-language.py
python adicionar-genres.py
python gerar_genres_artists.py
python preparar-dados.py
python gerar-modelo-neighbors.py
python gerar-catalogo.py

# 2. API (http://127.0.0.1:8000/docs)
$env:MUSICAI_TOKEN_SECRET = "uma-chave-aleatoria-com-32-bytes-ou-mais"
python -m uvicorn api.main:app --port 8000

# 3. Frontend (em outro terminal, http://localhost:8081)
cd ..\frontend
npm install
npm run web
```

Outros comandos:

```powershell
python teste-chat.py            # conversar com a LLM pelo terminal
python avaliar-recomendador.py 200   # reproduz a tabela de resultados
```

### Rotas principais da API

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/create-usuario`, `/login-usuario` | Cadastro e login (token Bearer) |
| `POST` | `/chat` | Cria uma conversa e envia a primeira pergunta à LLM |
| `PUT` | `/chat/{id_usuario}/{id_chat}` | Continua a conversa |
| `GET` | `/usuarios/{user_id}/recomendacoes` | Recomendação personalizada a partir dos favoritos |
| `PUT` | `/add-musica-curtida`, `/add-artista-curtido` | Favoritos do usuário |
| `GET` | `/catalogo/generos`, `/catalogo/populares`, `/catalogo/busca` | Catálogo para o frontend |

A lista completa está em [`api/docs/api.md`](api/docs/api.md).

## Testes

```powershell
cd api
python -m unittest discover -s tests -v
```

Os testes cobrem a API (cadastro, login, chat, favoritos) e o motor de recomendação.
As rotas de chat precisam de `NVIDIA_API_KEY`.

## Metodologia e limitações (resumo)

- O baseline (NearestNeighbors em 312 dimensões) deixava músicas regionais vazarem
  para pedidos sem relação, apagava gêneros raros por causa do SVD e imputava
  atributos ausentes com a média. O novo motor corrige esses três pontos.
- A região de cada faixa vem de expressões regulares sobre os gêneros e da detecção de
  idioma, que erra (o catálogo é 98,6% inglês).
- Perfis com vários interesses: um interesse pode dominar a lista; o limite por
  interesse atenua, mas não elimina.
- A LLM depende de um serviço externo (API da NVIDIA) e de uma chave.
- Os experimentos usam pedidos sintéticos; falta validar com pessoas.

## Reprodutibilidade

- Semente fixa (`42`) na avaliação, no K-Means e na amostragem das sementes.
- Versões exatas das bibliotecas em `api/requirements.txt`.
- Os scripts e resultados da comparação entre NearestNeighbors e K-Means estão no
  histórico do Git (commit `7a7620b`).

## Artigo

O artigo, no modelo SBC, está em [`artigo/`](artigo/). Para compilar:

```bash
cd artigo
pdflatex main && bibtex main && pdflatex main && pdflatex main
```
