"use client";
/* eslint-disable @next/next/no-img-element */
import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "motion/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { beneficios, catalogo, clubes, exemploDe, imagemDe, miniatura, oferta, somaDe, reais } from "../config";
import { liberaAcesso } from "../api-cliente";
import Compra from "../compra";
import Logo from "../logo";

const passe = oferta.mensal;
const abas = [
  { id: "passe", nome: "Passe Livre", resumo: `${reais(passe)} por mês`, detalhe: `${oferta.creditos} vídeos` },
  { id: "pacote", nome: `Pacote ${oferta.pacote.videos}`, resumo: reais(oferta.pacote.preco), detalhe: `${oferta.pacote.videos} vídeos, uma vez` },
  { id: "avulso", nome: "Lance Avulso", resumo: `${reais(oferta.avulso.video)} o vídeo`, detalhe: "pague só uma cena" },
];

// passo aberto mostra as opções; passo pronto vira um resumo com "Trocar"
function Passo({ n, titulo, aberto, pronto, img, onAbrir, children }) {
  const ref = useRef(null);
  const antes = useRef(aberto);
  useEffect(() => {
    if (aberto && !antes.current) ref.current.scrollIntoView({ block: "nearest", behavior: "smooth" });
    antes.current = aberto;
  }, [aberto]);
  return (
    <section ref={ref} className="passo" data-aberto={aberto} data-pronto={Boolean(pronto)}>
      {pronto && !aberto ? (
        <button type="button" className="passo-topo" onClick={onAbrir}>
          <i>✓</i><img src={img} alt="" /><b>{pronto}</b><u>Trocar</u>
        </button>
      ) : (
        <h2 className="passo-topo"><i>{n}</i><b>{titulo}</b></h2>
      )}
      {aberto && <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25 }}>{children}</motion.div>}
    </section>
  );
}

