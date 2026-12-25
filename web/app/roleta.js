"use client";
/* eslint-disable @next/next/no-img-element */
// Cilindro de cenas em 3D que gira sozinho. A carta da frente é a escolhida.
import { useEffect, useImperativeHandle, useRef } from "react";
import { useAnimationFrame, useInView, useReducedMotion } from "motion/react";
import { miniatura } from "./config";

const VOLTA = 2 * Math.PI;
const GIRO = 0.00024; // radianos por ms: uma cena nova na frente a cada 2 s
const menor = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// controle: { vai(passos), sorteia() }; solta = gira sozinha; aoParar é chamado quando a pessoa mexe
export default function Roleta({ cenas, time, frente, solta, aoMudar, aoParar, temDemo, controle }) {
  const ref = useRef(null);
  const giro = useRef(0);
  const viagem = useRef(null); // { de, ate, passou, dura }: indo até uma carta
  const mao = useRef(null); // { x, andou, vel, quando }
  const embalo = useRef(1); // entra rodando forte e assenta
  const na = useRef(0);
  const parado = useReducedMotion();
  const naTela = useInView(ref, { amount: 0.2 });
  const fatia = VOLTA / cenas.length;

  const viaja = (ate, dura) => { viagem.current = { de: giro.current, ate, passou: 0, dura: parado ? 1 : dura }; };
  const passos = (n, dura = 550) => viaja((Math.round(giro.current / fatia) + n) * fatia, dura);
  useImperativeHandle(controle, () => ({
    vai: (n) => passos(n),
    para: () => passos(0, 300),
    sorteia: () => passos(cenas.length * 2 + 1 + Math.floor(Math.random() * (cenas.length - 1)), 3200),
  }));

  useAnimationFrame((_, delta) => {
    const el = ref.current;
    if (!el || (!naTela && na.current)) return;
    na.current = 1;
    const dt = Math.min(delta, 50);
    const v = viagem.current;
    if (v) {
      v.passou += dt;
      const p = Math.min(1, v.passou / v.dura);
      giro.current = v.de + (v.ate - v.de) * (1 - (1 - p) ** 4);
      if (p === 1) viagem.current = null;
    } else if (!mao.current && solta && !parado) {
      embalo.current *= Math.exp(-dt / 700);
      giro.current += dt * (GIRO + embalo.current * 0.006);
    }
    const largura = el.firstChild.offsetWidth;
    const raio = largura * 2.65;
    [...el.children].forEach((c, i) => {
      const a = i * fatia - giro.current;
      c.style.transform = `translate(-50%, -50%) translateZ(${-raio}px) rotateY(${a}rad) translateZ(${raio}px)`;
      c.style.zIndex = Math.round(100 + 100 * Math.cos(a)); // quem está na frente cobre quem está atrás
      c.dataset.costas = Math.cos(a) < 0;
      c.style.setProperty("--sombra", (0.42 * (1 - Math.cos(a))).toFixed(3));
    });
    const k = ((Math.round(giro.current / fatia) % cenas.length) + cenas.length) % cenas.length;
    if (k !== frente) aoMudar(k);
  });

  // ao trocar de aba com o dedo na roda, o "soltar" não chega
  useEffect(() => { const larga = () => { mao.current = null; }; addEventListener("blur", larga); return () => removeEventListener("blur", larga); }, []);

  const larga = () => {
    const m = mao.current;
    if (!m) return;
    mao.current = null;
    if (m.andou > 8) viaja(Math.round((giro.current + (performance.now() - m.quando < 80 ? m.vel * 260 : 0)) / fatia) * fatia, 700);
  };
  const clicou = (e) => {
    const k = [...ref.current.children].indexOf(e.target.closest("button"));
    if (k < 0) return;
    aoParar();
    viaja(giro.current + menor(k * fatia - giro.current), 700);
  };
  const andou = useRef(0);

  return (
    <div
      ref={ref} className="roleta" role="group" aria-label="Cenas"
      onPointerDown={(e) => { mao.current = { x: e.clientX, andou: 0, vel: 0, quando: 0 }; andou.current = 0; viagem.current = null; aoParar(); }}
      onPointerMove={(e) => {
        const m = mao.current;
        if (!m) return;
        const d = e.clientX - m.x;
        const agora = performance.now();
        const g = -d / (ref.current.firstChild.offsetWidth * 2.65);
        m.vel = m.quando ? g / Math.max(1, agora - m.quando) : 0;
        m.x = e.clientX; m.quando = agora; m.andou += Math.abs(d); andou.current = m.andou;
        giro.current += g;
      }}
      onPointerUp={larga} onPointerCancel={larga} onPointerLeave={larga}
      onDragStart={(e) => e.preventDefault()}
      onClick={(e) => { if (andou.current <= 8) clicou(e); }}
    >
      {cenas.map((c, k) => (
        <button key={c.id} type="button" tabIndex={-1} data-frente={k === frente} aria-label={c.nome} aria-pressed={k === frente}>
          <img src={miniatura(`/cenas/${time}/${c.id}.jpg`)} alt="" decoding="async" draggable={false} />
          {k === frente && !solta && temDemo(c.id) && <video src={`/videos/${c.id}.mp4`} muted loop autoPlay playsInline />}
          <span className="rodape-card">{c.nome}<small>demonstração</small></span>
        </button>
      ))}
    </div>
  );
}
