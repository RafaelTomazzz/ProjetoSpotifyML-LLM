import React, { useCallback, useEffect, useState } from 'react';
import 'bootstrap/dist/css/bootstrap.min.css';
import './src/theme.css';
import { api, definirAoExpirar, definirToken, sessao } from './src/api';
import Auth from './src/screens/Auth';
import Onboarding from './src/screens/Onboarding';
import Home from './src/screens/Home';

const TOTAL = 5;
const precisaOnboarding = (u) =>
  (u.musicas_curtidas || []).length < TOTAL || (u.generos_curtidas || []).length < TOTAL;

function prepararPagina() {
  if (typeof document === 'undefined') return;
  document.documentElement.setAttribute('data-bs-theme', 'dark');
  document.documentElement.lang = 'pt-BR';
  document.title = 'MusicAI';
  if (!document.getElementById('fonte-figtree')) {
    // Figtree: alternativa livre e muito próxima da Circular usada pelo Spotify.
    const l = document.createElement('link');
    l.id = 'fonte-figtree';
    l.rel = 'stylesheet';
    l.href = 'https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&display=swap';
    document.head.appendChild(l);
  }
}

export default function App() {
  const [usuario, setUsuario] = useState(null);
  const [pronto, setPronto] = useState(false);

  const sair = useCallback(() => {
    definirToken(null);
    sessao.limpar();
    setUsuario(null);
  }, []);

  const entrar = useCallback((resp) => {
    definirToken(resp.access_token);
    sessao.salvar({ token: resp.access_token, usuario: resp.usuario });
    setUsuario(resp.usuario);
  }, []);

  const atualizar = useCallback((u) => {
    setUsuario(u);
    const s = sessao.ler();
    if (s) sessao.salvar({ ...s, usuario: u });
  }, []);

  useEffect(() => {
    prepararPagina();
    definirAoExpirar(sair);
    const s = sessao.ler();
    if (!s) { setPronto(true); return; }
    definirToken(s.token);
    api.usuario(s.usuario.id)
      .then(setUsuario)
      .catch(sair)
      .finally(() => setPronto(true));
  }, [sair]);

  if (!pronto) return null;
  if (!usuario) return <Auth aoEntrar={entrar} />;
  if (precisaOnboarding(usuario)) return <Onboarding usuario={usuario} aoConcluir={atualizar} sair={sair} />;
  return <Home usuario={usuario} setUsuario={atualizar} sair={sair} />;
}
