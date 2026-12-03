import React from 'react';
import { Cover, artistas } from './ui';
import { Icon } from '../icons';
import { maiuscula } from '../api';
import SpotifyEmbed, { urlSpotify } from './Spotify';

const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

export default function Player({
  faixa, tocando, segundos, duracao, curtida, fila,
  onToggle, onProxima, onAnterior, onSeek, onLike, onEscolher,
  onAtualizar, onControlador,
}) {
  if (!faixa) {
    return (
      <div className="d-flex flex-column align-items-center justify-content-center text-center text-muted-2 p-4 h-100">
        <Icon name="music" size={44} />
        <div className="fw-bold mt-3">Nada tocando</div>
        <div className="small-2">Escolha uma música para ver os detalhes aqui.</div>
      </div>
    );
  }
  const proximas = fila.slice(fila.findIndex((t) => t.id === faixa.id) + 1, undefined).slice(0, 6);
  return (
    <div className="scroll-y p-3 h-100">
      <div className="panel-title mb-3">Tocando agora</div>
      <Cover id={faixa.id} className="w-100" radius={10} />
      <style>{'.col-player .cover { aspect-ratio: 1; }'}</style>

      <div className="d-flex align-items-center gap-2 mt-3">
        <div className="flex-grow-1" style={{ minWidth: 0 }}>
          <div className="fw-bold fs-4 clamp-1" title={faixa.name}>{faixa.name}</div>
          <div className="text-muted-2 clamp-1">{artistas(faixa)}</div>
        </div>
        <button className={`icon-btn ${curtida ? 'on' : ''}`} onClick={() => onLike(faixa)} aria-label="Curtir">
          <Icon name="heart" size={24} fill={curtida} />
        </button>
      </div>

      {(faixa.genres || []).length > 0 && (
        <div className="d-flex flex-wrap gap-1 mt-2">
          {faixa.genres.slice(0, 4).map((g) => <span key={g} className="badge-g">{maiuscula(g)}</span>)}
        </div>
      )}
      {faixa.popularity != null && (
        <div className="text-muted-2 small-2 mt-2">Popularidade {Math.round(faixa.popularity)}/100</div>
      )}

      <a className="btn btn-ghost btn-sm mt-3" href={urlSpotify(faixa.id)} target="_blank" rel="noopener noreferrer">
        Abrir no Spotify
      </a>

      <div className="mt-3">
        <div className="progress-slim" role="slider" aria-label="Progresso" aria-valuenow={segundos}
          aria-valuemin={0} aria-valuemax={duracao}
          onClick={(e) => {
            const r = e.currentTarget.getBoundingClientRect();
            onSeek(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * duracao);
          }}>
          <div style={{ width: `${duracao > 0 ? Math.min(100, (segundos / duracao) * 100) : 0}%` }} />
        </div>
        <div className="d-flex justify-content-between text-muted-2 small-2 mt-1">
          <span>{mmss(segundos)}</span><span>{mmss(duracao)}</span>
        </div>
      </div>

      <div className="d-flex align-items-center justify-content-center gap-3 mt-2">
        <button className="icon-btn" onClick={onAnterior} aria-label="Anterior"><Icon name="prev" size={24} fill /></button>
        <button className="play-main" onClick={onToggle} aria-label={tocando ? 'Pausar' : 'Tocar'}>
          <Icon name={tocando ? 'pause' : 'play'} size={22} />
        </button>
        <button className="icon-btn" onClick={onProxima} aria-label="Próxima"><Icon name="next" size={24} fill /></button>
      </div>

      <div className="mt-3">
        <SpotifyEmbed id={faixa.id} aoAtualizar={onAtualizar} aoControlador={onControlador} />
      </div>
      <div className="text-muted-2 small-2 mt-1 text-center">
        Sem login no Spotify, toca uma prévia de 30 s. Entre na sua conta no navegador para ouvir a faixa inteira.
      </div>

      {proximas.length > 0 && (
        <div className="mt-4">
          <div className="fw-bold mb-2">A seguir</div>
          {proximas.map((t) => (
            <div key={t.id} className="track-row px-1" onClick={() => onEscolher(t)}>
              <Cover id={t.id} size={38} radius={4} />
              <div style={{ minWidth: 0 }}>
                <div className="fw-bold small clamp-1">{t.name}</div>
                <div className="text-muted-2 small-2 clamp-1">{artistas(t)}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
