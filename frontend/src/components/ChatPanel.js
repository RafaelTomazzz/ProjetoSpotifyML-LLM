import React, { useEffect, useRef, useState } from 'react';
import { api, chatSalvo } from '../api';
import { Icon } from '../icons';

const SUGESTOES = [
  'Quero músicas animadas para treinar',
  'Algo tranquilo para estudar',
  'Músicas tristes e acústicas',
  'Rock dos anos 80',
];

const semPensamento = (t) => t.replace(/<think>[\s\S]*?<\/think>/g, '').trim();

/** Mensagens que o usuário enxerga: pedidos e respostas de texto da IA. */
function visiveis(msgs) {
  return msgs
    .filter((m) => (m.role === 'user' || m.role === 'assistant') && typeof m.content === 'string')
    .map((m) => ({ papel: m.role, texto: m.role === 'assistant' ? semPensamento(m.content) : m.content }))
    .filter((m) => m.texto);
}

/** Faixas devolvidas pela ferramenta de recomendação na última rodada. */
function extrairRecs(msgs) {
  let ultimo = -1;
  msgs.forEach((m, i) => { if (m.role === 'user') ultimo = i; });
  const faixas = [];
  for (const m of msgs.slice(ultimo + 1)) {
    if (m.role !== 'tool') continue;
    try {
      const j = JSON.parse(m.content);
      if (Array.isArray(j) && j.length && j[0].id && j[0].name) faixas.push(...j);
    } catch { /* resultado de busca de artista/gênero */ }
  }
  return faixas;
}

function Texto({ texto }) {
  return texto.split(/(\*\*[^*]+\*\*)/g).map((p, i) =>
    p.startsWith('**') && p.endsWith('**') ? <strong key={i}>{p.slice(2, -2)}</strong> : <span key={i}>{p}</span>);
}

export default function ChatPanel({ usuario, aoRecomendar }) {
  const [msgs, setMsgs] = useState([]);
  const [texto, setTexto] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState('');
  const idChat = useRef(chatSalvo.ler(usuario.id));
  const fim = useRef(null);

  useEffect(() => {
    if (!idChat.current) return;
    api.obterChat(usuario.id, idChat.current)
      .then((c) => setMsgs(visiveis(c.mensagens)))
      .catch(() => { idChat.current = null; });
  }, [usuario.id]);

  useEffect(() => { fim.current && fim.current.scrollIntoView({ behavior: 'smooth' }); }, [msgs, enviando]);

  async function enviar(pergunta) {
    const p = (pergunta ?? texto).trim();
    if (!p || enviando) return;
    setTexto('');
    setErro('');
    setMsgs((l) => [...l, { papel: 'user', texto: p }]);
    setEnviando(true);
    try {
      let resp;
      if (idChat.current) {
        try { resp = await api.enviarChat(usuario.id, idChat.current, p); }
        catch (e) {
          if (!/não encontrado/i.test(e.message)) throw e;
          idChat.current = null;
        }
      }
      if (!resp) {
        resp = await api.criarChat(usuario.id, p);
        idChat.current = resp.id;
        chatSalvo.salvar(usuario.id, resp.id);
      }
      setMsgs(visiveis(resp.mensagens));
      const recs = extrairRecs(resp.mensagens);
      if (recs.length) aoRecomendar(recs, p);
    } catch (e) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  function novaConversa() {
    idChat.current = null;
    chatSalvo.salvar(usuario.id, null);
    setMsgs([]);
    setErro('');
  }

  return (
    <>
      <div className="d-flex align-items-center justify-content-between p-3 pb-2">
        <div className="panel-title d-flex align-items-center gap-2">
          <span className="text-accent"><Icon name="spark" size={18} fill /></span> Assistente
        </div>
        {msgs.length > 0 && (
          <button className="icon-btn" title="Nova conversa" aria-label="Nova conversa" onClick={novaConversa}>
            <Icon name="refresh" size={18} />
          </button>
        )}
      </div>

      <div className="scroll-y flex-grow-1 px-3 d-flex flex-column gap-2">
        {msgs.length === 0 && (
          <div className="mt-2">
            <p className="text-muted-2">
              Descreva a música que você quer ouvir e eu busco no catálogo, levando em conta o seu gosto.
            </p>
            <div className="d-flex flex-column gap-2">
              {SUGESTOES.map((s) => (
                <button key={s} className="sugestao" onClick={() => enviar(s)}>{s}</button>
              ))}
            </div>
          </div>
        )}
        {msgs.map((m, i) => (
          <div key={i} className={`bolha ${m.papel === 'user' ? 'user' : 'ia'}`}><Texto texto={m.texto} /></div>
        ))}
        {enviando && (
          <div className="bolha ia digitando" aria-label="A IA está respondendo"><span /><span /><span /></div>
        )}
        {erro && <div className="alert alert-danger py-2 small-2 mb-0">{erro}</div>}
        <div ref={fim} />
      </div>

      <form className="p-3 d-flex gap-2" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <input className="form-control" style={{ borderRadius: 999 }} value={texto} disabled={enviando}
          onChange={(e) => setTexto(e.target.value)} placeholder="Peça uma música…" aria-label="Mensagem para a IA" />
        <button className="btn btn-accent px-3" disabled={enviando || !texto.trim()} aria-label="Enviar">
          <Icon name="send" size={18} />
        </button>
      </form>
    </>
  );
}
