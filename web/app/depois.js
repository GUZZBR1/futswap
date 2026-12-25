"use client";
/* eslint-disable @next/next/no-img-element */
// O que aparece quando o vídeo fica pronto: comemoração e as próximas cenas, com a mesma foto e o mesmo time.
import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { catalogo, miniatura, oferta, reais } from "./config";

const cores = ["#16ad66", "#f5d90a", "#ffffff", "#3b9eff"];
export function Confete() {
  return (
    <span className="confete" aria-hidden="true">
      {Array.from({ length: 36 }, (_, i) => (
        <i key={i} style={{ left: `${(i * 37) % 100}%`, background: cores[i % 4], "--x": `${((i * 53) % 160) - 80}px`, animationDelay: `${(i % 9) * 0.09}s`, animationDuration: `${2.2 + (i % 5) * 0.3}s` }} />
      ))}
    </span>
  );
}

// clube que aparece em cada vídeo de public/videos: torcedor não vê a camisa do rival, vê a foto da cena com a sua
const clubeDaDemo = {
  arquibancada: "corinthians", bar: "gremio", camisa: "santos", campeao: "corinthians", casa: "palmeiras", chute: "santos",
  comemoracao: "gremio", contratacao: "saopaulo", drible: "corinthians", estadio: "flamengo", gol: "flamengo", goleiro: "gremio",
  parabens: "santos", "torcida-em-casa": "palmeiras",
};
const temDemo = (cena, time) => cena === "arbitro" || clubeDaDemo[cena] === time;

const porVideo = (preco, n) => `${reais(preco / n)} por vídeo`;
const { avulso, pacote } = oferta;
const opcoes = [
  { id: "pacote", nome: `${pacote.videos} vídeos`, preco: pacote.preco, nota: porVideo(pacote.preco, pacote.videos), selo: `${Math.round((1 - pacote.preco / pacote.videos / avulso.video) * 100)}% menos` },
  { id: "avulso", nome: "Só este", preco: avulso.video, nota: "pagamento único" },
  { id: "passe", nome: `${oferta.creditos} vídeos por mês`, preco: oferta.mensal, nota: `${porVideo(oferta.mensal, oferta.creditos)}, cancele quando quiser` },
];

// feita: cena que a pessoa acabou de ver; aoGerar(cena) usa um crédito; aoComprar(opcao, cena) abre o pagamento
export function ProximaCena({ feita, time, creditos, temFoto, ocupado, aoGerar, aoComprar }) {
  const lista = catalogo.filter((c) => c.id !== feita);
  const trilho = useRef(null);
  const [i, setI] = useState(0);
  const [opcao, setOpcao] = useState("pacote");
  const mexeu = useRef(false);
  const cena = lista[i];

  const vai = (k) => {
    const el = trilho.current;
    const alvo = el?.children[(k + lista.length) % lista.length];
    if (alvo) el.scrollTo({ left: alvo.offsetLeft - (el.clientWidth - alvo.offsetWidth) / 2, behavior: "smooth" });
  };

  // passa sozinho até a pessoa encostar; quem pediu menos movimento não vê isso
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const t = setInterval(() => { if (!mexeu.current && !document.hidden) vai(i + 1); }, 3800);
    return () => clearInterval(t);
  });

  const rolou = (e) => {
    const el = e.currentTarget;
    const meio = el.scrollLeft + el.clientWidth / 2;
    const perto = [...el.children].reduce((m, c, k) => { const d = Math.abs(c.offsetLeft + c.offsetWidth / 2 - meio); return d < m[0] ? [d, k] : m; }, [Infinity, 0])[1];
    if (perto !== i) setI(perto);
  };
  const toca = () => { mexeu.current = true; };
  const escolhida = opcoes.find((o) => o.id === opcao);

  return (
    <motion.section className="proxima" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, delay: 0.9 }}>
      <h2>E agora, qual é o próximo lance?</h2>
      <p>{temFoto ? "A sua foto já está aqui. É só escolher a cena." : "Escolha a cena e viva outra."}</p>
      <div className="proxima-palco">
        <button type="button" className="seta" aria-label="Cena anterior" onClick={() => { toca(); vai(i - 1); }}>‹</button>
        <div ref={trilho} className="proxima-trilho" onScroll={rolou} onPointerDown={toca} onWheel={toca}>
          {lista.map((c, k) => (
            <button key={c.id} type="button" className="proxima-carta" data-meio={k === i} aria-pressed={k === i} aria-label={c.nome} onClick={() => { toca(); vai(k); }}>
              <img className={`foto ${k === i ? "aproxima" : ""}`} src={miniatura(`/cenas/${time}/${c.id}.jpg`)} alt="" loading="lazy" decoding="async" />
              {k === i && temDemo(c.id, time) && <motion.video className="foto" src={`/videos/${c.id}.mp4`} muted loop autoPlay playsInline preload="none" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.9, duration: 0.5 }} />}
              <span className="rodape-card">{c.nome}<small>demonstração</small></span>
            </button>
          ))}
        </div>
        <button type="button" className="seta" aria-label="Próxima cena" onClick={() => { toca(); vai(i + 1); }}>›</button>
      </div>

      {creditos > 0 ? (
        <>
          <button type="button" className="btn-shine grande" disabled={ocupado} onClick={() => aoGerar(cena.id)}>{ocupado ? "Enviando…" : `Gerar: ${cena.nome}`}</button>
          <p className="ajuda">Usa 1 dos seus {creditos} {creditos === 1 ? "crédito" : "créditos"}.</p>
        </>
      ) : (
        <>
          <div className="ofertas" role="radiogroup" aria-label="Como você quer continuar">
            {opcoes.map((o) => (
              <button key={o.id} type="button" role="radio" aria-checked={opcao === o.id} onClick={() => { toca(); setOpcao(o.id); }}>
                {o.selo && <i>{o.selo}</i>}
                <span>{o.nome}</span>
                <b>{reais(o.preco)}{o.id === "passe" && <em>/mês</em>}</b>
                <small>{o.nota}</small>
              </button>
            ))}
          </div>
          <button type="button" className="btn-shine grande" onClick={() => { toca(); aoComprar(opcao, cena.id); }}>
            <AnimatePresence mode="wait" initial={false}>
              <motion.span key={cena.id + opcao} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.15 }}>
                {cena.nome} · {reais(escolhida.preco)}
              </motion.span>
            </AnimatePresence>
          </button>
          <p className="ajuda">{opcao === "passe" ? "Cobrado todo mês até você cancelar." : opcao === "pacote" ? "Pagamento único. Começa por esta cena e sobram 2 para depois." : "Pagamento único, sem mensalidade."}</p>
        </>
      )}
    </motion.section>
  );
}
