# MusicAI — Frontend

React (Expo, build web) + Bootstrap 5. Tema escuro estilo Spotify com roxo no lugar do verde,
fonte Figtree (alternativa livre à Circular).

## Fluxo
Cadastro → Login → escolher **5 gêneros** e **5 músicas** → Home:
chat com a IA (esquerda) · busca e recomendações (centro) · música tocando (direita).

## Rodar
1. API (na pasta `ProjetoSpotifyML-LLM`, com `.env` e catálogo gerado por `gerar-catalogo.py`):
   ```powershell
   $env:MUSICAI_TOKEN_SECRET = "uma-chave-aleatoria-com-32-bytes-ou-mais"
   python -m uvicorn api.main:app --port 8000
   ```
2. Frontend (nesta pasta):
   ```powershell
   npm install
   npm run web        # http://localhost:8081
   ```
Outra URL de API: `EXPO_PUBLIC_API_URL=http://host:porta`. Origens CORS extras na API: `MUSICAI_CORS_ORIGINS`.

## Observações
- Somente web: usa elementos HTML (`div`, `button`) para aplicar classes do Bootstrap; não roda no app nativo do Expo.
- O dataset não tem áudio nem capas: o player é demonstrativo e as capas são gradientes gerados pelo id da faixa.
- Se alterar `src/theme.css` e a mudança não aparecer, reinicie com `npx expo start --web --clear`.
