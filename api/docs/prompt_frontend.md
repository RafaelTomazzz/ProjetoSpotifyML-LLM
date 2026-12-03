PROMPT — DESIGN UI/UX DE UMA PLATAFORMA INTELIGENTE DE DESCOBERTA E ANÁLISE MUSICAL
1. Contexto do projeto

Desenvolva o design completo de uma aplicação web chamada MusicAI, uma plataforma inteligente que utiliza Inteligência Artificial (LLM) e Machine Learning para oferecer duas funcionalidades principais:

Recomendação musical: recomendar músicas personalizadas de acordo com as preferências e solicitações dos usuários.
Análise de popularidade musical: identificar e apresentar características musicais que possuem relação com a popularidade de uma música, utilizando um dataset do Spotify.

A aplicação deve proporcionar uma experiência moderna, intuitiva e interativa, combinando a experiência de plataformas como Spotify, YouTube Music e Amazon Music com recursos de inteligência artificial e visualização de dados.

O objetivo é criar um produto com identidade visual própria, aproveitando referências de mercado sem reproduzir diretamente suas interfaces.

2. Identidade visual e referências

Utilize como referências de experiência e design:

Spotify: navegação, organização de músicas, playlists, cards e recomendações.
YouTube Music: descoberta musical e exploração de gêneros.
Amazon Music: organização de biblioteca e conteúdo.
Spotify Wrapped: visualizações de dados, estatísticas e apresentação visual de informações.
Diretrizes visuais
Design moderno, premium e minimalista.
Tema escuro como padrão (Dark Mode).
Fundo em tons de preto, grafite e cinza escuro.
Verde como cor de destaque, inspirado no Spotify, combinado com detalhes em roxo ou azul para representar inteligência artificial.
Tipografia moderna e de excelente legibilidade.
Cards com cantos arredondados.
Ícones minimalistas.
Microinterações e animações sutis.
Layout responsivo.
Hierarquia visual bem definida.
Utilização de capas de álbuns e imagens de artistas para enriquecer a interface.

O resultado deve transmitir a sensação de uma plataforma de streaming musical premium combinada com um produto de inteligência artificial.

3. Estrutura de navegação

Desenvolva uma interface com sidebar fixa no desktop, contendo:

Logo e nome MusicAI.
Início.
Descobrir músicas.
Análise de popularidade.
Meu perfil musical.
Favoritos.
Histórico.
Playlists.

No cabeçalho, incluir:

Campo de pesquisa.
Notificações.
Perfil do usuário.
Configurações.

Incluir também um player musical persistente na parte inferior da aplicação, com capa da música, nome, artista, controles de reprodução e volume. O player deve ser apresentado como componente visual, sem pressupor integração real com áudio.

4. Telas que devem ser desenvolvidas
TELA 01 — HOME / DASHBOARD

Criar uma página inicial personalizada e visualmente atraente.

Elementos:

Saudação personalizada ao usuário.
Texto introdutório incentivando a descoberta musical.
Campo de interação com o assistente de IA.
Seção "Recomendado para você".
Seção "Descubra novos artistas".
Seção "Gêneros musicais".
Seção "Em alta".
Cards com capas de álbuns e informações das músicas.
Atalhos para recomendação musical e análise de popularidade.

A Home deve funcionar como o centro de navegação da plataforma.

TELA 02 — DESCOBRIR MÚSICAS

Esta é uma das funcionalidades mais importantes da aplicação.

Criar uma experiência de recomendação musical baseada em inteligência artificial.

O usuário deve conseguir descrever em linguagem natural o tipo de música que deseja ouvir.

Exemplos de solicitações:

"Quero músicas parecidas com Arctic Monkeys."
"Recomende músicas animadas para treinar."
"Quero descobrir artistas novos de indie rock."
"Procuro músicas tranquilas para estudar."
"Quero músicas com características semelhantes às do The Weeknd."

Incluir:

Assistente de IA:

Campo de texto para solicitações.
Botão para enviar mensagem.
Sugestões de prompts.
Histórico da conversa.
Indicador visual de processamento.
Respostas organizadas em cards.

Filtros musicais:

Gênero.
Energia.
Dançabilidade.
Valência (positividade).
Acousticness.
Popularidade.
BPM, caso disponível no dataset.

Resultados das recomendações:

Cada música deve apresentar:

Capa.
Nome.
Artista.
Gênero, quando disponível.
Indicador de similaridade.
Justificativa da recomendação.
Botão de favorito.
Botão de reprodução visual.
Opção de feedback positivo ou negativo.

Adicionar uma funcionalidade chamada "Por que essa música foi recomendada?", permitindo visualizar uma explicação da IA.

O usuário também deve conseguir solicitar novas recomendações e refinar os resultados por meio da conversa.

TELA 03 — ANÁLISE DE POPULARIDADE / MUSIC INSIGHTS

Esta tela deve apresentar uma experiência de dashboard analítico.

O objetivo é permitir que o usuário compreenda quais características musicais estão associadas à popularidade.

Utilizar gráficos modernos, interativos e visualmente organizados.

Indicadores principais:

Quantidade de músicas analisadas.
Popularidade média.
Gênero mais popular.
Energia média.
Faixa de BPM mais frequente.

Visualizações:

