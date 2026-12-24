"use client";
/* eslint-disable @next/next/no-img-element */
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { AnimatePresence, MotionConfig, motion } from "motion/react";
import { capaDe, catalogo, cenas, clubes, miniatura, oferta, reais } from "./config";
import Compositor from "./compositor";
import Perguntas from "./perguntas";
import { Aparece, Botao, Carrossel, Clipe, Depoimentos, Frases, Manchete, Numero, Online, Roda, Rodape, Secundario, Titulo, Topo, inclina, usePassou, useRolagemSuave } from "./pecas";

// anel no hover: [filete de dentro, anel de fora]
const cores = { flamengo: ["#000", "#e30613"], corinthians: ["#000", "#fff"], palmeiras: ["#fff", "#006437"], saopaulo: ["#000", "#fe0000"], santos: ["#000", "#fff"], gremio: ["#000", "#0d80bf"] };
const perguntas = ["E se o Neymar aparecesse na sua casa?", "E se você marcasse o gol do título?", "E se o seu clube anunciasse você?", "E se você levantasse a taça?"];
const CRIAR = "/planos?plano=avulso";
const chamada = `Criar minha cena · a partir de ${reais(oferta.avulso.foto)}`;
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

// alterna cena e time (7 e 5 não têm divisor comum, então a dupla não se repete); o Grêmio entra quando as imagens dele ficarem prontas
const mostruario = Array.from({ length: 20 }, (_, i) => `${clubes[i % 5][0]}/${catalogo[i % 7].id}`);
// leva ao pagamento com a cena e o time já marcados
const comprarCena = (cena, time = "flamengo", formato = "foto") => `/planos?plano=avulso&cena=${cena}&time=${time}&formato=${formato}`;
const vitrine = mostruario.map((id) => ({ href: comprarCena(...id.split("/").reverse()), img: miniatura(src(id)) }));

const frases = {
  flamengo: "O manto rubro-negro em você, do jeito que a Nação gosta.",
  corinthians: "Vista a camisa da Fiel e entre no jogo.",
  palmeiras: "O verde do Verdão, sob os refletores.",
  saopaulo: "As três cores no peito, direto do Tricolor.",
  santos: "O branco do Peixe, o mesmo que fez história.",
  gremio: "Azul, preto e branco: imortal como você.",
};

const camisas = [...clubes, ...clubes, ...clubes].map(([v, nome]) => ({
  href: comprarCena("camisa", v), img: miniatura(src(`${v}/camisa`)), alt: `Você com a camisa do ${nome}`,
  legenda: <><img src={`/clubes/${v}.png`} alt="" /><b>{nome}</b><small>{frases[v]}</small></>,
}));

function Comparador() {
  const [i, setI] = useState(0);
  const lado = (img, selo, legenda, borda) => (
    <figure>
      <div className={`cromo relative aspect-[9/16] overflow-hidden rounded-[22px] bg-hover ring-1 sm:rounded-[28px] ${borda}`}>
        <AnimatePresence initial={false}>
          <motion.img key={img} loading="lazy" className="foto" src={miniatura(src(img))} alt={selo} initial={{ opacity: 0, scale: 1.12 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.5 }} />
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
              <img className="foto" loading="lazy" src={miniatura(src(`${clubes[i][0]}/${c.id}`))} alt={`${c.nome}, camisa do ${clubes[i][1]}`} />
              <span className="rodape-card text-[14px]">{c.nome}</span>
            </motion.a>
          ))}
        </motion.div>
      </div>
    </div>
  );
}

