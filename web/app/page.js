"use client";
/* eslint-disable @next/next/no-img-element */
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { AnimatePresence, MotionConfig, animate, motion, useAnimationFrame, useMotionValue, useMotionValueEvent, useInView, useReducedMotion } from "motion/react";
import { catalogo, cenas, clubes, miniatura, oferta } from "./config";
import Galeria from "./galeria";
import Logo from "./logo";
import Compositor from "./compositor";

// anel no hover: [filete de dentro, anel de fora]
const cores = { flamengo: ["#000", "#e30613"], corinthians: ["#000", "#fff"], palmeiras: ["#fff", "#006437"], saopaulo: ["#000", "#fe0000"], santos: ["#000", "#fff"], gremio: ["#000", "#0d80bf"] };
const perguntas = ["E se o Neymar aparecesse na sua casa?", "E se você marcasse o gol do título?", "E se o seu clube anunciasse você?", "E se você levantasse a taça?"];
const H2 = "px-4 text-center text-[38px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[60px]";
const src = (id) => `/cenas/${id}.jpg`;

// acesso guardado só neste navegador: é protótipo, não é controle de acesso
const CHAVE = "futswap-acesso";
const assina = (f) => { window.addEventListener(CHAVE, f); return () => window.removeEventListener(CHAVE, f); };
function guardaAcesso(v) {
  if (v) localStorage.setItem(CHAVE, "1");
  else localStorage.removeItem(CHAVE);
  window.dispatchEvent(new Event(CHAVE));
  window.scrollTo({ top: 0, behavior: "instant" });
}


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

