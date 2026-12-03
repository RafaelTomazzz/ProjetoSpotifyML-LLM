import React, { useEffect, useRef, useState } from 'react';
import { api, maiuscula, resumoFaixa } from '../api';
import { Carregando, Erro, Logo, TrackRow } from '../components/ui';
import { Icon } from '../icons';

const TOTAL = 5;

export default function Onboarding({ usuario, aoConcluir, sair }) {
  const [passo, setPasso] = useState(1);
  const [generos, setGeneros] = useState(null);
  const [escGeneros, setEscGeneros] = useState([]);
  const [populares, setPopulares] = useState(null);
  const [escMusicas, setEscMusicas] = useState([]);
  const [termo, setTermo] = useState('');
  const [achadas, setAchadas] = useState(null);
  const [erro, setErro] = useState('');
  const [salvando, setSalvando] = useState(false);
  const timer = useRef(null);

  const carregarGeneros = () => {
    setErro('');
    api.generos(48, true).then(setGeneros).catch((e) => setErro(e.message));
  };
  useEffect(carregarGeneros, []);

  // Populares já filtradas pelos gêneros escolhidos (variedade pelo gosto declarado).
  useEffect(() => {
    if (passo !== 2) return;
    setPopulares(null);
    const partes = escGeneros.slice(0, 5);
    Promise.all(partes.map((g) => api.populares(6, g)))
      .then((listas) => {
        const vistos = new Set();
        const mistura = [];
        for (let i = 0; i < 6; i++) {
          for (const l of listas) {
            const t = l[i];
            if (t && !vistos.has(t.id)) { vistos.add(t.id); mistura.push(t); }
          }
        }
        setPopulares(mistura);
      })
      .catch((e) => setErro(e.message));
  }, [passo]);

  useEffect(() => {
    clearTimeout(timer.current);
    if (termo.trim().length < 2) { setAchadas(null); return; }
    timer.current = setTimeout(() => {
      api.busca(termo.trim(), 12).then(setAchadas).catch((e) => setErro(e.message));
    }, 350);
    return () => clearTimeout(timer.current);
  }, [termo]);

  const alternarGenero = (g) =>
    setEscGeneros((l) => (l.includes(g) ? l.filter((x) => x !== g) : l.length < TOTAL ? [...l, g] : l));
  const alternarMusica = (t) =>
    setEscMusicas((l) => (l.some((x) => x.id === t.id) ? l.filter((x) => x.id !== t.id) : l.length < TOTAL ? [...l, t] : l));

  async function concluir() {
    setSalvando(true);
    setErro('');
    try {
      const atualizado = await api.atualizarUsuario(usuario.id, {
        generos_curtidas: escGeneros,
        musicas_curtidas: escMusicas.map(resumoFaixa),
      });
      aoConcluir(atualizado);
    } catch (e) {
      setErro(e.message);
      setSalvando(false);
    }
  }

  const lista = achadas || populares;
  const escolhida = (t) => escMusicas.some((x) => x.id === t.id);
  const ok = passo === 1 ? escGeneros.length === TOTAL : escMusicas.length === TOTAL;

  return (
    <div className="onb">
      <div className="onb-inner">
        <div className="d-flex justify-content-between align-items-center mb-4">
          <Logo />
          <button className="btn btn-ghost btn-sm" onClick={sair}>Sair</button>
        </div>

        <div className="text-muted-2 fw-bold small-2 mb-1">PASSO {passo} DE 2</div>
        <h1 className="fw-bold mb-1" style={{ fontSize: 'clamp(1.6rem, 4vw, 2.5rem)' }}>
          {passo === 1 ? `Olá, ${usuario.nome}! Escolha ${TOTAL} gêneros favoritos` : `Agora escolha ${TOTAL} músicas que você ama`}
        </h1>
        <p className="text-muted-2 mb-4">
          {passo === 1
            ? 'Isso ensina a IA o seu gosto — você pode mudar depois.'
            : 'Use a busca ou escolha entre as sugestões baseadas nos seus gêneros.'}
        </p>

        {erro && <Erro mensagem={erro} onTentar={passo === 1 ? carregarGeneros : undefined} />}

        {passo === 1 && (
          generos === null ? <Carregando n={8} /> : (
            <div className="d-flex flex-wrap gap-2">
              {generos.map((g) => (
                <button key={g.valor} className={`chip ${escGeneros.includes(g.valor) ? 'sel' : ''}`}
                  onClick={() => alternarGenero(g.valor)}>
                  {escGeneros.includes(g.valor) && <Icon name="check" size={14} className="me-1" />}
                  {maiuscula(g.valor)}
                </button>
              ))}
            </div>
          )
        )}

        {passo === 2 && (
          <>
            <div className="search-wrap mb-3" style={{ maxWidth: '100%' }}>
              <span className="lupa"><Icon name="search" size={20} /></span>
              <input className="form-control" placeholder="Buscar música ou artista" value={termo}
                onChange={(e) => setTermo(e.target.value)} aria-label="Buscar música ou artista" />
            </div>
            {escMusicas.length > 0 && (
              <div className="mb-3">
                <div className="fw-bold mb-1">Suas escolhas</div>
                {escMusicas.map((t) => (
                  <TrackRow key={t.id} t={t} selecionavel selecionada onPlay={alternarMusica} />
                ))}
              </div>
            )}
            <div className="fw-bold mb-1">{achadas ? 'Resultados da busca' : 'Sugestões para você'}</div>
            {lista === null ? <Carregando n={4} /> : lista.length === 0 ? (
              <div className="text-muted-2 py-4">Nenhuma música encontrada para “{termo}”.</div>
            ) : lista.filter((t) => !escolhida(t)).map((t) => (
              <TrackRow key={t.id} t={t} selecionavel selecionada={false} onPlay={alternarMusica} />
            ))}
          </>
        )}
      </div>

      <div className="onb-bar">
        <div className="d-flex align-items-center justify-content-between gap-3 mx-auto" style={{ maxWidth: 980 }}>
          <div className="fw-bold">
            {passo === 1 ? escGeneros.length : escMusicas.length} / {TOTAL}
            <span className="text-muted-2 fw-normal"> {passo === 1 ? 'gêneros' : 'músicas'}</span>
          </div>
          <div className="d-flex gap-2">
            {passo === 2 && <button className="btn btn-ghost" onClick={() => setPasso(1)}>Voltar</button>}
            {passo === 1 ? (
              <button className="btn btn-accent" disabled={!ok} onClick={() => setPasso(2)}>Continuar</button>
            ) : (
              <button className="btn btn-accent" disabled={!ok || salvando} onClick={concluir}>
                {salvando ? 'Salvando…' : 'Concluir'}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