// celular: os clubes passam com o dedo, em volta sem fim, e o do meio é o escolhido
const N = clubes.length;
const giros = [...clubes, ...clubes, ...clubes];
const passoDe = (trilho) => trilho.children[1].offsetLeft - trilho.children[0].offsetLeft;
function GiraClubes() {
  const trilho = useRef(null);
  const [i, setI] = useState(N); // posição nas três voltas; começa na do meio
  const [cena, setCena] = useState(cenas[0].id);
  const [time, nome] = giros[i];
  const mao = useRef(null); // arrasto com o mouse: { x, inicio, andou }
  const arrastou = useRef(false); // o clique que fecha um arrasto não escolhe carta
  const vai = (k) => trilho.current.scrollTo({ left: k * passoDe(trilho.current), behavior: "smooth" });
  const solta = () => {
    const m = mao.current;
    if (!m) return;
    const el = trilho.current;
    const passo = passoDe(el);
    const d = el.scrollLeft - m.inicio;
    mao.current = null;
    // um puxão curto já troca de clube
    arrastou.current = m.andou > 8;
    if (arrastou.current) vai(Math.round(m.inicio / passo) + (Math.abs(d) < passo / 2 ? Math.sign(d) : Math.round(d / passo)));
  };

  useEffect(() => {
    const el = trilho.current;
    let fim;
    // parou numa volta de fora: pula para o mesmo clube na do meio, sem ninguém notar
    const assenta = () => {
      if (!el.clientWidth || mao.current) return;
      const k = Math.round(el.scrollLeft / passoDe(el));
      const meio = N + (k % N);
      if (k !== meio) el.scrollTo({ left: meio * passoDe(el), behavior: "instant" });
      el.style.scrollSnapType = "";
      setI(meio);
    };
    const rolou = () => {
      if (!el.clientWidth) return;
      setI(Math.min(giros.length - 1, Math.max(0, Math.round(el.scrollLeft / passoDe(el)))));
      clearTimeout(fim);
      fim = setTimeout(assenta, 140);
    };
    if (el.clientWidth) el.scrollTo({ left: N * passoDe(el), behavior: "instant" });
    el.addEventListener("scroll", rolou, { passive: true });
    return () => { clearTimeout(fim); el.removeEventListener("scroll", rolou); };
  }, []);

  return (
    <div className="gira">
      <div ref={trilho} className="gira-trilho" role="group" aria-label="Passe para o lado e escolha o clube"
        onPointerDown={(e) => { if (e.pointerType === "mouse") mao.current = { x: e.clientX, inicio: trilho.current.scrollLeft, andou: 0 }; }}
        onPointerMove={(e) => {
          const m = mao.current;
          if (!m) return;
          m.andou = Math.max(m.andou, Math.abs(e.clientX - m.x));
          trilho.current.style.scrollSnapType = "none";
          trilho.current.scrollLeft = m.inicio - (e.clientX - m.x);
        }}
        onPointerUp={solta} onPointerLeave={solta}
        onClickCapture={(e) => { if (arrastou.current) e.stopPropagation(); arrastou.current = false; }}>
        {giros.map(([v, n], k) => (
          <button key={k} type="button" className="gira-carta" data-meio={k === i} onClick={() => vai(k)} aria-label={n} aria-hidden={k < N || k >= 2 * N || undefined} tabIndex={k < N || k >= 2 * N ? -1 : undefined}>
            <img className="foto" src={miniatura(src(`${v}/${cena}`))} alt="" loading="lazy" decoding="async" draggable={false} />
            <span className="rodape-card"><img src={`/clubes/${v}.png`} alt="" />{n}</span>
          </button>
        ))}
      </div>
      <div className="gira-escudos" role="radiogroup" aria-label="Clube">
        {clubes.map(([v, n], k) => (
          <button key={v} type="button" role="radio" aria-checked={time === v} aria-label={n} onClick={() => vai(N + k)}><img src={`/clubes/${v}.png`} alt="" /></button>
        ))}
      </div>
      <div className="gira-cenas" role="radiogroup" aria-label="Cena">
        {cenas.map((c) => <button key={c.id} type="button" role="radio" aria-checked={cena === c.id} onClick={() => setCena(c.id)}>{c.tipo}</button>)}
      </div>
      <a data-compra="" className="btn-shine gira-botao" href={comprarCena(cena, time)}>Criar com o {nome}</a>
    </div>
  );
}

