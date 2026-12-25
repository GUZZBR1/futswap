"use client";
// O que aparece quando o vídeo fica pronto: comemoração e as próximas cenas, com a mesma foto e o mesmo time.
import { useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { catalogo, oferta, reais } from "./config";
import Roleta from "./roleta";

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
  const roleta = useRef(null);
  const [i, setI] = useState(0);
  const [solta, setSolta] = useState(!useReducedMotion()); // girando sozinha até a pessoa mexer
  const [opcao, setOpcao] = useState("pacote");
  const cena = lista[i];
  const para = () => setSolta(false);
  const anda = (n) => { para(); roleta.current.vai(n); };
  const escolhida = opcoes.find((o) => o.id === opcao);

  return (
    <motion.section className="proxima" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7 }}>
      <h2>E agora, qual é o próximo lance?</h2>
      <p>{temFoto ? "A sua foto já está aqui. É só escolher a cena." : "Escolha a cena e viva outra."}</p>
      <div className="proxima-palco">
        <Roleta controle={roleta} cenas={lista} time={time} frente={i} solta={solta} aoMudar={setI} aoParar={para} temDemo={(c) => temDemo(c, time)} />
      </div>
      <div className="proxima-comandos">
        <button type="button" aria-label="Cena anterior" onClick={() => anda(-1)}>‹</button>
        <button type="button" className="sorteia" onClick={() => { para(); roleta.current.sorteia(); }}>🎲 Sortear a cena</button>
        <button type="button" aria-label="Próxima cena" onClick={() => anda(1)}>›</button>
      </div>

      {/* com a roda girando, o botão primeiro para nela: ninguém paga por uma cena que passou */}
      {creditos > 0 ? (
        <>
          <button type="button" className="btn-shine grande" disabled={ocupado} onClick={() => { if (solta) { para(); roleta.current.para(); } else aoGerar(cena.id); }}>{ocupado ? "Enviando…" : solta ? "Quero esta cena" : `Gerar: ${cena.nome}`}</button>
          <p className="ajuda">Usa 1 dos seus {creditos} {creditos === 1 ? "crédito" : "créditos"}.</p>
        </>
      ) : (
        <>
          <div className="ofertas" role="radiogroup" aria-label="Como você quer continuar">
            {opcoes.map((o) => (
              <button key={o.id} type="button" role="radio" aria-checked={opcao === o.id} onClick={() => setOpcao(o.id)}>
                {o.selo && <i>{o.selo}</i>}
                <span>{o.nome}</span>
                <b>{reais(o.preco)}{o.id === "passe" && <em>/mês</em>}</b>
                <small>{o.nota}</small>
              </button>
            ))}
          </div>
          <button type="button" className="btn-shine grande" onClick={() => { if (solta) { para(); roleta.current.para(); } else aoComprar(opcao, cena.id); }}>
            <AnimatePresence mode="wait" initial={false}>
              <motion.span key={solta ? "solta" : cena.id + opcao} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.15 }}>
                {solta ? "Quero esta cena" : `${cena.nome} · ${reais(escolhida.preco)}`}
              </motion.span>
            </AnimatePresence>
          </button>
          <p className="ajuda">{opcao === "passe" ? "Cobrado todo mês até você cancelar." : opcao === "pacote" ? "Pagamento único. Começa por esta cena e sobram 2 para depois." : "Pagamento único, sem mensalidade."}</p>
        </>
      )}
    </motion.section>
  );
}
