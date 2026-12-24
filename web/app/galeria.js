"use client";
import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { api, arquivo } from "./api-cliente";
import templates from "./templates.json"; // gerado por `python -m harness.library export`

const emocoes = {
  alegria: ["Alegria", "🥳", "#16ad66"], raiva: ["Raiva", "😡", "#e5484d"], desespero: ["Desespero", "😩", "#7c5cff"],
  susto: ["Susto", "😱", "#f5a623"], deboche: ["Deboche", "😏", "#e93d82"], tedio: ["Tédio", "🥱", "#5b7a99"],
};

function Cartao({ clipe, pronto, indice }) {
  const video = useRef(null);
  const [erro, setErro] = useState("");
  const [, emoji, cor] = emocoes[clipe.emotion];
  const toca = () => video.current?.play().catch(() => {});
  const para = () => { const v = video.current; if (v) { v.pause(); v.currentTime = 0; } };

  async function baixar() {
    setErro("");
    try {
      const a = document.createElement("a");
      a.href = await arquivo(`/library/${clipe.id}/video`);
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
        onFocus={toca} onBlur={para} onClick={() => (video.current?.paused ? toca() : para())}>
        {pronto
          ? <video ref={video} src={`/v1/library/${clipe.id}/preview`} poster={`/v1/library/${clipe.id}/poster`} muted loop playsInline preload="none" />
          : <><span className="emoji" aria-hidden="true">{emoji}</span><span className="breve">em breve</span></>}
        <span className="rodape-card">{clipe.title}<small>{clipe.personaName}</small></span>
      </motion.div>
      {pronto && <figcaption><button onClick={baixar}>Baixar sem compressão</button></figcaption>}
      {erro && <figcaption className="erro" role="alert">{erro}</figcaption>}
    </motion.figure>
  );
}

const personagens = [...new Map(templates.map((t) => [t.persona, t.personaName]))];

// limite: amostra na página inicial, sem filtros
export default function Galeria({ limite }) {
  const [pessoa, setPessoa] = useState("");
  const [filtro, setFiltro] = useState(null);
  const [prontos, setProntos] = useState(() => new Set());

  // o catálogo vem junto do site; a API só diz o que já foi publicado
  useEffect(() => {
    api("/library").then((r) => r.json()).then((l) => setProntos(new Set(l.filter((c) => c.ready).map((c) => c.id)))).catch(() => {});
  }, []);

  const lista = templates
    .filter((t) => (!filtro || t.emotion === filtro) && (!pessoa || t.persona === pessoa))
    .sort((a, b) => prontos.has(b.id) - prontos.has(a.id))
    .slice(0, limite);

  return (
    <div>
      {!limite && <div className="filtros" role="group" aria-label="Filtrar reações">
        <select aria-label="Personagem" value={pessoa} onChange={(e) => setPessoa(e.target.value)}>
          <option value="">👥 Todos os personagens</option>
          {personagens.map(([id, nome]) => <option key={id} value={id}>{nome}</option>)}
        </select>
        {[[null, ["Todas", "⚽"]], ...Object.entries(emocoes)].map(([id, [nome, emoji]]) => (
          <button key={nome} aria-pressed={filtro === id} onClick={() => setFiltro(id)}>{emoji} {nome}</button>
        ))}
      </div>}
      <motion.div layout className="galeria">
        <AnimatePresence mode="popLayout">
          {lista.map((c, i) => <Cartao key={c.id} clipe={c} pronto={prontos.has(c.id)} indice={i} />)}
        </AnimatePresence>
      </motion.div>
    </div>
  );
}
