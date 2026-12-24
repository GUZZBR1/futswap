"use client";
/* eslint-disable @next/next/no-img-element */
// Peças usadas pela página principal e pela de reações.
import { useEffect, useRef, useState } from "react";
import { AnimatePresence, animate, motion, useAnimationFrame, useInView, useMotionValue, useMotionValueEvent, useReducedMotion } from "motion/react";
import Link from "next/link";
import { oferta, clubes } from "./config";
import Logo from "./logo";

const H2 = "px-4 text-center text-[38px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[60px]";
function Aparece({ children, className, delay = 0, ...p }) {
  return (
    <motion.div className={className} initial={{ opacity: 0, y: 34, filter: "blur(8px)" }} whileInView={{ opacity: 1, y: 0, filter: "blur(0px)" }} viewport={{ once: true, amount: 0.15 }} transition={{ duration: 0.7, delay, ease: [0.22, 1, 0.36, 1] }} {...p}>
      {children}
    </motion.div>
  );
}

function Letras({ texto }) {
  let i = 0;
  const ultima = texto.replaceAll(" ", "").length - 1;
  return (
    <span className="rola" onPointerEnter={(e) => e.currentTarget.classList.add("rolando")} onAnimationEnd={(e) => { if (+e.target.parentElement.style.getPropertyValue("--i") === ultima) e.currentTarget.classList.remove("rolando"); }}>
      <span className="leitor">{texto}</span>
      {texto.split(" ").map((palavra, p) => (
        <span key={p} aria-hidden="true">
          {p > 0 && " "}
          <span className="palavra">
            {[...palavra].map((l, k) => <span key={k} className="letra" style={{ "--i": i++ }}><span data-l={l}>{l}</span></span>)}
          </span>
        </span>
      ))}
    </span>
  );
}

// inclina o cartão na direção do mouse
const inclina = {
  onPointerMove: (e) => {
    if (e.pointerType !== "mouse") return;
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.rotate = `${-(e.clientY - r.top) / r.height + 0.5} ${(e.clientX - r.left) / r.width - 0.5} 0 9deg`;
  },
  onPointerLeave: (e) => { e.currentTarget.style.rotate = "none"; },
};

