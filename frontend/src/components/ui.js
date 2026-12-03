import React from 'react';
import { Icon } from '../icons';
import { maiuscula } from '../api';

function hash(str) {
  let h = 0;
  for (let i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) | 0;
  return Math.abs(h);
}

/** Capa gerada (o dataset não tem imagens): gradiente roxo/rosa/índigo estável por faixa. */
export function Cover({ id = '', size, radius, className = '' }) {
  const h = hash(String(id));
  const base = 255 + (h % 70) - 20;           // 235..305: do índigo ao magenta
  const a = `hsl(${base % 360} 70% 42%)`;
  const b = `hsl(${(base + 40 + (h % 30)) % 360} 75% 22%)`;
  const estilo = {
    background: `linear-gradient(${(h % 360)}deg, ${a}, ${b})`,
    ...(size ? { width: size, height: size } : {}),
    ...(radius !== undefined ? { borderRadius: radius } : {}),
  };
  return (
    <div className={`cover ${className}`} style={estilo}>
      <Icon name="music" size={size ? Math.round(size * 0.4) : 40} />
    </div>
  );
}

export const artistas = (t) => (t.artists || []).join(', ') || 'Artista desconhecido';

export function TrackCard({ t, atual, tocando, curtida, onPlay, onLike }) {
  return (
    <div className={`track-card ${atual ? 'atual' : ''}`} onClick={() => onPlay(t)}>
      <div className="cover-wrap mb-2">
        <Cover id={t.id} />
        <button className="play-fab" aria-label="Tocar" onClick={(e) => { e.stopPropagation(); onPlay(t); }}>
          <Icon name={atual && tocando ? 'pause' : 'play'} size={20} />
        </button>
      </div>
      <div className="d-flex align-items-start gap-1">
        <div className="flex-grow-1" style={{ minWidth: 0 }}>
          <div className="t-title fw-bold clamp-1" title={t.name}>{t.name}</div>
          <div className="text-muted-2 small-2 clamp-1" title={artistas(t)}>{artistas(t)}</div>
        </div>
        <button className={`icon-btn ${curtida ? 'on' : ''}`} aria-label="Curtir"
          onClick={(e) => { e.stopPropagation(); onLike(t); }}>
          <Icon name="heart" size={18} fill={curtida} />
        </button>
      </div>
    </div>
  );
}

export function TrackRow({ t, n, atual, tocando, curtida, onPlay, onLike, selecionavel, selecionada }) {
  return (
    <div className={`track-row ${atual ? 'atual' : ''}`} onClick={() => onPlay(t)}>
      {n !== undefined && <div className="text-muted-2 text-center" style={{ width: 22 }}>{atual && tocando ? '▶' : n}</div>}
      <Cover id={t.id} size={44} radius={4} />
      <div className="flex-grow-1" style={{ minWidth: 0 }}>
        <div className="t-title fw-bold clamp-1">{t.name}</div>
        <div className="text-muted-2 small-2 clamp-1">{artistas(t)}</div>
      </div>
      {(t.genres || [])[0] && <span className="badge-g d-none d-md-inline">{maiuscula(t.genres[0])}</span>}
      {selecionavel ? (
        <span className={`chip ${selecionada ? 'sel' : ''}`} style={{ padding: '.3rem .8rem' }}>
          {selecionada ? 'Escolhida' : 'Escolher'}
        </span>
      ) : (
        <button className={`icon-btn heart ${curtida ? 'on' : ''}`} aria-label="Curtir"
          onClick={(e) => { e.stopPropagation(); onLike(t); }}>
          <Icon name="heart" size={18} fill={curtida} />
        </button>
      )}
    </div>
  );
}

export function Carregando({ n = 6 }) {
  return (
    <div className="grid-cards">
      {Array.from({ length: n }).map((_, i) => <div key={i} className="skeleton" style={{ height: 230 }} />)}
    </div>
  );
}

export function Erro({ mensagem, onTentar }) {
  return (
    <div className="alert alert-danger d-flex justify-content-between align-items-center" role="alert">
      <span>{mensagem}</span>
      {onTentar && <button className="btn btn-sm btn-outline-light" onClick={onTentar}>Tentar de novo</button>}
    </div>
  );
}

export function Logo({ size = '1.6rem' }) {
  return <div className="brand" style={{ fontSize: size }}>Music<span className="dot">AI</span></div>;
}
