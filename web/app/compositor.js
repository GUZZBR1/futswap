"use client";
/* eslint-disable @next/next/no-img-element */
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { AnimatePresence, motion } from "motion/react";

// "chaves" são os começos de palavra que puxam cada modelo
const modelos = [
  { id: "camisa", nome: "Você com a camisa do seu time", tipo: "foto", chaves: ["camisa", "uniforme", "manto", "vest"] },
  { id: "estadio", nome: "De torcedor a jogador", tipo: "vídeo", chaves: ["gol", "jog", "campo", "estadio", "partida", "chut", "golac", "entrada"] },
  { id: "casa", nome: "Ídolo na sua casa", tipo: "vídeo", chaves: ["casa", "churras", "visita", "idolo", "neymar", "amigo", "sala", "familia"] },
  { id: "contratacao", nome: "Anúncio de contratação", tipo: "foto", chaves: ["contrat", "anunc", "reforc", "apresenta", "mercado", "assin"] },
  { id: "campeao", nome: "Campeão por um dia", tipo: "vídeo", chaves: ["campe", "taca", "titulo", "final", "trofeu", "medalha", "levant"] },
];
const clubes = { flamengo: "flamengo", corinthians: "corinthians", palmeiras: "palmeiras", "sao paulo": "saopaulo", santos: "santos", gremio: "gremio" };
const ideias = ["Levantando a taça na final", "Meu ídolo no churrasco lá em casa", "Anunciado como reforço do Santos"];
const limpa = (t) => t.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

const semAssinatura = () => () => {};
const temVoz = () => !!(window.SpeechRecognition || window.webkitSpeechRecognition);

export default function Compositor({ onSair }) {
  const [texto, setTexto] = useState("");
  const [escolha, setEscolha] = useState(null);
  const [foto, setFoto] = useState(null);
  const [ouvindo, setOuvindo] = useState(false);
  const [fase, setFase] = useState("editando");
  const mic = useRef(null);
  const voz = useSyncExternalStore(semAssinatura, temVoz, () => false);

  const t = limpa(texto);
  const palavras = t.split(/\W+/);
  const ordenados = modelos
    .map((m) => ({ ...m, pontos: m.chaves.filter((c) => palavras.some((p) => p.startsWith(c))).length }))
    .sort((a, b) => b.pontos - a.pontos);
  const atual = ordenados.find((m) => m.id === escolha) || ordenados[0];
  const clube = Object.entries(clubes).find(([nome]) => t.includes(nome))?.[1];

  useEffect(() => () => mic.current?.abort(), []);
  useEffect(() => () => { if (foto) URL.revokeObjectURL(foto); }, [foto]);
  useEffect(() => {
    if (fase !== "gerando") return;
    const id = setTimeout(() => setFase("pronto"), 2600);
    return () => clearTimeout(id);
  }, [fase]);

  function escreve(v) { setTexto(v); setEscolha(null); setFase("editando"); }

  function ditar() {
    if (ouvindo) return mic.current?.stop();
    const Voz = window.SpeechRecognition || window.webkitSpeechRecognition;
    const r = new Voz();
    const antes = texto ? `${texto.trim()} ` : "";
    r.lang = "pt-BR";
    r.interimResults = true;
    r.onresult = (e) => escreve(antes + [...e.results].map((x) => x[0].transcript).join(""));
    r.onend = () => setOuvindo(false);
    r.onerror = () => setOuvindo(false);
    mic.current = r;
    r.start();
    setOuvindo(true);
  }

  return (
    <motion.section className="estudio" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8 }}>
      <p className="selo">✓ Passe Livre ativo</p>
      <h1>O que você quer viver?<span>Escreva ou fale. A cena se monta sozinha.</span></h1>

      <div className={`compositor ${ouvindo ? "ouvindo" : ""}`}>
        <textarea value={texto} onChange={(e) => escreve(e.target.value)} maxLength={200} rows={3} aria-label="Descreva a cena" placeholder="Ex.: eu levantando a taça na final…" />
        <div className="acoes">
          <label className="redondo" title="Sua foto">
            {foto ? <img src={foto} alt="Sua foto" /> : "＋"}
            <input type="file" accept="image/jpeg,image/png,image/webp" aria-label="Enviar sua foto" onChange={(e) => e.target.files[0] && setFoto(URL.createObjectURL(e.target.files[0]))} />
          </label>
          {voz && <button className={`redondo ${ouvindo ? "ativo" : ""}`} onClick={ditar} aria-pressed={ouvindo} aria-label="Falar">🎤</button>}
          <AnimatePresence>{clube && <motion.img className="escudo" src={`/clubes/${clube}.png`} alt={clube} initial={{ scale: 0 }} animate={{ scale: 1 }} exit={{ scale: 0 }} />}</AnimatePresence>
          <button className="btn-shine gerar" disabled={!texto.trim() || fase === "gerando"} onClick={() => setFase("gerando")}>{fase === "gerando" ? "Gerando…" : "Criar"}</button>
        </div>
      </div>

      <div className="ideias">{ideias.map((i) => <button key={i} className="btn-shine-light" onClick={() => escreve(i)}>{i}</button>)}</div>

      <p className="rotulo" aria-live="polite">{atual.pontos || escolha ? `Modelo escolhido: ${atual.nome}` : "Modelos disponíveis"}</p>
      <div className="modelos">
        {ordenados.map((m) => (
          <motion.button layout key={m.id} onClick={() => { setEscolha(m.id); setFase("editando"); }} aria-pressed={atual.id === m.id}
            className={`modelo cromo ${atual.id === m.id ? "sel" : ""}`} animate={{ opacity: !t.trim() || m.pontos || atual.id === m.id ? 1 : 0.4 }} transition={{ type: "spring", damping: 28, stiffness: 240 }}>
            <img className="foto zoom" src={`/cenas/flamengo/${m.id}.jpg`} alt="" />
            <span className="rodape-card">{m.nome}<small>{m.tipo}</small></span>
          </motion.button>
        ))}
      </div>

      <AnimatePresence>
        {fase !== "editando" && (
          <motion.div className="resultado cromo" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }}>
            <motion.img src={`/cenas/${clube || "flamengo"}/${atual.id}.jpg`} alt="Prévia" animate={{ filter: fase === "gerando" ? "blur(22px)" : "blur(0px)" }} transition={{ duration: 0.8 }} />
            <p>{fase === "gerando" ? "Montando a cena…" : "Prévia de demonstração: a geração com IA ainda não está ligada."}</p>
          </motion.div>
        )}
      </AnimatePresence>

      <button className="sair" onClick={onSair}>Voltar para a página de venda (protótipo)</button>
    </motion.section>
  );
}