// links internos descem devagar, com começo e fim suaves; rolar com o dedo ou o mouse cancela
function useRolagemSuave() {
  useEffect(() => {
    let anima;
    const para = () => anima?.stop();
    const clique = (e) => {
      const a = e.target.closest?.('a[href^="#"]');
      if (!a || e.button || e.metaKey || e.ctrlKey || e.shiftKey || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      const href = a.getAttribute("href");
      const alvo = href === "#" ? null : document.getElementById(href.slice(1));
      if (href !== "#" && !alvo) return;
      e.preventDefault();
      para();
      const fim = alvo ? alvo.getBoundingClientRect().top + scrollY - (parseFloat(getComputedStyle(alvo).scrollMarginTop) || 0) : 0;
      const duration = Math.min(1.8, Math.max(1.2, Math.abs(fim - scrollY) / 2200));
      anima = animate(scrollY, fim, { duration, ease: [0.65, 0, 0.35, 1], onUpdate: (top) => window.scrollTo({ top, behavior: "instant" }) });
    };
    document.addEventListener("click", clique);
    addEventListener("wheel", para, { passive: true });
    addEventListener("touchstart", para, { passive: true });
    return () => { para(); document.removeEventListener("click", clique); removeEventListener("wheel", para); removeEventListener("touchstart", para); };
  }, []);
}

function Titulo({ a, b, className = H2 }) {
  return <Aparece><h2 className={className}><Letras texto={a} /><br /><span className="text-ink-3"><Letras texto={b} /></span></h2></Aparece>;
}

function Numero({ valor }) {
  const ref = useRef(null);
  const visto = useInView(ref, { once: true });
  const mv = useMotionValue(0);
  useMotionValueEvent(mv, "change", (v) => { ref.current.textContent = Math.round(v).toLocaleString("pt-BR"); });
  useEffect(() => { if (visto) return animate(mv, valor, { duration: 1.6 }).stop; }, [visto, valor, mv]);
  return <span ref={ref} className="num">0</span>;
}

function Botao({ children, href = "/planos", className = "h-12 px-6 text-[15px] w-full sm:w-auto" }) {
  return (
    <motion.a href={href} whileTap={{ scale: 0.96 }} className={`btn-shine inline-flex items-center justify-center gap-1.5 rounded-full font-medium ${className}`}>
      {children}
    </motion.a>
  );
}
const Secundario = ({ href, children, className = "w-full sm:w-auto" }) => (
  <a href={href} className={`btn-shine-light inline-flex h-12 items-center justify-center gap-1.5 rounded-full px-6 text-[15px] font-medium ${className}`}>{children}</a>
);

function Online() {
  const [n, setN] = useState(oferta.demo ? oferta.online : null);
  useEffect(() => {
    if (oferta.demo) return;
    const id = Math.random().toString(36).slice(2);
    const ping = () => fetch("/api/live", { method: "POST", body: id }).then((r) => r.json()).then((d) => setN(d.online)).catch(() => {});
    ping();
    const t = setInterval(ping, 15000);
    return () => clearInterval(t);
  }, []);
  if (!n) return null;
  return (
    <span className="num inline-flex items-center gap-2 text-[14px] text-ink-2">
      <motion.span aria-hidden="true" className="size-1.5 shrink-0 rounded-full bg-brand" animate={{ scale: [1, 1.9, 1], opacity: [1, 0.4, 1] }} transition={{ duration: 1.6, repeat: Infinity }} />
      <span><span className="font-semibold text-ink">{n}</span> {n === 1 ? "pessoa vendo" : "pessoas vendo"} agora</span>
    </span>
  );
}

// cenas passando no fundo, como numa lente olho de peixe: normais no meio, abertas nas bordas
const ABRE = 0.28;
// itens: [{ href, img }]
function Carrossel({ itens }) {
  const ref = useRef(null);
  const t = useRef(0);
  const parado = useReducedMotion();
  const naTela = useInView(ref);
  useAnimationFrame((_, delta) => {
    const el = ref.current;
    if (!el) return; // página guardada escondida pelo Next
    if (!naTela && t.current) return;
    const meio = el.clientWidth / 2;
    const largura = el.firstChild.offsetWidth;
    const passo = largura + 12;
    const total = passo * itens.length;
    if (!parado) t.current += Math.min(delta, 50) * 0.035;
    [...el.children].forEach((c, i) => {
      const x = ((((i * passo - t.current) % total) + total) % total) - total / 2;
      const u = x / meio; // -1 e 1 são as bordas da tela
      if (Math.abs(u) > 1.6) { c.style.visibility = "hidden"; return; }
      c.style.transform = `translate(-50%, -50%) translateX(${meio * (u + ABRE * u ** 3)}px) perspective(900px) rotateY(${-u * 24}deg) scale(${1 + 3 * ABRE * u * u})`;
      c.style.visibility = "visible";
    });
  });
  return (
    <div ref={ref} className="peixe" aria-hidden="true">
      {itens.map(({ href, img }) => (
        <a key={href} href={href} tabIndex={-1}>
          <img className="foto" src={img} alt="" decoding="async" />
        </a>
      ))}
    </div>
  );
}

// vídeo mudo em repetição: só existe perto da tela; longe dela fica a foto, que não gasta rede nem memória
function Clipe({ video, capa, nome, style }) {
  const caixa = useRef(null);
  const ref = useRef(null);
  const perto = useInView(caixa, { margin: "150px" });
  useEffect(() => {
    const v = ref.current;
    if (!perto || !v) return;
    v.play().catch(() => {});
    return () => v.pause();
  }, [perto]);
  return (
    <span ref={caixa} className="foto" style={style}>
      <img className="foto" src={capa} alt={perto ? "" : nome} loading="lazy" decoding="async" />
      {perto && <video ref={ref} className="foto" src={video} aria-label={nome} muted loop playsInline preload="auto" />}
    </span>
  );
}

// roda vista de fora: quem está na frente fica maior, quem vai para os lados sobe, encolhe e escurece
// a roda sempre alcança as duas bordas da tela
const raioDe = (el) => Math.max(el.firstChild.offsetWidth * 3.15, el.clientWidth * 0.56);
// cartas: [{ href, img, alt, legenda }]; unicas = quantas vêm antes de repetir. O raio serve para 18 cartas
function Roda({ cartas, unicas = cartas.length }) {
  const fatia = (2 * Math.PI) / cartas.length;
  const ref = useRef(null);
  const giro = useRef(null);
  const mao = useRef({ x: null, andou: 0, parada: false });
  const mouse = useRef({ carta: null, x: 0, y: 0 }); // carta sob o mouse e onde ele está nela, de -1 a 1
  const vira = useRef(cartas.map(() => [0, 0, 0]));
  const parado = useReducedMotion();
  const naTela = useInView(ref);
  useAnimationFrame((_, delta) => {
    const el = ref.current;
    if (!el) return; // página guardada escondida pelo Next
    if (!naTela && giro.current !== null) return;
    giro.current ??= 0;
    if (!parado && !mao.current.parada && mao.current.x === null) giro.current += Math.min(delta, 50) * 0.00009;
    const largura = el.firstChild.offsetWidth;
    const raio = raioDe(el);
    [...el.children].forEach((c, i) => {
      const a = Math.atan2(Math.sin(i * fatia - giro.current), Math.cos(i * fatia - giro.current));
      const frente = Math.cos(a);
      // atrás da roda: não desenha
      if (frente < 0.12) { c.style.visibility = "hidden"; return; }
      // a carta vira de leve na direção do mouse e volta macio quando ele sai
      const m = mouse.current;
      const alvo = m.carta === c && !parado ? [m.x, m.y, 1] : [0, 0, 0];
      const v = vira.current[i];
      const passo = 1 - Math.exp(-Math.min(delta, 50) / 110);
      alvo.forEach((q, k) => { v[k] += (q - v[k]) * passo; });
      c.style.transform = `translate(-50%, -50%) translate(${Math.sin(a) * raio}px, ${(frente - 1) * largura * 0.32}px) rotateZ(${-Math.sin(a) * 7}deg) perspective(900px) rotateY(${a * 50 + v[0] * 14}deg) rotateX(${-v[1] * 9}deg) scale(${0.5 + 0.55 * frente + v[2] * 0.03})`;
      c.style.zIndex = Math.round(frente * 100);
      c.style.visibility = "visible";
      c.style.setProperty("--sombra", Math.min(0.85, (1 - frente) * 1.1));
    });
  });
  const solta = () => { mao.current.x = null; };
  return (
    <div
      ref={ref}
      className="roda"
      onPointerLeave={() => { solta(); mouse.current.carta = null; }}
      onPointerDown={(e) => { mao.current.x = e.clientX; mao.current.andou = 0; }}
      onPointerMove={(e) => {
        if (e.pointerType === "mouse") {
          const carta = e.target.closest(".camisa");
          const r = carta?.getBoundingClientRect();
          mouse.current = r ? { carta, x: ((e.clientX - r.left) / r.width) * 2 - 1, y: ((e.clientY - r.top) / r.height) * 2 - 1 } : { carta: null, x: 0, y: 0 };
        }
        const m = mao.current;
        if (m.x === null) return;
        const d = e.clientX - m.x;
        m.x = e.clientX;
        m.andou += Math.abs(d);
        giro.current -= d / raioDe(ref.current);
      }}
      onPointerUp={solta}
      onPointerCancel={solta}
      onFocus={(e) => { mao.current.parada = e.target.matches(":focus-visible"); }}
      onBlur={() => { mao.current.parada = false; }}
      onDragStart={(e) => e.preventDefault()}
      onClickCapture={(e) => { if (mao.current.andou > 8) e.preventDefault(); }}
    >
      {cartas.map(({ href, img, alt, legenda }, i) => (
        <a key={i} className="camisa" href={href} aria-hidden={i >= unicas || undefined} tabIndex={i >= unicas ? -1 : undefined}>
          <img className="foto" src={img} alt={alt} loading="lazy" />
          <span className="rodape-card">{legenda}</span>
        </a>
      ))}
    </div>
  );
}

function Depoimentos({ fotos }) {
  if (!oferta.demo) return null; // ainda não há depoimentos reais
  return (
    <section className="so-grande pt-36">
      <h2 className="px-4 text-center text-[38px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[52px]"><Letras texto="E o que os clientes dizem." /></h2>
      <div className="mx-auto mt-10 flex max-w-6xl flex-wrap justify-center gap-3">
        {fotos.map((foto, i) => (
          <Aparece key={foto} delay={i * 0.12} className="flex w-full max-w-[400px] flex-col rounded-2xl bg-card p-5 ring-1 ring-line">
            <p className="text-[20px] leading-snug font-medium">“Espaço para a fala de um cliente real.”</p>
            <img loading="lazy" className="mt-4 w-full rounded-xl object-cover ring-1 ring-line" style={{ aspectRatio: "1" }} src={foto} alt="" />
            <p className="mt-3 text-[12.5px] text-ink-3">Nome e @ do cliente, com autorização.</p>
          </Aparece>
        ))}
      </div>
    </section>
  );
}

const linhas = [["/", "Você no jogo", "Seu vídeo no jogo"], ["/reacoes", "Reações prontas", "Vídeos para postar"]];

// cabeçalho fixo: no computador as duas páginas ficam à vista; no celular abrem ao tocar no símbolo
function Topo({ atual, liberado, acao, planos }) {
  const [aberto, setAberto] = useState(false);
  const barra = useRef(null);
  useEffect(() => {
    if (!aberto) return;
    const fora = (e) => { if (e.key === "Escape" || (e.type === "pointerdown" && !barra.current.contains(e.target))) setAberto(false); };
    document.addEventListener("pointerdown", fora);
    document.addEventListener("keydown", fora);
    return () => { document.removeEventListener("pointerdown", fora); document.removeEventListener("keydown", fora); };
  }, [aberto]);
  return (
    <header className="topo">
      <motion.div ref={barra} initial={{ y: -80 }} animate={{ y: 0 }} className="topo-barra glass">
        <a className="marca-link" href="#"><Logo /></a>
        <button type="button" className="marca-menu" aria-expanded={aberto} aria-controls="linhas" onClick={() => setAberto(!aberto)}>
          <Logo /><svg viewBox="0 0 12 8" width="12" aria-hidden="true"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" /></svg><span className="leitor">Trocar de página</span>
        </button>
        <nav id="linhas" className="linhas" data-aberto={aberto} aria-label="O que você quer criar">
          {linhas.map(([href, nome, resumo]) => (
            <Link key={href} href={href} onClick={() => setAberto(false)} className={href === atual ? undefined : "btn-shine-light"} aria-current={href === atual ? "page" : undefined}><b>{nome}</b><small>{resumo}</small></Link>
          ))}
        </nav>
        <a className="btn-shine rounded-full px-4 py-2.5 text-[13.5px] font-medium whitespace-nowrap" href={planos}>{liberado ? "Comprar mais" : acao}</a>
      </motion.div>
    </header>
  );
}

// true quando o botão de compra da capa já saiu da tela e não há outro [data-compra] à vista
function usePassou(href, chave) {
  const [passou, setPassou] = useState(false);
  const [outro, setOutro] = useState(false);
  useEffect(() => {
    const botao = document.querySelector(`.capa-texto a[href="${href}"]`);
    if (!botao) return;
    const ver = new IntersectionObserver(([e]) => setPassou(!e.isIntersecting && e.boundingClientRect.top < 0));
    ver.observe(botao);
    const vistos = new Set();
    const outros = new IntersectionObserver((l) => { l.forEach((e) => (e.isIntersecting ? vistos.add(e.target) : vistos.delete(e.target))); setOutro(vistos.size > 0); });
    document.querySelectorAll("[data-compra]").forEach((e) => outros.observe(e));
    return () => { ver.disconnect(); outros.disconnect(); };
  }, [href, chave]);
  return passou && !outro;
}

// frase que troca sozinha na capa
function Frases({ lista }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setN((i) => (i + 1) % lista.length), 3000);
    return () => clearInterval(id);
  }, [lista]);
  return (
    <AnimatePresence mode="wait">
      <motion.p key={n} className="text-ink" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }}>⚽ {lista[n]}</motion.p>
    </AnimatePresence>
  );
}