export default function Home() {
  const liberado = useSyncExternalStore(assina, () => localStorage.getItem(CHAVE) === "1", () => false);
  useRolagemSuave();
  const passou = usePassou(CRIAR, liberado);

  return (
    <MotionConfig reducedMotion="user">
      <Topo atual="/" liberado={liberado} acao="Quero o FutSwap" planos="/planos" />

      <main className="mx-auto max-w-[1400px] px-4 pt-[calc(92px+var(--sale-h))] pb-24 sm:px-6">
        {liberado ? <Compositor onSair={() => guardaAcesso(false)} /> : (<>
        <div className="capa">
          <Carrossel itens={vitrine} />
          <section className="capa-texto">
            <Manchete linhas={["Crie os vídeos de futebol", "que você jamais conseguiria gravar."]} />
            <div className="mx-auto mt-6 max-w-2xl text-[18px] leading-relaxed text-ink-2">
              <Frases lista={perguntas} />
              <p className="mt-2">Envie uma foto e a IA coloca você dentro do jogo. Assine o seu time ou pague só a cena que quiser.</p>
            </div>

            <div className="mt-5 flex justify-center">
              <div className="group inline-flex flex-wrap items-center justify-center gap-3 text-[13.5px] leading-snug text-ink-3">
                <span className="flex shrink-0">
                  {clubes.map(([id, nome], i) => <a key={id} href={`/planos?plano=avulso&time=${id}`} title={nome} className={`time relative block size-8 rounded-[9px] ${i ? "-ml-3 group-hover:ml-1.5" : ""}`} style={{ zIndex: 6 - i, background: "#fff", padding: 3, "--c1": cores[id][0], "--c2": cores[id][1] }}><img className="size-full object-contain" width="32" height="32" alt={nome} src={`/clubes/${id}.png`} /></a>)}
                </span>
                <span>Seu jogador. Seu time. Sua imaginação.</span>
              </div>
            </div>

            <div className="mt-9 flex justify-center">
              <div className="flex w-full max-w-[360px] flex-col gap-3 sm:inline-flex sm:w-auto sm:max-w-none">
                <div className="flex flex-col gap-3 sm:flex-row sm:justify-center">
                  <Botao href={CRIAR}>{chamada}</Botao>
                  <Secundario href="#viral">Ver a transformação</Secundario>
                </div>
                <Secundario href="#cenas" className="w-full so-grande">Ver exemplos →</Secundario>
                <a className="link-avulso" href="/planos">Ou assine: {oferta.creditos} fotos ou vídeos por {reais(oferta.mensal)}/mês</a>
              </div>
            </div>

            <div className="mt-6 flex flex-col items-center gap-2">
              <div className="num text-[14px] text-ink-2"><span className="font-semibold text-ink"><Numero valor={oferta.vendidos} /></span> vendidos até agora</div>
              <Online />
            </div>
          </section>
        </div>

        <a className="chama-reacoes" href="/reacoes">
          <span className="chama-fotos" aria-hidden="true">{["tonho-gol", "bia-var", "juca-campeao"].map((id) => <img key={id} src={capaDe(id)} alt="" onError={(e) => { e.currentTarget.hidden = true; }} />)}</span>
          <span><b>Reações prontas por {reais(oferta.reacoes.avulso)}</b><small>Vídeos de torcedor para baixar e postar</small></span>
          <i aria-hidden="true">→</i>
        </a>

        <section id="cenas" className="scroll-mt-28 pt-36">
          <Titulo a="Isso não aconteceu." b="Mas você pode criar." />
          <Aparece><p className="mx-auto mt-6 max-w-2xl text-center text-[20px] leading-relaxed text-ink sm:text-[24px]">Uma foto vira um momento de futebol que só existia na sua cabeça.</p></Aparece>
          <div className="destaque mx-auto mt-8 max-w-5xl">
            <Aparece className="grande cromo relative overflow-hidden rounded-2xl bg-hover ring-1 ring-line">
              <img className="foto" src={miniatura(src("selfie"))} loading="lazy" alt="Sua selfie" style={{ width: "55%" }} />
              <motion.div className="metade corte" initial={{ x: "60%" }} whileInView={{ x: 0 }} viewport={{ once: true }} transition={{ duration: 1.1, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}>
                <Clipe video="/videos/estadio.mp4" capa={miniatura(src("flamengo/estadio"))} nome="Você como jogador" style={{ left: "38%", width: "62%" }} />
              </motion.div>
              <span className="risco" />
              <span className="rodape-card text-[22px]">De torcedor a jogador</span>
              <a className="toque" href={comprarCena("estadio", "flamengo", "video")} aria-label="Comprar De torcedor a jogador" />
            </Aparece>
            {cenas.slice(1).map((c, i) => (
              <Aparece key={c.id} delay={0.12 * (i + 1)} whileHover={{ y: -10 }} {...inclina} className="menor cromo relative overflow-hidden rounded-2xl bg-hover ring-1 ring-line">
                <Clipe video={`/videos/${c.id}.mp4`} capa={miniatura(src(`flamengo/${c.id}`))} nome={c.nome} />
                <span className="rodape-card text-[15px]">{c.nome}</span>
                <a className="toque" href={comprarCena(c.id, "flamengo", "video")} aria-label={`Comprar ${c.nome}`} />
              </Aparece>
            ))}
          </div>
          <p className="mt-4 text-center text-[13px] text-ink-3">Demonstrações geradas por IA.</p>
        </section>

        <section id="camisas" className="pt-36">
          <div className="px-4"><Titulo a="Você com a camisa oficial" b="do seu time." /></div>
          <Roda cartas={camisas} unicas={clubes.length} />
        </section>

        <Depoimentos fotos={["flamengo/casa", "flamengo/campeao"].map((id) => miniatura(src(id)))} />

        <section id="viral" className="so-grande mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 sm:px-6">
          <Titulo a="Era só uma selfie." b="Agora é um lance de craque." />
          <p className="mx-auto mt-5 max-w-xl text-center text-[16px] leading-relaxed text-ink-2">Toque numa cena. À esquerda a foto enviada, à direita o resultado.</p>
          <Comparador />
        </section>

        <section className="pt-36">
          <Titulo a="Seu clube, sua cena." b="Pronta para postar." />
          <div className="so-grande"><Clubes /></div>
          <GiraClubes />
        </section>

        <section id="preco" className="mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 sm:px-6">
          <Titulo a="Escolha sua jogada." b="Todo mês ou lance a lance." />
          <div className="escolha" data-compra="">
            <a className="escolha-cartao destaque-passe" href="/planos">
              <small>Passe Livre</small>
              <b>{reais(oferta.mensal)}<i> por mês</i></b>
              <p>Assinatura: {oferta.creditos} fotos ou vídeos por mês com o seu time. Cancele quando quiser.</p>
              <span className="btn-shine">Ver o Passe Livre</span>
            </a>
            <a className="escolha-cartao" href="/planos?plano=avulso">
              <small>Lance Avulso</small>
              <b>{reais(oferta.avulso.foto)}<i> a foto</i></b>
              <p>Pague só uma cena, sem mensalidade. Escolha o time e a cena.</p>
              <span className="btn-shine-light">Escolher cenas</span>
            </a>
          </div>
        </section>

        <Perguntas />

        <section className="so-grande px-4 pt-36 pb-10 text-center sm:px-6">
          <Titulo a="Seu próximo viral" b="começa no apito." className="mx-auto max-w-2xl text-[40px] leading-[1.05] font-semibold tracking-[-0.03em] sm:text-[60px]" />
          <div className="mt-9 flex justify-center"><Botao href={CRIAR}>{chamada}</Botao></div>
        </section>

        <Rodape frase="Uma foto sua, o seu time e um lance de craque." links={[["#cenas", "Exemplos"], ["/reacoes", "Reações prontas"], ["/planos", "Passe Livre"], ["/planos?plano=avulso", "Lance Avulso"]]} />
        </>)}
      </main>

      {!liberado && passou && <aside className="barra-mobile" aria-label="Comprar"><Botao href={CRIAR} className="h-12 w-full text-[15px]">{chamada}</Botao></aside>}
    </MotionConfig>
  );
}
