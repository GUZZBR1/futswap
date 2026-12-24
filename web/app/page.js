"use client";
/* eslint-disable @next/next/no-img-element */
import { createContext, useCallback, useContext, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { AnimatePresence, MotionConfig, animate, motion, useMotionValue, useMotionValueEvent, useInView } from "motion/react";
import { beneficios, faixaDe, oferta } from "./config";
import Compra from "./compra";
import Compositor from "./compositor";
import Escada from "./escada";
import Galeria from "./galeria";

const perguntas = ["E se o Neymar aparecesse na sua casa?", "E se você marcasse o gol do título?", "E se o seu clube anunciasse você?", "E se você levantasse a taça?"];
const clubes = [["flamengo", "Flamengo"], ["corinthians", "Corinthians"], ["palmeiras", "Palmeiras"], ["saopaulo", "São Paulo"], ["santos", "Santos"], ["gremio", "Grêmio"]];
const cenas = [
  { id: "estadio", nome: "De torcedor a jogador", tipo: "Entrada em campo" },
  { id: "casa", nome: "Ídolo na sua casa", tipo: "Churrasco" },
  { id: "contratacao", nome: "Anúncio de contratação", tipo: "Mercado da bola" },
  { id: "campeao", nome: "Campeão por um dia", tipo: "Final" },
];
const H2 = "px-4 text-center text-[38px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[60px]";
const src = (id) => `/cenas/${id}.jpg`;

const Comprando = createContext(() => {});

// acesso guardado só neste navegador: é protótipo, não é controle de acesso
const CHAVE = "futswap-acesso";
const assina = (f) => { window.addEventListener(CHAVE, f); return () => window.removeEventListener(CHAVE, f); };
function guardaAcesso(v) {
  if (v) localStorage.setItem(CHAVE, "1");
  else localStorage.removeItem(CHAVE);
  window.dispatchEvent(new Event(CHAVE));
  window.scrollTo({ top: 0, behavior: "instant" });
}

const { atual, restam } = faixaDe(oferta.vendidos);
const preco = oferta.precos[atual];
const proximo = oferta.precos[atual + 1];

function Aparece({ children, className, delay = 0, ...p }) {
  return (
    <motion.div className={className} initial={{ opacity: 0, y: 34, filter: "blur(8px)" }} whileInView={{ opacity: 1, y: 0, filter: "blur(0px)" }} viewport={{ once: true, amount: 0.15 }} transition={{ duration: 0.7, delay, ease: [0.22, 1, 0.36, 1] }} {...p}>
      {children}
    </motion.div>
  );
}

function Letras({ texto }) {
  let i = 0;
  return (
    <span className="rola">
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
  const comprar = useContext(Comprando);
  return (
    <motion.button type="button" onClick={comprar} whileTap={{ scale: 0.96 }} className={`cursor-pointer btn-shine inline-flex items-center justify-center gap-1.5 rounded-full font-medium ${className}`}>
      {children}
    </motion.button>
  );
}
const Secundario = ({ href, children, className = "w-full sm:w-auto" }) => (
  <a href={href} className={`btn-shine-light inline-flex h-12 items-center justify-center gap-1.5 rounded-full px-6 text-[15px] font-medium ${className}`}>{children}</a>
);

function Logo() {
  return (
    <span className="inline-flex items-center gap-2">
      <svg viewBox="0 0 32 32" className="size-[24px]" aria-hidden="true"><circle cx="16" cy="16" r="15" fill="#16ad66" /><path d="M9 13h12l-3.5-3.5M23 19H11l3.5 3.5" fill="none" stroke="#f2f2ee" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" /></svg>
      <span className="text-[16px] font-semibold tracking-tight">FutSwap</span>
    </span>
  );
}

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

function Carrossel() {
  const lista = [...cenas, ...cenas];
  return (
    <div className="group overflow-hidden [mask-image:linear-gradient(to_right,transparent,#000_5%,#000_95%,transparent)]">
      <div className="flex w-max animate-[marquee_45s_linear_infinite] group-hover:[animation-play-state:paused]">
        {[...lista, ...lista].map((c, i) => (
          <div key={i} className="w-[172px] shrink-0 pr-3 sm:w-[224px]">
            <motion.div whileHover={{ y: -8 }} {...inclina} className="overflow-hidden rounded-2xl bg-card ring-1 ring-line">
              <div className="cromo relative isolate aspect-[9/16] overflow-hidden bg-hover"><img className="foto zoom" src={src(c.id)} alt={c.nome} /></div>
              <div className="p-3">
                <div className="truncate text-[15px] font-semibold">{c.nome}</div>
                <div className="truncate text-[13px] text-ink-2">{c.tipo}</div>
              </div>
            </motion.div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Comparador() {
  const [i, setI] = useState(0);
  const lado = (img, selo, legenda, borda) => (
    <figure>
      <div className={`cromo relative aspect-[9/16] overflow-hidden rounded-[22px] bg-hover ring-1 sm:rounded-[28px] ${borda}`}>
        <AnimatePresence initial={false}>
          <motion.img key={img} className="foto" src={src(img)} alt={selo} initial={{ opacity: 0, scale: 1.12 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.5 }} />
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
        {lado(cenas[i].id, "FutSwap", `${cenas[i].nome}. Gerado por IA.`, "ring-brand/60")}
      </div>
      <div className="mt-8 flex justify-center gap-2 sm:gap-2.5" role="tablist" aria-label="Cenas">
        {cenas.map((c, k) => (
          <button key={c.id} role="tab" aria-selected={i === k} aria-label={c.nome} onClick={() => setI(k)} className={`cursor-pointer w-[56px] overflow-hidden rounded-xl bg-card ring-1 transition-opacity sm:w-[68px] ${i === k ? "ring-brand" : "opacity-55 ring-line hover:opacity-100"}`}>
            <img className="aspect-[3/4] w-full object-cover" src={src(c.id)} alt="" />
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
            <motion.div key={c.id} variants={{ o: { opacity: 0, x: 30 }, v: { opacity: 1, x: 0 } }} className="cromo relative aspect-[9/16] w-[150px] shrink-0 snap-start overflow-hidden rounded-2xl bg-hover sm:w-[176px] lg:w-[258px]">
              <img className="foto" src={src(c.id)} alt="" />
              <span className="rodape-card text-[14px]">{c.nome}</span>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </div>
  );
}

export default function Home() {
  const [n, setN] = useState(0);
  const [compra, setCompra] = useState(null); // null = fechada
  const liberado = useSyncExternalStore(assina, () => localStorage.getItem(CHAVE) === "1", () => false);
  const comprar = useCallback(() => setCompra({}), []);
  const fechar = useCallback(() => setCompra(null), []);
  const liberar = useCallback(() => { setCompra(null); guardaAcesso(true); }, []);

  // volta do Stripe quando o meio de pagamento redireciona
  useEffect(() => {
    const id = new URLSearchParams(location.search).get("session_id");
    if (!id) return;
    const t = setTimeout(() => { history.replaceState(null, "", location.pathname); setCompra({ sessao: id }); });
    return () => clearTimeout(t);
  }, []);

  useEffect(() => {
    const id = setInterval(() => setN((i) => (i + 1) % perguntas.length), 3000);
    return () => clearInterval(id);
  }, []);

  return (
    <MotionConfig reducedMotion="user">
    <Comprando.Provider value={comprar}>
      <header className="fixed inset-x-0 top-[calc(12px+var(--sale-h))] z-40 px-3">
        <motion.div initial={{ y: -80 }} animate={{ y: 0 }} className="glass mx-auto flex h-14 max-w-[1080px] items-center gap-2 rounded-full pr-2 pl-4 sm:gap-4 sm:pl-5">
          <a className="shrink-0" href="#"><Logo /></a>
          {liberado ? <span className="selo ml-auto">✓ Liberado</span> : (
          <div className="ml-auto flex shrink-0 items-center gap-1 sm:gap-1.5">
            <a className="px-2 py-2 text-[13.5px] text-ink-2 hover:text-ink max-sm:hidden sm:px-2.5" href="#preco">Entrar</a>
            <a className="btn-shine-light rounded-full px-4 py-2.5 text-[13.5px] font-medium whitespace-nowrap max-sm:hidden" href="#reacoes">Reações</a>
            <a className="btn-shine rounded-full px-4 py-2.5 text-[13.5px] font-medium whitespace-nowrap" href="#preco">Quero o FutSwap</a>
          </div>
          )}
        </motion.div>
      </header>

      <main className="mx-auto max-w-[1400px] px-4 pt-[calc(92px+var(--sale-h))] pb-24 sm:px-6">
        {liberado ? <Compositor onSair={() => guardaAcesso(false)} /> : (<>
        <div className="relative -mx-4 -mt-6 flex flex-col sm:-mx-6 sm:block">
          <section className="px-4 pt-10 pb-14 text-center sm:px-6 sm:pt-28">
            <h1 className="mx-auto max-w-[1200px] text-[40px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[52px] lg:text-[60px] xl:text-[72px]">
              {["Crie os vídeos de futebol", "que você jamais conseguiria gravar."].map((t, i) => (
                <motion.span key={t} className={`block ${i ? "text-ink-3" : ""}`} initial={{ opacity: 0, y: 40, filter: "blur(10px)" }} animate={{ opacity: 1, y: 0, filter: "blur(0px)" }} transition={{ duration: 0.8, delay: i * 0.18 }}><Letras texto={t} /></motion.span>
              ))}
            </h1>
            <div className="mx-auto mt-6 max-w-2xl text-[18px] leading-relaxed text-ink-2">
              <AnimatePresence mode="wait">
                <motion.p key={n} className="text-ink" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }}>⚽ {perguntas[n]}</motion.p>
              </AnimatePresence>
              <p className="mt-2">Envie uma foto e a IA coloca você dentro do jogo. {oferta.creditos} créditos por compra: cada um vira uma foto ou um vídeo.</p>
            </div>

            <div className="mt-5 flex justify-center">
              <div className="group inline-flex flex-wrap items-center justify-center gap-3 text-[13.5px] leading-snug text-ink-3">
                <span className="flex shrink-0">
                  {clubes.map(([id, nome], i) => <img key={id} title={nome} alt={nome} src={`/clubes/${id}.png`} className={`relative size-8 rounded-[9px] object-contain ring-2 ring-bg transition-[margin] duration-200 ${i ? "-ml-3 group-hover:ml-1.5" : ""}`} style={{ zIndex: 6 - i, background: "#fff", padding: 3 }} />)}
                </span>
                <span>Seu jogador. Seu time. Sua imaginação.</span>
              </div>
            </div>

            <div className="mt-9 flex justify-center">
              <div className="flex w-full max-w-[360px] flex-col gap-3 sm:inline-flex sm:w-auto sm:max-w-none">
                <div className="flex flex-col gap-3 sm:flex-row sm:justify-center">
                  <Botao>Liberar acesso por <span className="num">R${preco}</span></Botao>
                  <Secundario href="#viral">Ver a transformação</Secundario>
                </div>
                <Secundario href="#cenas" className="w-full">Ver exemplos →</Secundario>
              </div>
            </div>

            <div className="mt-6 flex flex-col items-center gap-2">
              <motion.div animate={{ scale: [1, 1.035, 1] }} transition={{ duration: 2.4, repeat: Infinity }} className="inline-flex flex-wrap items-center justify-center gap-x-2.5 gap-y-0.5 rounded-full bg-brand-soft px-5 py-2.5 ring-1 ring-brand/50">
                <span aria-hidden="true" className="size-2 shrink-0 rounded-full bg-brand-ink" />
                <span className="num text-[17px] leading-tight font-semibold text-ink sm:text-[19px]">{restam ? `Só ${restam} vagas por R$${preco}` : `Acesso por R$${preco}`}</span>
                {proximo && <span className="num text-[14.5px] text-ink-2">depois R${proximo}</span>}
              </motion.div>
              <div className="num text-[14px] text-ink-2"><span className="font-semibold text-ink"><Numero valor={oferta.vendidos} /></span> vendidos até agora</div>
              <Online />
            </div>
            <p className="mt-3 text-[13.5px] text-ink-3">{oferta.creditos} créditos por compra.</p>
            <Escada precos={oferta.precos} atual={atual} />
          </section>
          <section className="order-first pt-4 sm:order-none sm:pt-0"><Carrossel /></section>
        </div>

        <section id="cenas" className="scroll-mt-28 pt-36">
          <Titulo a="Isso não aconteceu." b="Mas você pode criar." />
          <Aparece><p className="mx-auto mt-6 max-w-2xl text-center text-[20px] leading-relaxed text-ink sm:text-[24px]">Uma foto vira um momento de futebol que só existia na sua cabeça.</p></Aparece>
          <div className="destaque mx-auto mt-8 max-w-5xl">
            <Aparece className="grande cromo relative overflow-hidden rounded-2xl bg-hover ring-1 ring-line">
              <img className="foto" src={src("selfie")} alt="Sua selfie" style={{ width: "55%" }} />
              <motion.div className="metade corte" initial={{ x: "60%" }} whileInView={{ x: 0 }} viewport={{ once: true }} transition={{ duration: 1.1, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}>
                <img className="foto" src={src("estadio")} alt="Você como jogador" style={{ left: "38%", width: "62%" }} />
              </motion.div>
              <span className="risco" />
              <span className="rodape-card text-[22px]">De torcedor a jogador</span>
            </Aparece>
            {cenas.slice(1).map((c, i) => (
              <Aparece key={c.id} delay={0.12 * (i + 1)} whileHover={{ y: -10 }} {...inclina} className="menor cromo relative overflow-hidden rounded-2xl bg-hover ring-1 ring-line">
                <img className="foto zoom" src={src(c.id)} alt={c.nome} />
                <motion.span className="play" animate={{ scale: [1, 1.12, 1] }} transition={{ duration: 1.8, repeat: Infinity }}>▶</motion.span>
                <span className="rodape-card text-[15px]">{c.nome}</span>
              </Aparece>
            ))}
          </div>
          <p className="mt-4 text-center text-[13px] text-ink-3">Demonstrações geradas por IA.</p>
        </section>

        <section id="reacoes" className="mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 text-center sm:px-6">
          <Titulo a="A reação já está pronta." b="É só postar." />
          <p className="mx-auto mt-5 max-w-xl text-[16px] leading-relaxed text-ink-2">Torcedores fictícios, gerados por IA, para a sua página de futebol. Passe o mouse ou toque para assistir.</p>
          <Galeria />
        </section>

        <section className="pt-36">
          <Titulo a="Resultados de quem posta." b="Os seus entram aqui." />
          <div className="mx-auto mt-10 grid max-w-4xl grid-cols-2 gap-3 sm:grid-cols-4">
            {[[534600, "visualizações"], [33200, "curtidas"], [405, "vídeos postados"], [6, "% de engajamento"]].map(([v, l], i) => (
              <Aparece key={l} delay={i * 0.1} className="cromo rounded-2xl bg-card px-2 py-5 text-center ring-1 ring-line">
                <div className="text-[24px] leading-none font-semibold tracking-[-0.03em] sm:text-[34px]"><Numero valor={v} /></div>
                <div className="mt-2 text-[13px] text-ink-3">{l}</div>
              </Aparece>
            ))}
          </div>
        </section>

        <section className="pt-36">
          <h2 className="px-4 text-center text-[38px] leading-[1.04] font-semibold tracking-[-0.035em] text-balance sm:text-[52px]"><Letras texto="E o que os clientes dizem." /></h2>
          <div className="mx-auto mt-10 flex max-w-6xl flex-wrap justify-center gap-3">
            {["casa", "campeao"].map((id, i) => (
              <Aparece key={id} delay={i * 0.12} className="flex w-full max-w-[400px] flex-col rounded-2xl bg-card p-5 ring-1 ring-line">
                <p className="text-[20px] leading-snug font-medium">“Espaço para a fala de um cliente real.”</p>
                <img className="mt-4 w-full rounded-xl object-cover ring-1 ring-line" style={{ aspectRatio: "1" }} src={src(id)} alt="" />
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
          <div className="mx-auto mt-14 grid max-w-4xl grid-cols-3 gap-2 px-4 sm:gap-3 sm:px-6">
            {[["9:16", "formato de Reels e TikTok"], ["1", "foto para começar"], [`${oferta.creditos}`, "créditos por compra"]].map(([v, l], i) => (
              <Aparece key={l} delay={i * 0.1} className="rounded-2xl bg-card px-2 py-5 text-center ring-1 ring-line sm:px-5">
                <div className="num text-[24px] leading-none font-semibold tracking-[-0.03em] sm:text-[34px]">{v}</div>
                <div className="mt-2 text-[12px] leading-snug text-ink-3 sm:text-[13.5px]">{l}</div>
              </Aparece>
            ))}
          </div>
          <Clubes />
        </section>

        <section id="preco" className="mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 sm:px-6">
          <Titulo a="Sem assinatura." b="Compre quando quiser jogar." />
          <ol className="mx-auto mt-12 grid max-w-4xl grid-cols-2 gap-3 sm:[grid-template-columns:repeat(var(--steps),minmax(0,1fr))]" style={{ "--steps": 5 }}>
            {oferta.precos.map((p, i) => (
              <motion.li key={p} initial={{ y: 24 }} whileInView={{ y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.07 }} whileHover={{ y: -4 }} className={`rounded-[22px] px-3 py-5 text-center ${i === oferta.precos.length - 1 ? "max-sm:col-span-2" : ""} ${i === atual ? "cromo bg-card ring-1 ring-brand" : i < atual ? "bg-hover opacity-50" : "bg-hover"}`}>
                <div className={`num text-[30px] leading-none font-semibold tracking-tight ${i < atual ? "line-through" : ""}`}>R${p}</div>
                <div className="mt-2.5 text-[13px] text-ink-2">{oferta.vagas[i] ? `${oferta.vagas[i]} vagas` : "Preço final"}</div>
                <div className={`mt-1 text-[12.5px] ${i === atual ? "text-brand-ink" : "text-ink-3"}`}>{i < atual ? "Esgotado" : i === atual ? (restam ? `restam ${restam}` : "agora") : i === atual + 1 ? "Próximo" : "Depois"}</div>
              </motion.li>
            ))}
          </ol>
          <p className="mx-auto mt-5 max-w-xl text-center text-[14.5px] leading-relaxed text-ink-2">Cada preço tem um número de vagas. Quando acabam, o preço sobe e não volta.</p>
          <Aparece className="mx-auto mt-12 max-w-md">
            <div className="cromo flex flex-col rounded-[28px] bg-card p-7 ring-1 ring-line">
              <span className="text-[15px] font-semibold">{oferta.creditos} créditos</span>
              <div className="mt-2 flex items-baseline gap-x-2"><span className="num text-[48px] leading-[52px] font-semibold tracking-tight">R${preco}</span><span className="text-[14px] text-ink-3">uma vez</span></div>
              <ul className="mt-6 mb-7 space-y-2.5 text-[14.5px]">
                {beneficios.map((t) => <li key={t} className="flex gap-2.5"><span className="text-brand">✓</span>{t}</li>)}
              </ul>
              <Botao className="h-10 px-5 text-[14px] w-full">Liberar acesso por R${preco}</Botao>
            </div>
          </Aparece>
        </section>

        <section className="px-4 pt-36 pb-10 text-center sm:px-6">
          <Titulo a="Seu próximo viral" b="começa no apito." className="mx-auto max-w-2xl text-[40px] leading-[1.05] font-semibold tracking-[-0.03em] sm:text-[60px]" />
          <div className="mt-9 flex justify-center"><Botao>Liberar acesso por R${preco}</Botao></div>
        </section>

        <footer className="mx-auto mt-24 flex max-w-6xl flex-wrap items-center justify-between gap-4 border-t border-line py-8 text-[12.5px] text-ink-3">
          <span>FutSwap</span><span>Conteúdo gerado por IA. Sem vínculo com clubes ou atletas.</span>
        </footer>
        </>)}
      </main>

      {!liberado && <aside className="barra-mobile" aria-label="Comprar"><Botao className="h-12 w-full text-[15px]">Liberar acesso por R${preco}</Botao></aside>}
      <AnimatePresence>{compra && <Compra preco={preco} sessao={compra.sessao} onFechar={fechar} onLiberado={liberar} />}</AnimatePresence>
    </Comprando.Provider>
    </MotionConfig>
  );
}
