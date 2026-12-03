import React, { useEffect, useRef } from 'react';

// Player oficial do Spotify via IFrame API (web). Sem login no Spotify toca
// prévias de 30 s; logado no navegador, toca a faixa inteira.
let promessaApi = null;
function carregarApi() {
  if (promessaApi) return promessaApi;
  promessaApi = new Promise((resolve, reject) => {
    if (typeof document === 'undefined') { reject(new Error('Sem DOM.')); return; }
    window.onSpotifyIframeApiReady = resolve;
    const s = document.createElement('script');
    s.src = 'https://open.spotify.com/embed/iframe-api/v1';
    s.async = true;
    s.onerror = () => { promessaApi = null; reject(new Error('Falha ao carregar o player do Spotify.')); };
    document.body.appendChild(s);
  });
  return promessaApi;
}

export const urlSpotify = (id) => `https://open.spotify.com/track/${id}`;
const uriDe = (id) => `spotify:track:${id}`;

export default function SpotifyEmbed({ id, aoAtualizar, aoControlador }) {
  const raiz = useRef(null);
  const ctrl = useRef(null);
  const idAtual = useRef(id);
  const aoAtualizarRef = useRef(aoAtualizar);
  aoAtualizarRef.current = aoAtualizar;

  useEffect(() => {
    let vivo = true;
    carregarApi().then((api) => {
      if (!vivo || !raiz.current) return;
      const alvo = document.createElement('div');
      raiz.current.appendChild(alvo);
      api.createController(alvo, { uri: uriDe(idAtual.current), width: '100%', height: 80 }, (c) => {
        if (!vivo) { c.destroy(); return; }
        ctrl.current = c;
        aoControlador(c);
        c.addListener('ready', () => c.play());
        c.addListener('playback_update', (e) => aoAtualizarRef.current(e.data));
      });
    }).catch(() => aoControlador(null));
    return () => {
      vivo = false;
      if (ctrl.current) ctrl.current.destroy();
      aoControlador(null);
    };
  }, []);

  useEffect(() => {
    if (id === idAtual.current) return;
    idAtual.current = id;
    if (ctrl.current) { ctrl.current.loadUri(uriDe(id)); ctrl.current.play(); }
  }, [id]);

  return <div ref={raiz} style={{ colorScheme: 'normal' }} />;
}
