import React, { useCallback, useEffect, useRef, useState } from 'react';
import { api, idDe, maiuscula, resumoFaixa } from '../api';
import { Carregando, Erro, Logo, TrackCard, TrackRow } from '../components/ui';
import ChatPanel from '../components/ChatPanel';
import Player from '../components/Player';
import { Icon } from '../icons';

export default function Home({ usuario, setUsuario, sair }) {
  const [recs, setRecs] = useState(null);
  const [erroRecs, setErroRecs] = useState('');
  const [chatRecs, setChatRecs] = useState(null); // { pergunta, itens }
  const [termo, setTermo] = useState('');
  const [busca, setBusca] = useState(null);       // { itens } | { erro }
  const [atual, setAtual] = useState(null);
  const [fila, setFila] = useState([]);
  const [tocando, setTocando] = useState(false);
  const [segundos, setSegundos] = useState(0);
  const [duracao, setDuracao] = useState(0);
  const ctrl = useRef(null);
  const [painel, setPainel] = useState('musicas');
  const timer = useRef(null);

  const curtidas = (usuario.musicas_curtidas || []).filter((m) => typeof m === 'object' && m && m.name);
  const idsCurtidos = new Set((usuario.musicas_curtidas || []).map(idDe));

  const carregarRecs = useCallback(() => {
    setErroRecs('');
    setRecs(null);
    api.recomendacoes(usuario.id, 24).then(setRecs).catch((e) => setErroRecs(e.message));
  }, [usuario.id]);
  useEffect(carregarRecs, [carregarRecs]);

  // Uma seção da home para cada gênero escolhido pelo usuário.
  const generosEscolhidos = (usuario.generos_curtidas || []).filter((g) => typeof g === 'string');
  const chaveGeneros = generosEscolhidos.join('|');
  const [porGenero, setPorGenero] = useState(null);
  useEffect(() => {
    let vivo = true;
    setPorGenero(null);
    Promise.all(generosEscolhidos.map((g) =>
      api.populares(12, g).then((itens) => ({ genero: g, itens })).catch(() => ({ genero: g, itens: [] }))))
      .then((listas) => { if (vivo) setPorGenero(listas.filter((l) => l.itens.length > 0)); });
    return () => { vivo = false; };
  }, [chaveGeneros]);

  useEffect(() => {
    clearTimeout(timer.current);
    if (termo.trim().length < 2) { setBusca(null); return; }
    setBusca({ carregando: true });
    timer.current = setTimeout(() => {
      api.busca(termo.trim(), 24).then((itens) => setBusca({ itens })).catch((e) => setBusca({ erro: e.message }));
    }, 350);
    return () => clearTimeout(timer.current);
  }, [termo]);

  // Estado vindo do player oficial do Spotify (posição/duração em ms).
  const aoAtualizar = useCallback((e) => {
    if (!e) return;
    setTocando(!e.isPaused);
    setSegundos((e.position || 0) / 1000);
    setDuracao((e.duration || 0) / 1000);
  }, []);
  const aoControlador = useCallback((c) => { ctrl.current = c; }, []);
  const alternar = () => {
    if (ctrl.current) ctrl.current.togglePlay(); else setTocando((t) => !t);
  };
  const buscarPosicao = (s) => {
    setSegundos(s);
    if (ctrl.current) ctrl.current.seek(s);
  };

  const tocar = useCallback((faixa, lista) => {
    if (atual && atual.id === faixa.id) { alternar(); return; }
    setAtual(faixa);
    setSegundos(0);
    setDuracao(0);
    setTocando(true);
    if (lista) setFila(lista);
  }, [atual]);

  const irPara = (delta) => {
    const i = fila.findIndex((t) => atual && t.id === atual.id);
    const alvo = fila[i + delta];
    if (alvo) { setAtual(alvo); setSegundos(0); setDuracao(0); setTocando(true); } else { buscarPosicao(0); if (delta > 0) setTocando(false); }
  };
  useEffect(() => { if (duracao > 0 && !tocando && segundos >= duracao - 0.5) irPara(1); }); // fim da faixa → próxima

  async function curtir(faixa) {
    const atualLista = usuario.musicas_curtidas || [];
    const nova = idsCurtidos.has(faixa.id)
      ? atualLista.filter((m) => idDe(m) !== faixa.id)
      : [...atualLista, resumoFaixa(faixa)];
    setUsuario({ ...usuario, musicas_curtidas: nova }); // otimista
    try {
      setUsuario(await api.atualizarUsuario(usuario.id, { musicas_curtidas: nova }));
    } catch {
      setUsuario(usuario); // desfaz
    }
  }

  const aoRecomendar = (itens, pergunta) => {
    setChatRecs({ pergunta, itens });
    setTermo('');
    setPainel('musicas');
  };

  const props = (lista) => (t) => ({
    t, atual: atual && atual.id === t.id, tocando, curtida: idsCurtidos.has(t.id),
    onPlay: (x) => tocar(x, lista), onLike: curtir,
  });

  const saudacao = (() => {
    const h = new Date().getHours();
    return h < 12 ? 'Bom dia' : h < 18 ? 'Boa tarde' : 'Boa noite';
  })();

  const secao = (titulo, itens, extra) => (
    <section className="mb-4">
      <div className="d-flex justify-content-between align-items-center mb-2">
        <h2 className="fs-4 fw-bold mb-0">{titulo}</h2>{extra}
      </div>
      <div className="grid-cards">
        {itens.map((t) => <TrackCard key={t.id} {...props(itens)(t)} />)}
      </div>
    </section>
  );

  return (
    <div className="shell" data-painel={painel}>
      {/* Esquerda: chat com a IA */}
      <aside className="card-panel col-chat">
        <ChatPanel usuario={usuario} aoRecomendar={aoRecomendar} />
      </aside>

      {/* Centro: busca + recomendações */}
      <main className="card-panel col-main">
        <div className="main-head">
          <div className="d-flex align-items-center gap-3">
            <div className="d-none d-xl-block"><Logo size="1.3rem" /></div>
            <div className="search-wrap">
              <span className="lupa"><Icon name="search" size={20} /></span>
              <input className="form-control" value={termo} onChange={(e) => setTermo(e.target.value)}
                placeholder="O que você quer ouvir?" aria-label="Pesquisar músicas" />
            </div>
            <div className="ms-auto d-flex align-items-center gap-2">
              <span className="text-muted-2 d-none d-md-inline fw-bold">{usuario.nome}</span>
              <button className="icon-btn" onClick={sair} title="Sair" aria-label="Sair"><Icon name="logout" size={20} /></button>
            </div>
          </div>
        </div>

        <div className="scroll-y flex-grow-1 px-4 pb-4">
          {termo.trim().length >= 2 ? (
            <section className="mt-2">
              <h2 className="fs-4 fw-bold mb-2">Resultados para “{termo.trim()}”</h2>
              {busca && busca.carregando && <Carregando n={4} />}
              {busca && busca.erro && <Erro mensagem={busca.erro} />}
              {busca && busca.itens && (busca.itens.length === 0
                ? <div className="text-muted-2 py-4">Nenhuma música encontrada.</div>
                : busca.itens.map((t, i) => <TrackRow key={t.id} n={i + 1} {...props(busca.itens)(t)} />))}
            </section>
          ) : (
            <>
              <h1 className="fw-bold mt-2 mb-3" style={{ fontSize: 'clamp(1.6rem,3vw,2.2rem)' }}>
                {saudacao}, {usuario.nome}
              </h1>

              {chatRecs && secao(`Sugestões da IA — “${chatRecs.pergunta}”`, chatRecs.itens, (
                <button className="icon-btn" title="Limpar" aria-label="Limpar sugestões" onClick={() => setChatRecs(null)}>
                  <Icon name="x" size={18} />
                </button>
              ))}

              {erroRecs ? <Erro mensagem={erroRecs} onTentar={carregarRecs} /> : recs === null ? (
                <section className="mb-4"><h2 className="fs-4 fw-bold mb-2">Recomendado para você</h2><Carregando /></section>
              ) : recs.length === 0 ? (
                <div className="text-muted-2 py-4">Ainda não temos recomendações. Converse com a IA!</div>
              ) : secao('Recomendado para você', recs, (
                <button className="icon-btn" title="Atualizar" aria-label="Atualizar recomendações" onClick={carregarRecs}>
                  <Icon name="refresh" size={18} />
                </button>
              ))}

              {porGenero && porGenero.map((l) => (
                <React.Fragment key={l.genero}>{secao(maiuscula(l.genero), l.itens)}</React.Fragment>
              ))}

              {curtidas.length > 0 && secao('Suas músicas curtidas', curtidas)}
            </>
          )}
        </div>
      </main>

      {/* Direita: música tocando */}
      <aside className="card-panel col-player">
        <Player
          faixa={atual} tocando={tocando} segundos={segundos} duracao={duracao} fila={fila}
          curtida={atual ? idsCurtidos.has(atual.id) : false}
          onToggle={alternar} onProxima={() => irPara(1)} onAnterior={() => irPara(-1)}
          onSeek={buscarPosicao} onLike={curtir}
          onAtualizar={aoAtualizar} onControlador={aoControlador}
          onEscolher={(t) => tocar(t, fila)}
        />
      </aside>

      <nav className="mobile-tabs" aria-label="Painéis">
        {[['chat', 'Chat'], ['musicas', 'Músicas'], ['tocando', 'Tocando']].map(([k, nome]) => (
          <button key={k} className={painel === k ? 'on' : ''} onClick={() => setPainel(k)}>{nome}</button>
        ))}
      </nav>
    </div>
  );
}