function Botao({ children, className = "h-12 px-6 text-[15px] w-full sm:w-auto" }) {
  return (
    <motion.a href="/planos" whileTap={{ scale: 0.96 }} className={`btn-shine inline-flex items-center justify-center gap-1.5 rounded-full font-medium ${className}`}>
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
// alterna cena e time (7 e 5 não têm divisor comum, então a dupla não se repete); o Grêmio entra quando as imagens dele ficarem prontas
const mostruario = Array.from({ length: 20 }, (_, i) => `${clubes[i % 5][0]}/${catalogo[i % 7].id}`);
// leva ao pagamento com a cena e o time já marcados
const comprarCena = (cena, time = "flamengo", formato = "foto") => `/planos?plano=avulso&cena=${cena}&time=${time}&formato=${formato}`;

function Carrossel() {
  const ref = useRef(null);
  const t = useRef(0);
  const parado = useReducedMotion();
  const naTela = useInView(ref);
  useAnimationFrame((_, delta) => {
    const el = ref.current;
    if (!naTela && t.current) return;
    const meio = el.clientWidth / 2;
    const largura = el.firstChild.offsetWidth;
    const passo = largura + 12;
    const total = passo * mostruario.length;
    if (!parado) t.current += Math.min(delta, 50) * 0.035;
    [...el.children].forEach((c, i) => {
      const x = ((((i * passo - t.current) % total) + total) % total) - total / 2;
      const u = x / meio; // -1 e 1 são as bordas da tela
      c.style.transform = `translate(-50%, -50%) translateX(${meio * (u + ABRE * u ** 3)}px) perspective(900px) rotateY(${-u * 24}deg) scale(${1 + 3 * ABRE * u * u})`;
      c.style.visibility = Math.abs(u) > 1.6 ? "hidden" : "visible";
    });
  });
  return (
    <div ref={ref} className="peixe" aria-hidden="true">
      {mostruario.map((id) => (
        <a key={id} href={comprarCena(...id.split("/").reverse())} tabIndex={-1}>
          <img className="foto" src={miniatura(src(id))} alt="" decoding="async" />
        </a>
      ))}
    </div>
  );
}

// vídeo mudo em repetição; a foto do mesmo quadro segura o lugar enquanto carrega
function Clipe({ id, nome, style }) {
  const ref = useRef(null);
  const perto = useInView(ref, { margin: "200px" });
  useEffect(() => { if (perto) ref.current.play().catch(() => {}); else ref.current.pause(); }, [perto]);
  return <video ref={ref} className="foto" style={style} src={`/videos/${id}.mp4`} poster={miniatura(src(`flamengo/${id}`))} aria-label={nome} muted loop playsInline preload="none" />;
}

const frases = {
  flamengo: "O manto rubro-negro em você, do jeito que a Nação gosta.",
  corinthians: "Vista a camisa da Fiel e entre no jogo.",
  palmeiras: "O verde do Verdão, sob os refletores.",
  saopaulo: "As três cores no peito, direto do Tricolor.",
  santos: "O branco do Peixe, o mesmo que fez história.",
  gremio: "Azul, preto e branco: imortal como você.",
};

// roda vista de fora: quem está na frente fica maior, quem vai para os lados sobe, encolhe e escurece
const VOLTA = [...clubes, ...clubes, ...clubes];
const FATIA = (2 * Math.PI) / VOLTA.length;
// a roda sempre alcança as duas bordas da tela
const raioDe = (el) => Math.max(el.firstChild.offsetWidth * 3.15, el.clientWidth * 0.56);
function Camisas() {
  const ref = useRef(null);
  const giro = useRef(null);
  const mao = useRef({ x: null, andou: 0, parada: false });
  const mouse = useRef({ carta: null, x: 0, y: 0 }); // carta sob o mouse e onde ele está nela, de -1 a 1
  const vira = useRef(VOLTA.map(() => [0, 0, 0]));
  const parado = useReducedMotion();
  const naTela = useInView(ref);
  useAnimationFrame((_, delta) => {
    const el = ref.current;
    if (!naTela && giro.current !== null) return;
    giro.current ??= 0;
    if (!parado && !mao.current.parada && mao.current.x === null) giro.current += Math.min(delta, 50) * 0.00009;
    const largura = el.firstChild.offsetWidth;
    const raio = raioDe(el);
    [...el.children].forEach((c, i) => {
      const a = Math.atan2(Math.sin(i * FATIA - giro.current), Math.cos(i * FATIA - giro.current));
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
      {VOLTA.map(([v, nome], i) => (
        <a key={i} className="camisa" href={comprarCena("camisa", v)} aria-hidden={i >= clubes.length || undefined} tabIndex={i >= clubes.length ? -1 : undefined}>
          <img className="foto" src={src(`${v}/camisa`)} alt={`Você com a camisa do ${nome}`} loading="lazy" />
          <span className="rodape-card">
            <img src={`/clubes/${v}.png`} alt="" />
            <b>{nome}</b>
            <small>{frases[v]}</small>
          </span>
        </a>
      ))}
    </div>
  );
}

function Comparador() {
  const [i, setI] = useState(0);
  const lado = (img, selo, legenda, borda) => (
    <figure>
      <div className={`cromo relative aspect-[9/16] overflow-hidden rounded-[22px] bg-hover ring-1 sm:rounded-[28px] ${borda}`}>
        <AnimatePresence initial={false}>
          <motion.img key={img} loading="lazy" className="foto" src={src(img)} alt={selo} initial={{ opacity: 0, scale: 1.12 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.5 }} />
        </AnimatePresence>
        <span className="absolute top-2.5 left-2.5 z-10 rounded-full bg-black/60 px-2.5 py-1 text-[11.5px] font-medium text-white backdrop-blur-sm sm:text-[12.5px]">{selo}</span>
      </div>
      <figcaption className="mt-3 px-1 text-[13px] leading-snug text-ink-3">{legenda}</figcaption>
    </figure>
  );
  return (
    <div className="mx-auto mt-14 max-w-[680px]">
      <div className="grid grid-cols-2 gap-3 sm:gap-4">
        {lado("selfie", "Sua foto", "Uma selfie comum.", "ring-line")}
        <a href={comprarCena(cenas[i].id)} aria-label={`Comprar ${cenas[i].nome}`}>
          {lado(`flamengo/${cenas[i].id}`, "FutSwap", `${cenas[i].nome}. Gerado por IA.`, "ring-brand/60")}
        </a>
      </div>
      <div className="mt-8 flex justify-center gap-2 sm:gap-2.5" role="tablist" aria-label="Cenas">
        {cenas.map((c, k) => (
          <button key={c.id} role="tab" aria-selected={i === k} aria-label={c.nome} onClick={() => setI(k)} className={`cursor-pointer w-[56px] overflow-hidden rounded-xl bg-card ring-1 transition-opacity sm:w-[68px] ${i === k ? "ring-brand" : "opacity-55 ring-line hover:opacity-100"}`}>
            <img className="aspect-[3/4] w-full object-cover" src={miniatura(src(`flamengo/${c.id}`))} alt="" loading="lazy" />
          </button>
        ))}
      </div>
    </div>
  );
}

function Clubes() {
  const [i, setI] = useState(0);
  return (
    <div className="mx-auto mt-8 grid max-w-5xl grid-cols-1 gap-3 px-4 sm:px-6 lg:grid-cols-[340px_minmax(0,1fr)] lg:gap-4">
      <div role="tablist" aria-label="Clubes" className="flex gap-2 overflow-x-auto pb-1 [scrollbar-width:none] lg:flex-col lg:gap-0 lg:rounded-3xl lg:bg-card lg:px-2 lg:py-1 lg:ring-1 lg:ring-line">
        {clubes.map(([id, nome], k) => (
          <button key={id} role="tab" aria-selected={i === k} onClick={() => setI(k)} className={`cursor-pointer flex shrink-0 items-center gap-3 rounded-2xl p-2.5 text-left transition-colors lg:w-full lg:rounded-xl lg:px-3 lg:py-3 ${i === k ? "bg-hover ring-1 ring-line-2" : "bg-card ring-1 ring-line hover:bg-hover lg:bg-transparent lg:ring-0"}`}>
            <img className="size-10 shrink-0 rounded-[11px] object-contain" style={{ background: "#fff", padding: 4 }} src={`/clubes/${id}.png`} alt="" />
            <span className="block truncate text-[15px] font-semibold">{nome}</span>
          </button>
        ))}
      </div>
      <div role="tabpanel" className="min-w-0 rounded-3xl bg-card p-4 ring-1 ring-line sm:p-5">
        <div className="text-[17px] font-semibold">Torcida do {clubes[i][1]}</div>
        <motion.div key={i} tabIndex={0} role="group" aria-label="Cenas do clube" className="mt-4 flex snap-x gap-2.5 overflow-x-auto pb-1" initial="o" animate="v" variants={{ v: { transition: { staggerChildren: 0.08 } } }}>
          {cenas.map((c) => (
            <motion.a key={c.id} href={`/planos?plano=avulso&cena=${c.id}&time=${clubes[i][0]}`} variants={{ o: { opacity: 0, x: 30 }, v: { opacity: 1, x: 0 } }} className="cromo relative aspect-[9/16] w-[150px] shrink-0 snap-start overflow-hidden rounded-2xl bg-hover sm:w-[176px] lg:w-[258px]">
              <img className="foto" loading="lazy" src={src(`${clubes[i][0]}/${c.id}`)} alt={`${c.nome}, camisa do ${clubes[i][1]}`} />
              <span className="rodape-card text-[14px]">{c.nome}</span>
            </motion.a>
          ))}
        </motion.div>
      </div>
    </div>
  );
}

export default function Home() {
  const [n, setN] = useState(0);
  const liberado = useSyncExternalStore(assina, () => localStorage.getItem(CHAVE) === "1", () => false);
  useRolagemSuave();
  const [passou, setPassou] = useState(false);
  useEffect(() => {
    const botao = document.querySelector('.capa-texto a[href="/planos"]');
    if (!botao) return;
    const ver = new IntersectionObserver(([e]) => setPassou(!e.isIntersecting && e.boundingClientRect.top < 0));
    ver.observe(botao);
    return () => ver.disconnect();
  }, [liberado]);

  useEffect(() => {
    const id = setInterval(() => setN((i) => (i + 1) % perguntas.length), 3000);
    return () => clearInterval(id);
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <header className="fixed inset-x-0 top-[calc(12px+var(--sale-h))] z-40 px-3">
        <motion.div initial={{ y: -80 }} animate={{ y: 0 }} className="glass mx-auto flex h-14 max-w-[1080px] items-center gap-2 rounded-full pr-2 pl-4 sm:gap-4 sm:pl-5">
          <a className="shrink-0" href="#"><Logo /></a>
          {liberado ? <span className="selo ml-auto">✓ Liberado</span> : (
          <div className="ml-auto flex shrink-0 items-center gap-1 sm:gap-1.5">
            <a className="btn-shine-light rounded-full px-4 py-2.5 text-[13.5px] font-medium whitespace-nowrap max-sm:hidden" href="#reacoes">Reações</a>
            <a className="btn-shine rounded-full px-4 py-2.5 text-[13.5px] font-medium whitespace-nowrap" href="/planos">Quero o FutSwap</a>
          </div>
          )}
        </motion.div>
      </header>

      <main className="mx-auto max-w-[1400px] px-4 pt-[calc(92px+var(--sale-h))] pb-24 sm:px-6">
        {liberado ? <Compositor onSair={() => guardaAcesso(false)} /> : (<>
        <div className="capa">
          <Carrossel />
          <section className="capa-texto">
            <h1 className="mx-auto max-w-[1200px] text-[40px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[52px] lg:text-[60px] xl:text-[72px]">
              {["Crie os vídeos de futebol", "que você jamais conseguiria gravar."].map((t, i) => (
                <motion.span key={t} className={`block ${i ? "text-ink-3" : ""}`} initial={{ opacity: 0, y: 40, filter: "blur(10px)" }} animate={{ opacity: 1, y: 0, filter: "blur(0px)" }} transition={{ duration: 0.8, delay: i * 0.18 }}><Letras texto={t} /></motion.span>
              ))}
            </h1>
            <div className="mx-auto mt-6 max-w-2xl text-[18px] leading-relaxed text-ink-2">
              <AnimatePresence mode="wait">
                <motion.p key={n} className="text-ink" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }}>⚽ {perguntas[n]}</motion.p>
              </AnimatePresence>
              <p className="mt-2">Envie uma foto e a IA coloca você dentro do jogo. Assine o seu time ou pague só a cena que quiser.</p>
            </div>

            <div className="mt-5 flex justify-center">
              <div className="group inline-flex flex-wrap items-center justify-center gap-3 text-[13.5px] leading-snug text-ink-3">
                <span className="flex shrink-0">
                  {clubes.map(([id, nome], i) => <a key={id} href={`/planos?plano=avulso&time=${id}`} title={nome} className={`time relative block size-8 rounded-[9px] ${i ? "-ml-3 group-hover:ml-1.5" : ""}`} style={{ zIndex: 6 - i, background: "#fff", padding: 3, "--c1": cores[id][0], "--c2": cores[id][1] }}><img className="size-full object-contain" alt={nome} src={`/clubes/${id}.png`} /></a>)}
                </span>
                <span>Seu jogador. Seu time. Sua imaginação.</span>
              </div>
            </div>

            <div className="mt-9 flex justify-center">
              <div className="flex w-full max-w-[360px] flex-col gap-3 sm:inline-flex sm:w-auto sm:max-w-none">
                <div className="flex flex-col gap-3 sm:flex-row sm:justify-center">
                  <Botao>Liberar acesso</Botao>
                  <Secundario href="#viral">Ver a transformação</Secundario>
                </div>
                <Secundario href="#cenas" className="w-full">Ver exemplos →</Secundario>
                <a className="link-avulso" href="/planos?plano=avulso">Ou compre só uma cena, a partir de R${oferta.avulso.foto}</a>
              </div>
            </div>

            <div className="mt-6 flex flex-col items-center gap-2">
              <div className="num text-[14px] text-ink-2"><span className="font-semibold text-ink"><Numero valor={oferta.vendidos} /></span> vendidos até agora</div>
              <Online />
            </div>
          </section>
        </div>

        <section id="cenas" className="scroll-mt-28 pt-36">
          <Titulo a="Isso não aconteceu." b="Mas você pode criar." />
          <Aparece><p className="mx-auto mt-6 max-w-2xl text-center text-[20px] leading-relaxed text-ink sm:text-[24px]">Uma foto vira um momento de futebol que só existia na sua cabeça.</p></Aparece>
          <div className="destaque mx-auto mt-8 max-w-5xl">
            <Aparece className="grande cromo relative overflow-hidden rounded-2xl bg-hover ring-1 ring-line">
              <img className="foto" src={src("selfie")} alt="Sua selfie" style={{ width: "55%" }} />
              <motion.div className="metade corte" initial={{ x: "60%" }} whileInView={{ x: 0 }} viewport={{ once: true }} transition={{ duration: 1.1, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}>
                <Clipe id="estadio" nome="Você como jogador" style={{ left: "38%", width: "62%" }} />
              </motion.div>
              <span className="risco" />
              <span className="rodape-card text-[22px]">De torcedor a jogador</span>
              <a className="toque" href={comprarCena("estadio", "flamengo", "video")} aria-label="Comprar De torcedor a jogador" />
            </Aparece>
            {cenas.slice(1).map((c, i) => (
              <Aparece key={c.id} delay={0.12 * (i + 1)} whileHover={{ y: -10 }} {...inclina} className="menor cromo relative overflow-hidden rounded-2xl bg-hover ring-1 ring-line">
                <Clipe id={c.id} nome={c.nome} />
                <span className="rodape-card text-[15px]">{c.nome}</span>
                <a className="toque" href={comprarCena(c.id, "flamengo", "video")} aria-label={`Comprar ${c.nome}`} />
              </Aparece>
            ))}
          </div>
          <p className="mt-4 text-center text-[13px] text-ink-3">Demonstrações geradas por IA.</p>
        </section>

        <section id="camisas" className="pt-36">
          <div className="px-4"><Titulo a="Você com a camisa oficial" b="do seu time." /></div>
          <Camisas />
        </section>

        <section id="reacoes" className="mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 text-center sm:px-6">
          <Titulo a="A reação já está pronta." b="É só postar." />
          <p className="mx-auto mt-5 mb-8 max-w-xl text-[16px] leading-relaxed text-ink-2">Torcedores fictícios, gerados por IA, para a sua página de futebol.</p>
          <Galeria limite={6} />
          <div className="mt-8"><Secundario href="/biblioteca">Ver todas as reações</Secundario></div>
        </section>

        <section className="pt-36">
          <h2 className="px-4 text-center text-[38px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[52px]"><Letras texto="E o que os clientes dizem." /></h2>
          <div className="mx-auto mt-10 flex max-w-6xl flex-wrap justify-center gap-3">
            {["casa", "campeao"].map((id, i) => (
              <Aparece key={id} delay={i * 0.12} className="flex w-full max-w-[400px] flex-col rounded-2xl bg-card p-5 ring-1 ring-line">
                <p className="text-[20px] leading-snug font-medium">“Espaço para a fala de um cliente real.”</p>
                <img loading="lazy" className="mt-4 w-full rounded-xl object-cover ring-1 ring-line" style={{ aspectRatio: "1" }} src={src(`flamengo/${id}`)} alt="" />
                <p className="mt-3 text-[12.5px] text-ink-3">Nome e @ do cliente, com autorização.</p>
              </Aparece>
            ))}
          </div>
        </section>

        <section id="viral" className="mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 sm:px-6">
          <Titulo a="Era só uma selfie." b="Agora é um lance de craque." />
          <p className="mx-auto mt-5 max-w-xl text-center text-[16px] leading-relaxed text-ink-2">Toque numa cena. À esquerda a foto enviada, à direita o resultado.</p>
          <Comparador />
        </section>

        <section className="pt-36">
          <Titulo a="Seu clube, sua cena." b="Pronta para postar." />
          <Clubes />
        </section>

        <section id="preco" className="mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 sm:px-6">
          <Titulo a="Escolha sua jogada." b="Todo mês ou lance a lance." />
          <div className="escolha">
            <a className="escolha-cartao destaque-passe" href="/planos">
              <small>Passe Livre</small>
              <b>R${oferta.mensal}<i> por mês</i></b>
              <p>{oferta.creditos} créditos todo mês para o seu time. Cancele quando quiser.</p>
              <span className="btn-shine">Ver o Passe Livre</span>
            </a>
            <a className="escolha-cartao" href="/planos?plano=avulso">
              <small>Lance Avulso</small>
              <b>R${oferta.avulso.foto}<i> a foto</i></b>
              <p>Escolha a cena e o time. Pague só o que quiser.</p>
              <span className="btn-shine-light">Escolher cenas</span>
            </a>
          </div>
        </section>

        <section className="px-4 pt-36 pb-10 text-center sm:px-6">
          <Titulo a="Seu próximo viral" b="começa no apito." className="mx-auto max-w-2xl text-[40px] leading-[1.05] font-semibold tracking-[-0.03em] sm:text-[60px]" />
          <div className="mt-9 flex justify-center"><Botao>Liberar acesso</Botao></div>
        </section>

        <footer className="rodape">
          <div>
            <Logo />
            <p>Uma foto sua, o seu time e um lance de craque.</p>
          </div>
          <nav aria-label="Rodapé">
            <a href="#cenas">Exemplos</a>
            <a href="/biblioteca">Reações</a>
            <a href="/planos">Passe Livre</a>
            <a href="/planos?plano=avulso">Lance Avulso</a>
          </nav>
          <small>© 2026 FutSwap</small>
        </footer>
        </>)}
      </main>

      {!liberado && passou && <aside className="barra-mobile" aria-label="Comprar"><Botao className="h-12 w-full text-[15px]">Liberar acesso</Botao></aside>}
    </MotionConfig>
  );
}
