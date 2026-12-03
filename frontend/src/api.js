// Cliente da API MusicAI (FastAPI). Base configurável por EXPO_PUBLIC_API_URL.
const BASE = (process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

let token = null;
let aoExpirar = null;

export const definirToken = (t) => { token = t; };
export const definirAoExpirar = (fn) => { aoExpirar = fn; };

function mensagemDeErro(corpo, status) {
  const d = corpo && corpo.detail;
  if (typeof d === 'string') return d;
  if (Array.isArray(d) && d.length) return d.map((e) => e.msg).join('; ');
  return `Erro ${status} ao falar com o servidor.`;
}

async function req(caminho, { metodo = 'GET', corpo, auth = true } = {}) {
  const headers = {};
  if (corpo !== undefined) headers['Content-Type'] = 'application/json';
  if (auth && token) headers.Authorization = `Bearer ${token}`;
  let resp;
  try {
    resp = await fetch(`${BASE}${caminho}`, {
      method: metodo,
      headers,
      body: corpo !== undefined ? JSON.stringify(corpo) : undefined,
    });
  } catch {
    throw new Error('Não foi possível conectar à API. Ela está rodando em ' + BASE + '?');
  }
  if (resp.status === 204) return null;
  let dados = null;
  try { dados = await resp.json(); } catch { /* corpo vazio */ }
  if (resp.status === 401 && auth && token && aoExpirar) aoExpirar();
  if (!resp.ok) throw new Error(mensagemDeErro(dados, resp.status));
  return dados;
}

const qs = (o) => new URLSearchParams(
  Object.entries(o).filter(([, v]) => v !== undefined && v !== null && v !== ''),
).toString();

export const api = {
  cadastrar: (nome, login, senha) =>
    req('/create-usuario', { metodo: 'POST', auth: false, corpo: { nome, login, senha } }),
  login: (login, senha) =>
    req('/login-usuario', { metodo: 'POST', auth: false, corpo: { login, senha } }),
  usuario: (id) => req(`/usuarios/${id}`),
  atualizarUsuario: (id, dados) => req(`/usuarios/${id}`, { metodo: 'PATCH', corpo: dados }),
  generos: (limite = 40, principais = false) =>
    req(`/catalogo/generos?${qs({ limite, principais: principais || undefined })}`, { auth: false }),
  populares: (limite = 24, genero) => req(`/catalogo/populares?${qs({ limite, genero })}`, { auth: false }),
  busca: (q, limite = 20) => req(`/catalogo/busca?${qs({ q, limite })}`, { auth: false }),
  recomendacoes: (id, quantidade = 20) => req(`/usuarios/${id}/recomendacoes?${qs({ quantidade })}`),
  criarChat: (idUsuario, pergunta) =>
    req('/chat', { metodo: 'POST', corpo: { id_usuario: idUsuario, pergunta } }),
  enviarChat: (idUsuario, idChat, pergunta) =>
    req(`/chat/${idUsuario}/${idChat}`, { metodo: 'PUT', corpo: { pergunta } }),
  obterChat: (idUsuario, idChat) => req(`/chats/${idUsuario}/${idChat}`),
};

// ---- sessão persistida (somente web) ----------------------------------
const CHAVE = 'musicai.sessao';
export const sessao = {
  ler() { try { return JSON.parse(localStorage.getItem(CHAVE)) || null; } catch { return null; } },
  salvar(v) { try { localStorage.setItem(CHAVE, JSON.stringify(v)); } catch { /* ignora */ } },
  limpar() { try { localStorage.removeItem(CHAVE); } catch { /* ignora */ } },
};
export const chatSalvo = {
  ler(uid) { try { return JSON.parse(localStorage.getItem(`musicai.chat.${uid}`)); } catch { return null; } },
  salvar(uid, id) { try { localStorage.setItem(`musicai.chat.${uid}`, JSON.stringify(id)); } catch { /* ignora */ } },
};

// ---- utilidades de faixa ----------------------------------------------
export const idDe = (m) => (typeof m === 'string' ? m : m && m.id);
export const resumoFaixa = (t) => ({
  id: t.id, name: t.name, artists: t.artists || [], genres: t.genres || [],
  album_name: t.album_name, popularity: t.popularity,
});
export const maiuscula = (s) => (s || '').replace(/(^|[\s-])(\p{L})/gu, (_, a, b) => a + b.toUpperCase());