export default function Planos() {
  const router = useRouter();
  const [plano, setPlano] = useState("passe");
  const [cena, setCena] = useState("gol");
  const [time, setTime] = useState(null); // null = ainda não escolheu
  const [etapa, setEtapa] = useState(1); // 1 time, 2 cena
  const [marcadas, setMarcadas] = useState([]); // cenas, na ordem em que entraram
  const [compra, setCompra] = useState(null);
  const [exemplo, setExemplo] = useState(false); // a prévia toca a demonstração em vídeo
  const palco = useRef(null);

  const demo = exemploDe(cena);
  const tipo = catalogo.find((c) => c.id === cena);
  const itens = marcadas.map((c) => `${c}:${time}:video`);
  const avulso = plano === "avulso";
  const pacote = plano === "pacote";
  const total = avulso ? somaDe(itens) : pacote ? oferta.pacote.preco : passe;
  const clube = clubes.find(([v]) => v === time)?.[1];
  const vista = time || "flamengo"; // prévia antes de escolher


  // ?plano=avulso&cena=gol abre na aba certa; ?session_id é a volta do Stripe
  useEffect(() => {
    const q = new URLSearchParams(location.search);
    const t = setTimeout(() => {
      // ?time= já vem marcado; com cena e time, a cena entra pronta para pagar
      const t = clubes.find(([v]) => v === q.get("time"))?.[0];
      const c = catalogo.find((x) => x.id === q.get("cena"));
      if (abas.some((a) => a.id === q.get("plano"))) setPlano(q.get("plano"));
      if (t) { setTime(t); setEtapa(2); }
      if (c) setCena(c.id);
      if (c && t) setMarcadas([c.id]);
      if (q.get("session_id")) { history.replaceState(null, "", location.pathname); setCompra({ sessao: q.get("session_id") }); }
    });
    return () => clearTimeout(t);
  }, []);

  // no Passe Livre a prévia passa sozinha por tudo que está incluído
  useEffect(() => {
    if (plano === "avulso" || compra || exemplo) return;
    const t = setInterval(() => setCena((c) => catalogo[(catalogo.findIndex((x) => x.id === c) + 1) % catalogo.length].id), 2600);
    return () => clearInterval(t);
  }, [plano, compra, exemplo]);

  const escolheTime = (v) => { setTime(v); if (avulso) setEtapa(2); };
  const marca = (id) => {
    setCena(id);
    setExemplo(false);
    setMarcadas((m) => (m.includes(id) ? m.filter((x) => x !== id) : [...m, id]));
  };
  const quantas = `${marcadas.length} ${marcadas.length === 1 ? "cena" : "cenas"}`;
  // o botão fixo sempre leva ao próximo passo
  const botao = !avulso ? { texto: clube ? (pacote ? `Pagar ${reais(total)}` : "Assinar agora") : "Escolha o time", ok: clube }
    : !time ? { texto: "Escolha o time" }
    : etapa === 1 ? { texto: "Continuar", ok: true, ir: 2 }
    : !marcadas.length ? { texto: "Escolha uma ou mais cenas" }
    : { texto: `Pagar ${reais(total)}`, ok: true };
  const comprar = () => { localStorage.setItem("futswap-time", time); setCompra(avulso ? { itens } : { time, pacote }); };
  const fechar = useCallback(() => setCompra(null), []);
  // o Next guarda esta página ao sair: sem limpar, o pagamento reabriria na volta
  const liberar = useCallback(() => { liberaAcesso(); setCompra(null); setMarcadas([]); setEtapa(1); router.push("/estudio"); }, [router]);

  const listaTimes = (
    <div className="times" role="radiogroup" aria-label="Time">
      {clubes.map(([v, nome]) => (
        <button key={v} type="button" role="radio" aria-checked={time === v} onClick={() => escolheTime(v)}>
          <img src={`/clubes/${v}.png`} alt="" />{nome}
        </button>
      ))}
    </div>
  );

  return (
    <MotionConfig reducedMotion="user">
      <header className="planos-topo">
        <Link href="/"><Logo /></Link>
        <Link className="planos-voltar btn-shine-light" href="/">← Voltar</Link>
      </header>

      <main className="planos">
        <section ref={palco} className="palco" aria-label="Prévia">
          <AnimatePresence initial={false}>
            <motion.div key={exemplo ? demo.id : `${cena}:${vista}`} className="palco-quadro" initial={{ opacity: 0, scale: 1.04 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.45 }}>
              <img className="palco-fundo" src={exemplo ? `/videos/${demo.id}.jpg` : miniatura(imagemDe(`${cena}:${vista}`))} alt="" />
              {exemplo
                ? <video className="palco-foto" src={`/videos/${demo.id}.mp4`} poster={`/videos/${demo.id}.jpg`} aria-label={`Demonstração: ${demo.nome}`} autoPlay muted loop playsInline />
                : <img className="palco-foto" src={imagemDe(`${cena}:${vista}`)} alt={tipo.nome} />}
            </motion.div>
          </AnimatePresence>
          <div className="palco-legenda">
            <span>{exemplo ? "Demonstração feita com IA" : "Vídeo com você"}</span>
            <strong>{exemplo ? demo.nome : tipo.nome}</strong>
          </div>
          <button type="button" className="palco-exemplo" onClick={() => setExemplo(!exemplo)}>{exemplo ? "Ver a cena" : "▶ Ver demonstração"}</button>
        </section>

        <section className="painel">
          <div className="abas" role="tablist" aria-label="Planos">
            {abas.map((a) => (
              <button key={a.id} type="button" role="tab" aria-selected={plano === a.id} onClick={() => setPlano(a.id)}>
                {plano === a.id && <motion.i layoutId="aba" />}
                <b>{a.nome}</b>
                <small>{a.resumo}</small>
                <small>{a.detalhe}</small>
              </button>
            ))}
          </div>

          {!avulso && (
            <div className="bloco">
              <h1>{pacote ? `Pacote de ${oferta.pacote.videos} vídeos` : "Passe Livre mensal"}</h1>
              <p className="preco"><b>{reais(total)}</b> {pacote ? "uma vez" : "por mês"}</p>
              <p className="ajuda">{pacote ? `${reais(total / oferta.pacote.videos)} por vídeo, sem mensalidade.` : `Assinatura: ${oferta.creditos} vídeos por mês com o seu time.`}</p>
            </div>
          )}

          {!avulso && <h2 className="passo-topo solto"><b>Escolha o seu time</b></h2>}
          {!avulso && listaTimes}
          {!avulso && <div className="bloco incluso"><ul>{[pacote ? `${oferta.pacote.videos} vídeos, você escolhe as cenas` : beneficios[0], ...beneficios.slice(1)].map((b) => <li key={b}>{b}</li>)}</ul></div>}

          {avulso && (
            <>
              <Passo n={1} titulo="Qual é o seu time?" aberto={etapa === 1} pronto={clube} img={`/clubes/${vista}.png`} onAbrir={() => setEtapa(1)}>
                {listaTimes}
              </Passo>

              <Passo n={2} titulo="Quais cenas você quer viver?" aberto={etapa === 2} pronto={marcadas.length > 0 && (marcadas.length === 1 ? catalogo.find((c) => c.id === marcadas[0]).nome : quantas)} img={miniatura(imagemDe(`${marcadas[0] || cena}:${vista}`))} onAbrir={() => setEtapa(2)}>
                <p className="ajuda">Marque quantas quiser.</p>
                <div className="tipos">
                  {catalogo.map((c) => (
                    <button key={c.id} type="button" role="checkbox" aria-checked={marcadas.includes(c.id)} className="tipo" onClick={() => marca(c.id)}>
                      <img src={miniatura(imagemDe(`${c.id}:${vista}`))} alt="" loading="lazy" />
                      <i aria-hidden="true" />
                      <span>{c.nome}</span>
                    </button>
                  ))}
                </div>
              </Passo>

              {total > passe && itens.length <= oferta.creditos && time && (
                <button type="button" className="subir cromo" onClick={() => setPlano("passe")}>
                  Sai mais barato: o <b>Passe Livre</b> custa {reais(passe)} por mês e dá {oferta.creditos} vídeos com o {clube}.
                </button>
              )}
            </>
          )}

          <div className="fecha-compra">
            <div>
              <small>{!avulso ? `${pacote ? "Pacote" : "Passe Livre"}${clube ? ` · ${clube}` : ""}` : quantas}</small>
              <b>{reais(total)}{plano === "passe" && <i>/mês</i>}</b>
            </div>
            <button type="button" className="btn-shine" disabled={!botao.ok} onClick={() => (botao.ir ? setEtapa(botao.ir) : comprar())}>{botao.texto}</button>
          </div>
          <p className="garantias">{plano !== "passe" ? "Pagamento único, sem mensalidade." : "Cobrança mensal. Cancele quando quiser."} Seu cartão não passa pelo nosso servidor.</p>
        </section>
      </main>

      <AnimatePresence>{compra && <Compra preco={passe} itens={compra.itens} pacote={compra.pacote} time={compra.time} sessao={compra.sessao} onFechar={fechar} onLiberado={liberar} />}</AnimatePresence>
    </MotionConfig>
  );
}
