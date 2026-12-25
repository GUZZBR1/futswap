"use client";
// Comemoração de quando o vídeo fica pronto, nas cores do time: a bola vem na tela, GOOOOL, e as faixas abrem para o vídeo.
import { useEffect } from "react";
import { createPortal } from "react-dom";
import { useReducedMotion } from "motion/react";

const coresDe = {
  flamengo: ["#d3121b", "#151515", "#ffffff"], corinthians: ["#f4f4f4", "#151515", "#c8102e"], palmeiras: ["#0b7a43", "#f4f4f4", "#075a30"],
  saopaulo: ["#d3121b", "#f4f4f4", "#151515"], santos: ["#f4f4f4", "#151515", "#cfa93a"], gremio: ["#1a9bd7", "#151515", "#f4f4f4"],
};
export const corDoTime = (time) => { const [a, b, c] = coresDe[time] || coresDe.palmeiras; return { "--t1": a, "--t2": b, "--t3": c }; };

function Bola() {
  const gomos = [0, 72, 144, 216, 288];
  return (
    <svg className="festa-bola" viewBox="-50 -50 100 100" aria-hidden="true">
      <defs>
        <radialGradient id="luz" cx="35%" cy="30%"><stop offset="0" stopColor="#fff" /><stop offset=".65" stopColor="#e9e9e6" /><stop offset="1" stopColor="#9b9b97" /></radialGradient>
        <clipPath id="casco"><circle r="48" /></clipPath>
      </defs>
      <circle r="48" fill="url(#luz)" />
      <g clipPath="url(#casco)" stroke="#1b1b1b" strokeWidth="1.6" strokeLinejoin="round">
        <path fill="#1b1b1b" d="M0-17 16.2-5.3 10 13.8H-10L-16.2-5.3Z" />
        {gomos.map((g) => <g key={g} transform={`rotate(${g})`}><path d="M0-17V-33" /><path fill="#1b1b1b" d="M0-33 13-41 9-56H-9L-13-41Z" /><path fill="none" d="M13-41 27-31" /><path fill="none" d="M-13-41-27-31" /></g>)}
      </g>
    </svg>
  );
}

const DURA = 3300;
export function Festa({ time, aoFim }) {
  const parado = useReducedMotion();
  useEffect(() => {
    const t = setTimeout(aoFim, parado ? 0 : DURA);
    return () => clearTimeout(t);
  }, [aoFim, parado]);
  if (parado) return null;
  return createPortal( // no body, para cobrir também o topo do site
    <button type="button" className="festa" style={corDoTime(time)} onClick={aoFim} aria-label="Pular a comemoração">
      <span className="festa-raios" />
      <span className="festa-faixas">{Array.from({ length: 7 }, (_, i) => <i key={i} style={{ "--i": i, "--lado": i % 2 ? 1 : -1 }} />)}</span>
      <Bola />
      <span className="festa-grito" aria-hidden="true">{[..."GOOOOL!"].map((l, i) => <b key={i} style={{ "--i": i }}>{l}</b>)}</span>
      <span className="festa-flash" />
    </button>,
    document.body,
  );
}

export function Confete({ time }) {
  return (
    <span className="confete" style={corDoTime(time)} aria-hidden="true">
      {Array.from({ length: 48 }, (_, i) => (
        <i key={i} style={{ left: `${(i * 37) % 100}%`, background: `var(--t${(i % 3) + 1})`, "--x": `${((i * 53) % 160) - 80}px`, animationDelay: `${(i % 9) * 0.09}s`, animationDuration: `${2.2 + (i % 5) * 0.3}s` }} />
      ))}
    </span>
  );
}

// fundo que não para: refletores girando e o letreiro do estádio atrás do vídeo
export function Ambiente({ time, texto = "GOLAÇO" }) {
  const linha = `${texto} • `.repeat(8);
  return (
    <div className="ambiente" style={corDoTime(time)} aria-hidden="true">
      <span className="ambiente-luz" /><span className="ambiente-luz volta" />
      {[0, 1, 2].map((i) => <p key={i} className={i % 2 ? "volta" : ""}><span>{linha}</span><span>{linha}</span></p>)}
    </div>
  );
}
