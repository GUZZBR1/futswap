"use client";
/* eslint-disable @next/next/no-img-element */
import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { api, arquivo, leCarteiras, recuperaCompra } from "./api-cliente";
import { capaDe, oferta, reacoes, reais } from "./config";

export const comprarReacao = (id) => `/reacoes/planos?plano=avulso&clipe=${id}`;

// prontos: reações publicadas na API; carteiras: compras deste navegador; pendente: paga, mas ainda sem carteira
export function useReacoes() {
  const [estado, setEstado] = useState({ prontos: [], carteiras: [], pendente: false, lido: false });
  useEffect(() => {
    (async () => {
      const pendente = await recuperaCompra();
      const [lista, carteiras] = await Promise.all([api("/library").then((r) => r.json()).catch(() => []), leCarteiras()]);
      const ids = new Set(lista.filter((c) => c.ready).map((c) => c.id));
      setEstado({ prontos: reacoes.filter((t) => ids.has(t.id)), carteiras, pendente, lido: true });
    })();
  }, []);
  return estado;
}
// a compra que dá direito a baixar esta reação
export const donaDe = (carteiras, id) => carteiras.find((c) => !c.clips || c.clips.includes(id));

const emocoes = {
  alegria: ["Alegria", "🥳", "#16ad66"], raiva: ["Raiva", "😡", "#e5484d"], desespero: ["Desespero", "😩", "#7c5cff"],
  susto: ["Susto", "😱", "#f5a623"], deboche: ["Deboche", "😏", "#e93d82"], tedio: ["Tédio", "🥱", "#5b7a99"],
};

function Cartao({ clipe, pronto, dona, indice }) {
  const video = useRef(null);
  const [aberto, setAberto] = useState(false); // o vídeo só é criado quando a pessoa pede para ver
  const [erro, setErro] = useState("");
  const [, emoji, cor] = emocoes[clipe.emotion];
  const toca = () => setAberto(true);
  const para = () => setAberto(false);
  useEffect(() => { if (aberto) video.current?.play().catch(() => {}); }, [aberto]);

  async function baixar() {
    setErro("");
    try {
      const a = document.createElement("a");
      a.href = await arquivo(`/library/${clipe.id}/video`, null, { "X-Wallet-Token": dona.token });
      a.download = `${clipe.id}.mp4`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    } catch (e) {
      setErro(e.message);
    }
  }

  return (
    <motion.figure layout className="reacao" initial={{ opacity: 0, y: 30, scale: 0.94 }} whileInView={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, scale: 0.9 }} viewport={{ once: true, amount: 0.1 }} transition={{ duration: 0.45, delay: (indice % 6) * 0.05 }}>
      <motion.div className="tela" style={{ "--cor": cor }} whileHover={{ y: -8 }} tabIndex={0}
        onPointerEnter={(e) => e.pointerType === "mouse" && toca()} onPointerLeave={(e) => e.pointerType === "mouse" && para()}
        onFocus={(e) => e.target.matches(":focus-visible") && toca()} onBlur={para} onPointerUp={(e) => e.pointerType !== "mouse" && setAberto(!aberto)}>
        {pronto
          ? <><img className="foto" src={capaDe(clipe.id)} alt="" loading="lazy" decoding="async" />{aberto && <video ref={video} className="foto" src={`/v1/library/${clipe.id}/preview`} muted loop playsInline />}</>
          : <><span className="emoji" aria-hidden="true">{emoji}</span><span className="breve">em breve</span></>}
        <span className="rodape-card">{clipe.title}<small>{clipe.personaName}</small></span>
      </motion.div>
      {pronto && <figcaption>{dona ? <button className="btn-shine" onClick={baixar}>Baixar vídeo</button> : <a className="btn-shine-light" href={comprarReacao(clipe.id)}>Comprar por {reais(oferta.reacoes.avulso)}</a>}</figcaption>}
      {erro && <figcaption className="erro" role="alert">{erro}</figcaption>}
    </motion.figure>
  );
}

const personagens = [...new Map(reacoes.map((t) => [t.persona, t.personaName]))];

// curta: no celular mostra 6 e um botão para o resto
export default function Galeria({ curta }) {
  const [tudo, setTudo] = useState(false);
  const [pessoa, setPessoa] = useState("");
  const [filtro, setFiltro] = useState(null);
  const { prontos, carteiras } = useReacoes();
  // compradas primeiro, depois as prontas
  const peso = (id) => (donaDe(carteiras, id) ? 2 : 0) + prontos.some((p) => p.id === id);

  const lista = reacoes
    .filter((t) => (!filtro || t.emotion === filtro) && (!pessoa || t.persona === pessoa))
    .sort((a, b) => peso(b.id) - peso(a.id));

  const encolhe = Boolean(curta && !tudo && !filtro && !pessoa);

  return (
    <div>
      <div className="filtros" role="group" aria-label="Filtrar reações">
        <select aria-label="Personagem" value={pessoa} onChange={(e) => setPessoa(e.target.value)}>
          <option value="">👥 Todos os personagens</option>
          {personagens.map(([id, nome]) => <option key={id} value={id}>{nome}</option>)}
        </select>
        {[[null, ["Todas", "⚽"]], ...Object.entries(emocoes)].map(([id, [nome, emoji]]) => (
          <button key={nome} aria-pressed={filtro === id} onClick={() => setFiltro(id)}>{emoji} {nome}</button>
        ))}
      </div>
      <motion.div layout className="galeria" data-curta={encolhe}>
        <AnimatePresence mode="popLayout">
          {lista.map((c, i) => <Cartao key={c.id} clipe={c} pronto={prontos.some((p) => p.id === c.id)} dona={donaDe(carteiras, c.id)} indice={i} />)}
        </AnimatePresence>
      </motion.div>
      {encolhe && <button type="button" className="btn-shine-light ver-mais" onClick={() => setTudo(true)}>Ver os {lista.length} vídeos</button>}
    </div>
  );
}