Gráfico de popularidade versus Danceability.
Gráfico de popularidade versus Energy.
Gráfico de popularidade versus Valence.
Popularidade média por gênero.
Evolução da popularidade por ano.
Ranking das características mais relevantes para o modelo.

Assistente de análise com IA:

Adicionar um campo onde o usuário possa fazer perguntas como:

"Quais características aparecem mais nas músicas populares?"
"Músicas com alta energia são mais populares?"
"Qual gênero possui maior popularidade média?"
"Quais características mais influenciam as previsões do modelo?"

Interpretação dos resultados:

Criar uma área chamada "Insights da IA", onde os resultados sejam apresentados em linguagem natural.

Exemplo:

"Os dados analisados indicam uma associação entre maior dançabilidade e popularidade. Entretanto, essa relação não significa necessariamente causalidade."

Os gráficos e indicadores devem utilizar dados fictícios apenas para fins de prototipação visual, deixando clara sua natureza demonstrativa.

TELA 04 — MEU PERFIL MUSICAL

Criar uma página que apresente o perfil musical do usuário.

Elementos:

Artistas favoritos.
Gêneros mais ouvidos.
Características musicais predominantes.
Energia musical predominante.
Dançabilidade média.
Histórico de recomendações.
Preferências musicais.

Utilizar gráficos de radar, barras e cards estatísticos.

A interface deve transmitir a sensação de um perfil musical personalizado e inteligente.

TELA 05 — FAVORITOS E PLAYLISTS

Criar uma página para organização das músicas salvas pelo usuário.

Elementos:

Lista de músicas favoritas.
Playlists criadas.
Capas personalizadas.
Nome do artista.
Gênero musical.
Opções de organização.
Histórico de músicas recomendadas e salvas.
5. Componentes reutilizáveis

Desenvolver um sistema de componentes consistente, incluindo:

Sidebar.
Header.
Music Card.
Album Card.
Artist Card.
Recommendation Card.
AI Chat.
Chat Message.
Music Filters.
Statistics Card.
Interactive Chart.
Playlist Card.
Music Player.
Feedback Buttons.
Search Bar.
Modal.
Dropdown.
Tooltip.
Loading State.
Empty State.

Todos os componentes devem seguir o mesmo padrão visual e possuir estados de interação coerentes.

6. Experiência do usuário (UX)

A aplicação deve priorizar simplicidade e facilidade de utilização.

O usuário não precisa conhecer conceitos de Machine Learning para utilizar as funcionalidades.

A inteligência artificial deve funcionar como intermediária entre a linguagem natural do usuário e os modelos de recomendação e análise.

Criar fluxos intuitivos para:

Solicitar recomendações musicais.
Visualizar resultados.
Refinar recomendações.
Salvar músicas.
Consultar explicações da IA.
Explorar gráficos de popularidade.
Fazer perguntas sobre os resultados analíticos.

Adicionar estados visuais de carregamento, sucesso, erro e ausência de resultados.

7. Organização do Figma

Organize o projeto profissionalmente, utilizando páginas e componentes bem estruturados.

Criar as seguintes páginas no arquivo:

01 — Design System.
02 — Components.
03 — Home.
04 — Music Discovery.
05 — Music Insights.
06 — My Music Profile.
07 — Favorites & Playlists.
08 — Prototype.

No Design System, definir:

Paleta de cores.
Tipografia.
Escala de espaçamento.
Bordas e arredondamentos.
Sombras.
Ícones.
Botões.
Cards.
Estados dos componentes.

Utilizar Auto Layout, componentes reutilizáveis, variantes e estilos consistentes.

8. Protótipo e interatividade

Criar um protótipo navegável no Figma.

As principais interações devem incluir:

Navegação entre as páginas pela sidebar.
Abertura da tela de recomendações.
Interação visual com o campo do assistente de IA.
Apresentação de resultados de recomendação.
Abertura de explicações sobre recomendações.
Aplicação visual de filtros.
Navegação entre gráficos e análises.
Favoritar músicas.
Navegação entre playlists.

Não é necessário implementar backend, LLM ou Machine Learning. O foco é exclusivamente o design e a prototipação da experiência frontend.

9. Diretrizes de qualidade

O resultado final deve:

Ter aparência de um produto comercial real.
Apresentar consistência visual em todas as telas.
Evitar excesso de informações e poluição visual.
Utilizar espaçamentos adequados.
Priorizar legibilidade.
Apresentar gráficos claros e visualmente atraentes.
Ter uma identidade própria.
Ser responsivo, priorizando inicialmente o desktop.
Utilizar conteúdo demonstrativo coerente com o universo musical.
10. Resultado esperado

Entregar um protótipo de alta fidelidade (High-Fidelity UI) de uma plataforma web chamada MusicAI.

O design deve combinar a experiência de descoberta musical do Spotify com a capacidade analítica de um dashboard moderno e a interação conversacional de uma aplicação baseada em inteligência artificial.

Prioridade máxima: as telas Home, Descobrir Músicas e Análise de Popularidade devem receber maior atenção visual, pois representam o núcleo funcional e o principal diferencial do projeto.

Desenvolva uma interface visualmente impressionante, profissional, intuitiva e pronta para servir como referência para a implementação posterior em React e TypeScript.