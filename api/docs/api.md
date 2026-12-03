# API

A API usa FastAPI e SQLite. Ao iniciar, cria as tabelas `USUARIOS`,
`USUARIOS_CHAT` e `CHATS` se ainda não existirem. Os arrays são armazenados
como JSON no SQLite e retornados como arrays JSON pela API. As senhas são
armazenadas com hash PBKDF2-SHA256 e nunca são incluídas nas respostas.
`USUARIOS.artistas_curtidos` guarda os artistas favoritos adicionados pela API.

## Executar

Instale as dependências do projeto e inicie o servidor na raiz:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

O banco padrão fica em `data/musicai.db`. Para usar outro arquivo, configure
`MUSICAI_DATABASE_PATH` antes de iniciar a aplicação. A documentação interativa
fica em `http://127.0.0.1:8000/docs`. Configure também `MUSICAI_TOKEN_SECRET`
com pelo menos 32 bytes aleatórios para emitir e validar tokens. As rotas de
chat precisam de `NVIDIA_API_KEY` configurada no ambiente ou no `.env`.

## Rotas

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/health` | Verifica se a API está ativa |
| `POST` | `/create-usuario` | Cadastra usuário; favoritos começam nulos |
| `POST` | `/login-usuario` | Valida credenciais e retorna token e usuário |
| `POST` | `/chat` | Cria conversa e envia a primeira pergunta à LLM |
| `PUT` | `/chat/{id_usuario}/{id_chat}` | Envia outra pergunta à LLM |
| `GET` | `/chats/{id_usuario}/{id_chat}` | Consulta conversa |
| `GET` | `/musicas` | Retorna as 20 faixas mais populares do CSV |
| `GET` | `/musicas-by-genero/{genero}` | Retorna até 20 faixas populares do gênero |
| `PUT` | `/add-musica-curtida` | Adiciona faixa aos favoritos do usuário |
| `PUT` | `/add-artista-curtido` | Adiciona artista aos favoritos do usuário |
| `GET` | `/usuarios/{user_id}/recomendacoes?quantidade=10` | Recomendações personalizadas (content-based) a partir dos favoritos |
| `POST` | `/usuarios` | Alias de cadastro compatível |
| `POST` | `/auth/login` | Alias de login compatível |
| `GET` | `/usuarios/{user_id}` | Consulta usuário autenticado |
| `PATCH` | `/usuarios/{user_id}` | Atualiza dados ou favoritos |
| `DELETE` | `/usuarios/{user_id}` | Remove usuário e seus vínculos |

Cadastro (o campo `nome` é opcional; se omitido, usa o login):

```json
{
  "nome": "Ana",
  "login": "ana",
  "senha": "senha-segura",
  "musicas_curtidas": ["spotify:track:123"],
  "generos_curtidas": ["indie rock"]
}
```

Login:

```json
{
  "login": "ana",
  "senha": "senha-segura"
}
```

O login retorna `access_token`, `token_type` e `usuario`. Envie o token como
`Authorization: Bearer <access_token>` nas rotas que recebem um usuário; o
token expira após uma hora. Para criar um chat, envie `id_usuario` e `pergunta`;
para continuar, envie `pergunta` no `PUT`. Favoritar usa os campos
`id_usuario` e `musica` ou `artista`. As faixas retornadas contêm `id`, `name`,
`album_name`, `artists`, `genre` e `popularity`; letras não são incluídas.

Login repetido retorna `409`; credenciais inválidas retornam `401`; recursos
inexistentes retornam `404`. As músicas são lidas de `datasets/songs.csv`,
processadas em blocos e ordenadas por popularidade.

## Recomendações personalizadas

`GET /usuarios/{user_id}/recomendacoes` (token Bearer) monta o perfil do usuário
a partir de `musicas_curtidas` (ids Spotify, ou objetos com `id`),
`generos_curtidas` e `artistas_curtidos` (nomes, ou objetos com `name`) e
retorna uma lista de faixas com `id`, `name`, `album_name`, `popularity`,
`artists`, `genres`, `language` e `regiao`. Sem favoritos, retorna as mais
populares. Faixas já curtidas não voltam. O mesmo perfil é aplicado
automaticamente às recomendações do chat. Requer
`joblibs/matriz_features.npy` e `datasets/songs-catalogo.pkl`
(`python gerar-catalogo.py`); sem eles a rota responde `503`.

## Catálogo (usado pelo frontend, sem autenticação)

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/catalogo/generos?limite=40` | Gêneros mais frequentes (sem os regionais): `{valor, faixas}` |
| `GET` | `/catalogo/populares?limite=24&genero=jazz` | Faixas populares (1 por artista; exclui músicas natalinas, por sazonalidade) |
| `GET` | `/catalogo/busca?q=coldplay&limite=20` | Busca por nome da música ou do artista |

Todas retornam faixas com `id`, `name`, `album_name`, `popularity`, `artists`,
`genres`, `language` e `regiao`. A API habilita CORS para `localhost:8081`
(Expo web), `19006` e `5173`; use `MUSICAI_CORS_ORIGINS` (separadas por vírgula)
para mudar. Favoritos de músicas são guardados como objetos
`{id, name, artists, genres, ...}` (o perfil também aceita só o `id`).
