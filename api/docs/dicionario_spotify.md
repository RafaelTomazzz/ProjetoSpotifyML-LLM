# Dicionário de dados – Spotify

Este documento apresenta a descrição dos atributos do dataset de músicas do Spotify. Os nomes originais das colunas foram mantidos para facilitar sua identificação durante a análise dos dados.

- **track_id (ID da faixa):** Identificador da música no Spotify.

- **artists (Artistas):** Nome dos artistas que interpretam a música. Caso exista mais de um artista, seus nomes são separados por `;`.

- **album_name (Nome do álbum):** Nome do álbum no qual a música está presente.

- **track_name (Nome da faixa):** Nome da música.

- **popularity (Popularidade):** A popularidade de uma música é representada por um valor entre 0 e 100, sendo 100 o nível mais alto de popularidade. Esse valor é calculado por um algoritmo e considera principalmente a quantidade total de reproduções da música e o quão recentes foram essas reproduções. De maneira geral, músicas que estão sendo reproduzidas frequentemente no momento possuem maior popularidade do que aquelas que fizeram sucesso no passado. Músicas duplicadas (por exemplo, a mesma faixa presente em um single e em um álbum) recebem avaliações independentes. A popularidade de artistas e álbuns é calculada matematicamente a partir da popularidade de suas músicas.

- **duration_ms (Duração):** Duração da música em milissegundos.

- **explicit (Conteúdo explícito):** Indica se a música possui conteúdo explícito em sua letra.
  - `true`: Sim, possui conteúdo explícito.
  - `false`: Não possui conteúdo explícito ou essa informação é desconhecida.

- **danceability (Dançabilidade):** Indica o quanto uma música é adequada para dançar, considerando uma combinação de elementos musicais, como andamento, estabilidade do ritmo, intensidade das batidas e regularidade geral. Os valores variam entre 0,0 e 1,0, sendo 0,0 a menor adequação para dança e 1,0 a maior.

- **energy (Energia):** Mede a intensidade e a atividade percebidas em uma música, com valores entre 0,0 e 1,0. Geralmente, músicas com alta energia apresentam características como ritmo acelerado, volume elevado e sonoridade intensa. Por exemplo, músicas de death metal possuem alta energia, enquanto um prelúdio de Bach apresenta uma pontuação baixa nessa escala.

- **key (Tonalidade):** Representa a tonalidade musical da faixa. Os números inteiros correspondem às notas musicais utilizando a notação padrão Pitch Class. Por exemplo:
  - `0 = C (Dó)`
  - `1 = C♯/D♭ (Dó sustenido/Ré bemol)`
  - `2 = D (Ré)`
  - E assim por diante.

  Caso nenhuma tonalidade seja identificada, o valor será `-1`.

- **loudness (Volume):** Representa o volume geral da música, medido em decibéis (dB).

- **mode (Modo musical):** Indica a modalidade da música, ou seja, se ela está em uma escala maior ou menor.
  - `1`: Modo maior.
  - `0`: Modo menor.

- **speechiness (Presença de fala):** Identifica a presença de palavras faladas em uma gravação. Quanto mais a gravação se aproxima exclusivamente de uma fala (como programas de entrevistas, audiolivros ou poesias faladas), mais próximo de 1,0 será o valor desse atributo.
  - Valores acima de `0.66`: Indicam gravações provavelmente compostas inteiramente por palavras faladas.
  - Valores entre `0.33` e `0.66`: Indicam gravações que podem conter tanto música quanto fala, em diferentes trechos ou simultaneamente, como acontece em algumas músicas de rap.
  - Valores abaixo de `0.33`: Representam, provavelmente, músicas e outras gravações sem predominância de fala.

- **acousticness (Acusticidade):** Representa o nível de confiança, entre 0,0 e 1,0, de que uma música seja acústica. Quanto mais próximo de 1,0, maior a probabilidade de a faixa possuir características acústicas.

- **instrumentalness (Instrumentalidade):** Estima a probabilidade de uma música não possuir vocais. Sons como "Ooh" e "Aah" são considerados instrumentais nesse contexto. Músicas de rap e gravações com palavras faladas são consideradas vocais. Quanto mais próximo de 1,0 for o valor, maior a probabilidade de a música não possuir conteúdo vocal.

- **liveness (Gravação ao vivo):** Identifica a presença de público na gravação. Valores mais altos representam maior probabilidade de a música ter sido gravada durante uma apresentação ao vivo. Valores acima de `0.8` indicam uma forte possibilidade de que a gravação seja ao vivo.

- **valence (Valência):** Mede a positividade transmitida pela música, com valores entre 0,0 e 1,0. Músicas com alta valência geralmente transmitem sensações positivas, como felicidade, alegria e euforia. Já músicas com baixa valência tendem a transmitir sensações negativas, como tristeza, melancolia ou raiva.

- **tempo (Andamento):** Representa o andamento estimado da música, medido em batidas por minuto (BPM). Na terminologia musical, o andamento indica a velocidade ou o ritmo de uma composição, sendo calculado a partir da duração média de suas batidas.

- **time_signature (Fórmula de compasso):** Representa a fórmula de compasso estimada da música. É uma convenção musical que indica quantas batidas existem em cada compasso. Os valores variam de 3 a 7, correspondendo às fórmulas de compasso de `3/4` até `7/4`.

- **track_genre (Gênero musical):** Representa o gênero musical ao qual a música pertence.