function Manchete({ linhas }) {
  return (
    <h1 className="mx-auto max-w-[1200px] text-[40px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[52px] lg:text-[60px] xl:text-[72px]">
      {linhas.map((t, i) => (
        <motion.span key={t} className={`block ${i ? "text-ink-3" : ""}`} initial={{ opacity: 0, y: 40, filter: "blur(10px)" }} animate={{ opacity: 1, y: 0, filter: "blur(0px)" }} transition={{ duration: 0.8, delay: i * 0.18 }}><Letras texto={t} /></motion.span>
      ))}
    </h1>
  );
}

function Rodape({ frase, links }) {
  return (
    <footer className="rodape">
      <div>
        <Logo />
        <p>{frase}</p>
      </div>
      <nav aria-label="Rodapé">{[...links, ["/reembolso", "Política de reembolso"]].map(([href, nome]) => <a key={href} href={href}>{nome}</a>)}</nav>
      <small>© 2026 FutSwap</small>
    </footer>
  );
}

export { Aparece, Botao, Carrossel, Clipe, Depoimentos, Frases, Letras, Manchete, Numero, Online, Roda, Rodape, Secundario, Titulo, Topo, inclina, usePassou, useRolagemSuave };

// anel no hover: [filete de dentro, anel de fora]
const cores = { flamengo: ["#000", "#e30613"], corinthians: ["#000", "#fff"], palmeiras: ["#fff", "#006437"], saopaulo: ["#000", "#fe0000"], santos: ["#000", "#fff"], gremio: ["#000", "#0d80bf"] };

// escudos dos times: cada um leva à compra de uma cena daquele time
export function Escudos() {
  return (
    <span className="flex shrink-0">
      {clubes.map(([id, nome], i) => <a key={id} href={`/planos?plano=avulso&time=${id}`} title={nome} className={`time relative block size-8 rounded-[9px] ${i ? "-ml-3 group-hover:ml-1.5" : ""}`} style={{ zIndex: 6 - i, background: "#fff", padding: 3, "--c1": cores[id][0], "--c2": cores[id][1] }}><img className="size-full object-contain" width="32" height="32" alt={nome} src={`/clubes/${id}.png`} /></a>)}
    </span>
  );
}
