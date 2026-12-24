"use client";
/* eslint-disable @next/next/no-img-element */
import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "motion/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { beneficios, catalogo, clubes, exemploDe, formatos, imagemDe, miniatura, oferta, somaDe, reais } from "../config";
import Compra from "../compra";
import Logo from "../logo";

const passe = oferta.mensal;
const abas = [
  { id: "passe", nome: "Passe Livre", resumo: `${reais(passe)} por mês`, detalhe: `${oferta.creditos} fotos ou vídeos` },
  { id: "avulso", nome: "Lance Avulso", resumo: `a partir de ${reais(oferta.avulso.foto)}`, detalhe: "pague só uma cena" },
];

// o que dá para levar de cada cena
const opcoes = [["Foto", ["foto"]], ["Vídeo", ["video"]], ["Os dois", ["foto", "video"]]];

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
  const [etapa, setEtapa] = useState(1); // 1 time, 2 cena, 3 foto ou vídeo
  const [escolhas, setEscolhas] = useState({}); // cena -> formatos marcados, na ordem em que entrou
  const [compra, setCompra] = useState(null);
  const [exemplo, setExemplo] = useState(false); // a prévia toca a demonstração em vídeo
  const palco = useRef(null);

  const demo = exemploDe(cena);
  const tipo = catalogo.find((c) => c.id === cena);
  const marcadas = Object.keys(escolhas);
  const itens = marcadas.flatMap((c) => formatos.filter(([f]) => escolhas[c].includes(f)).map(([f]) => `${c}:${time}:${f}`));
  const completo = marcadas.length > 0 && marcadas.every((c) => escolhas[c].length);
  const avulso = plano === "avulso";
  const total = avulso ? somaDe(itens) : passe;
  const clube = clubes.find(([v]) => v === time)?.[1];
  const vista = time || "flamengo"; // prévia antes de escolher


  // ?plano=avulso&cena=gol abre na aba certa; ?session_id é a volta do Stripe
  useEffect(() => {
    const q = new URLSearchParams(location.search);
    const t = setTimeout(() => {
      // ?time= já vem marcado; com cena e time, a cena entra pronta para pagar
      const t = clubes.find(([v]) => v === q.get("time"))?.[0];
      const c = catalogo.find((x) => x.id === q.get("cena"));
      if (q.get("plano") === "avulso") setPlano("avulso");
      if (t) { setTime(t); setEtapa(c ? 3 : 2); }
      const f = q.get("formato") === "video" ? "video" : "foto";
      if (c) setCena(c.id);
      if (c && t) setEscolhas({ [c.id]: [f] });
      if (q.get("session_id")) { history.replaceState(null, "", location.pathname); setCompra({ sessao: q.get("session_id") }); }
    });
    return () => clearTimeout(t);
  }, []);

  // no Passe Livre a prévia passa sozinha por tudo que está incluído
  useEffect(() => {
    if (plano !== "passe" || compra || exemplo) return;
    const t = setInterval(() => setCena((c) => catalogo[(catalogo.findIndex((x) => x.id === c) + 1) % catalogo.length].id), 2600);
    return () => clearInterval(t);
  }, [plano, compra, exemplo]);

  const escolheTime = (v) => { setTime(v); if (avulso) setEtapa(completo ? 3 : 2); };
  const tira = (id) => {
    if (marcadas.length === 1) setEtapa(2);
    setEscolhas((e) => Object.fromEntries(Object.entries(e).filter(([c]) => c !== id)));
  };
  // a cena entra como foto; o passo 3 troca por vídeo ou leva os dois
  const marca = (id) => {
    setCena(id);
    setExemplo(false);
    if (escolhas[id]) tira(id); else setEscolhas((e) => ({ ...e, [id]: ["foto"] }));
  };
  const leva = (id, f) => { setCena(id); setExemplo(f.includes("video")); setEscolhas((e) => ({ ...e, [id]: f })); };
  const veExemplo = (id) => { setCena(id); setExemplo(true); palco.current.scrollIntoView({ block: "center", behavior: "smooth" }); };
  const quantas = `${marcadas.length} ${marcadas.length === 1 ? "cena" : "cenas"}`;
  // o botão fixo sempre leva ao próximo passo
  const botao = !avulso ? { texto: clube ? "Assinar agora" : "Escolha o time", ok: clube }
    : !time ? { texto: "Escolha o time" }
    : etapa === 1 ? { texto: "Continuar", ok: true, ir: 2 }
    : !marcadas.length ? { texto: "Escolha uma ou mais cenas" }
    : etapa === 2 ? { texto: "Continuar", ok: true, ir: 3 }
    : completo ? { texto: `Pagar ${reais(total)}`, ok: true } : { texto: "Escolha foto ou vídeo" };
  const comprar = () => setCompra(avulso ? { itens } : { time });
  const fechar = useCallback(() => setCompra(null), []);
  // o Next guarda esta página ao sair: sem limpar, o pagamento reabriria na volta
  const liberar = useCallback(() => { localStorage.setItem("futswap-acesso", "1"); setCompra(null); setEscolhas({}); setEtapa(1); router.push("/"); }, [router]);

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
              <img className="palco-fundo" src={miniatura(imagemDe(exemplo ? `${demo.id}:flamengo` : `${cena}:${vista}`))} alt="" />
              {exemplo
                ? <video className="palco-foto" src={`/videos/${demo.id}.mp4`} poster={miniatura(imagemDe(`${demo.id}:flamengo`))} aria-label={`Demonstração: ${demo.nome}`} autoPlay muted loop playsInline />
                : <img className="palco-foto" src={imagemDe(`${cena}:${vista}`)} alt={tipo.nome} />}
            </motion.div>
          </AnimatePresence>
          <div className="palco-legenda">
            <span>{exemplo ? "Demonstração feita com IA" : avulso ? "Foto ou vídeo" : "Foto e vídeo"}</span>
            <strong>{exemplo ? demo.nome : tipo.nome}</strong>
          </div>
          <button type="button" className="palco-exemplo" onClick={() => setExemplo(!exemplo)}>{exemplo ? "Ver em foto" : "▶ Ver em vídeo"}</button>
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
              <h1>Passe Livre mensal</h1>
              <p className="preco"><b>{reais(passe)}</b> por mês</p>
              <p className="ajuda">Assinatura: {oferta.creditos} fotos ou vídeos por mês com o seu time.</p>
            </div>
          )}

          {!avulso && <h2 className="passo-topo solto"><b>Escolha o seu time</b></h2>}
          {!avulso && listaTimes}
          {!avulso && <div className="bloco incluso"><ul>{beneficios.map((b) => <li key={b}>{b}</li>)}</ul></div>}

          {avulso && (
            <>
              <Passo n={1} titulo="Qual é o seu time?" aberto={etapa === 1} pronto={clube} img={`/clubes/${vista}.png`} onAbrir={() => setEtapa(1)}>
                {listaTimes}
              </Passo>

              <Passo n={2} titulo="Quais cenas você quer viver?" aberto={etapa === 2} pronto={marcadas.length > 0 && (marcadas.length === 1 ? catalogo.find((c) => c.id === marcadas[0]).nome : quantas)} img={miniatura(imagemDe(`${marcadas[0] || cena}:${vista}`))} onAbrir={() => setEtapa(2)}>
                <p className="ajuda">Marque quantas quiser.</p>
                <div className="tipos">
                  {catalogo.map((c) => (
                    <button key={c.id} type="button" role="checkbox" aria-checked={Boolean(escolhas[c.id])} className="tipo" onClick={() => marca(c.id)}>
                      <img src={miniatura(imagemDe(`${c.id}:${vista}`))} alt="" loading="lazy" />
                      <i aria-hidden="true" />
                      <span>{c.nome}</span>
                    </button>
                  ))}
                </div>
              </Passo>

              <Passo n={3} titulo="Foto ou vídeo?" aberto={etapa === 3}>
                <p className="ajuda">Escolha o que levar de cada cena.</p>
                <ul className="pedido">
                  {marcadas.map((id) => {
                    const nome = catalogo.find((c) => c.id === id).nome;
                    return (
                      <li key={id}>
                        <img src={miniatura(imagemDe(`${id}:${vista}`))} alt="" />
                        <div>
                          <p><b>{nome}</b><button type="button" className="tirar" aria-label={`Tirar ${nome}`} onClick={() => tira(id)}>✕</button></p>
                          <div className="opcoes" role="radiogroup" aria-label={nome}>
                            {opcoes.map(([n, f]) => (
                              <button key={n} type="button" role="radio" aria-checked={escolhas[id].join() === f.join()} onClick={() => leva(id, f)}>
                                <span>{n}</span><b>{reais(f.reduce((t, x) => t + oferta.avulso[x], 0))}</b>
                              </button>
                            ))}
                          </div>
                          {escolhas[id].includes("video") && <button type="button" className="ver-exemplo" onClick={() => veExemplo(id)}>▶ Ver um exemplo em vídeo</button>}
                        </div>
                      </li>
                    );
                  })}
                </ul>
                <button type="button" className="btn-shine-light outra" onClick={() => setEtapa(2)}>+ Adicionar outra cena</button>
              </Passo>

              {etapa === 3 && total > passe && itens.length <= oferta.creditos && (
                <button type="button" className="subir cromo" onClick={() => setPlano("passe")}>
                  Sai mais barato: o <b>Passe Livre</b> custa {reais(passe)} por mês e dá {oferta.creditos} fotos ou vídeos com o {clube}.
                </button>
              )}
            </>
          )}

          <div className="fecha-compra">
            <div>
              <small>{!avulso ? `Passe Livre${clube ? ` · ${clube}` : ""}` : quantas}</small>
              <b>{reais(total)}{!avulso && <i>/mês</i>}</b>
            </div>
            <button type="button" className="btn-shine" disabled={!botao.ok} onClick={() => (botao.ir ? setEtapa(botao.ir) : comprar())}>{botao.texto}</button>
          </div>
          <p className="garantias">{avulso ? "Pagamento único, sem mensalidade." : "Cobrança mensal. Cancele quando quiser."} Seu cartão não passa pelo nosso servidor.</p>
        </section>
      </main>

      <AnimatePresence>{compra && <Compra preco={passe} itens={compra.itens} time={compra.time} sessao={compra.sessao} onFechar={fechar} onLiberado={liberar} />}</AnimatePresence>
    </MotionConfig>
  );
}
