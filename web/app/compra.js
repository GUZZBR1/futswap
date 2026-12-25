"use client";
import { useEffect, useRef, useState } from "react";
/* eslint-disable @next/next/no-img-element */
import { AnimatePresence, motion } from "motion/react";
import { loadStripe } from "@stripe/stripe-js";
import { EmbeddedCheckout, EmbeddedCheckoutProvider } from "@stripe/react-stripe-js";
import { esqueceCompra, guardaCarteira, lembraCompra, liberaAcesso } from "./api-cliente";
import { clubes, imagemDe, miniatura, nomeDe, oferta, precoDe, somaDe, reais } from "./config";

const chavePublica = process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY;
let stripePromise;
const carregaStripe = () => (stripePromise ??= loadStripe(chavePublica));
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

function Confirmacao({ pago, linha }) {
  return (
    <div className="confirma" role="status">
      <svg viewBox="0 0 120 120" width="132" height="132" aria-hidden="true">
        <circle cx="60" cy="60" r="52" fill="none" stroke="var(--color-line-2)" strokeWidth="6" />
        {pago ? (
          <>
            <motion.circle cx="60" cy="60" r="52" fill="var(--color-brand-soft)" stroke="var(--color-brand)" strokeWidth="6" initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.6 }} />
            <motion.path d="M36 62l17 17 32-36" fill="none" stroke="var(--color-brand-ink)" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.5, duration: 0.45 }} />
          </>
        ) : (
          <motion.circle cx="60" cy="60" r="52" fill="none" stroke="var(--color-ink)" strokeWidth="6" strokeLinecap="round" strokeDasharray="80 250" animate={{ rotate: 360 }} transition={{ duration: 1, repeat: Infinity, ease: "linear" }} style={{ originX: "50%", originY: "50%" }} />
        )}
      </svg>
      <h3>{pago ? "Compra confirmada" : "Confirmando o pagamento…"}</h3>
      <p>{pago ? linha === "reacoes" ? "Abrindo as suas reações." : "Créditos liberados. Abrindo o seu estúdio." : "Só um instante."}</p>
    </div>
  );
}

// linha: "reacoes" na página de reações; sessao: id vindo do retorno do Stripe (meios de pagamento que redirecionam)
export default function Compra({ preco: vitalicio, itens, pacote, time, linha, sessao, onFechar, onLiberado }) {
  const preco = itens ? somaDe(itens) : pacote ? oferta.pacote.preco : vitalicio;
  const [passo, setPasso] = useState(sessao ? "confirmando" : "pagar");
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState("");
  const [saida, setSaida] = useState("pagar"); // o que o botão do erro faz: pagar, conferir ou voltar

  useEffect(() => {
    const esc = (e) => e.key === "Escape" && onFechar();
    document.addEventListener("keydown", esc);
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", esc); document.body.style.overflow = ""; };
  }, [onFechar]);

  // confere no servidor até o Stripe dizer que está pago
  useEffect(() => {
    if (passo !== "confirmando") return;
    let vivo = true;
    (async () => {
      const id = sessao || dados?.id;
      if (sessao) lembraCompra(id); // o banco pode devolver a pessoa em outro navegador
      for (let i = 0; i < 20 && vivo; i++) {
        await espera(i ? 1500 : 1600);
        if (dados?.simulado) { if (dados.walletToken) guardaCarteira(dados.walletToken); break; }
        const r = await fetch(`/api/checkout?session_id=${id}`).then((x) => x.json()).catch(() => ({}));
        if (r.pago) {
          // sem token (API fora na hora) a compra continua lembrada e o estúdio busca de novo
          if (r.walletToken) { guardaCarteira(r.walletToken); esqueceCompra(id); }
          if (linha !== "reacoes") liberaAcesso(); // já aqui: a janela pode fechar antes de abrir o estúdio
          break;
        }
        const naoPagou = r.status === "open" || r.status === "expired";
        if (i === 19 || naoPagou) {
          if (vivo) {
            setErro(naoPagou ? "O pagamento não foi concluído." : "O pagamento ainda não foi confirmado. Se você já pagou, não pague de novo: confira outra vez em alguns instantes.");
            // sem resposta definitiva, só confere de novo: abrir outra compra poderia cobrar duas vezes
            setSaida(!naoPagou ? "conferir" : sessao ? "voltar" : "pagar");
            setPasso("erro");
          }
          return;
        }
      }
      if (vivo) setPasso("pronto");
    })();
    return () => { vivo = false; };
  }, [passo, sessao, dados, linha]);

  useEffect(() => {
    if (passo !== "pronto") return;
    const t = setTimeout(onLiberado, 2200);
    return () => clearTimeout(t);
  }, [passo, onLiberado]);

  async function pagar() {
    setErro("");
    setDados(null);
    setPasso("pagar");
    const r = await fetch("/api/checkout", { method: "POST", body: JSON.stringify({ itens, pacote, time, linha }) }).then((x) => x.json()).catch(() => ({ erro: "Sem conexão." }));
    if (r.erro) { setErro(r.erro); setSaida("pagar"); setPasso("erro"); return; }
    if (r.id) lembraCompra(r.id);
    setDados(r);
  }

  // o resumo já está na página: a janela abre direto no pagamento
  const abriu = useRef(false);
  useEffect(() => {
    if (sessao || abriu.current) return;
    abriu.current = true;
    pagar();
  });

  const linhas = itens ? itens.map((i) => [i, ...nomeDe(i)])
    : linha === "reacoes" ? [["clipe:tonho-gol", "Passe Reações, assinatura mensal", "Todas as reações"]]
    : pacote ? [[`campeao:${time}`, `Pacote de ${oferta.pacote.videos} vídeos`, "Você escolhe as cenas"]]
    : [[`estadio:${time}`, "Passe Livre, assinatura mensal", clubes.find(([x]) => x === time)?.[1]]];

  return (
    <motion.div className="fundo" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={(e) => e.target === e.currentTarget && !dados?.clientSecret && onFechar()}>
      <motion.div className="folha" role="dialog" aria-modal="true" aria-label="Comprar o FutSwap" initial={{ y: 80, scale: 0.96 }} animate={{ y: 0, scale: 1 }} exit={{ y: 80, opacity: 0 }} transition={{ type: "spring", damping: 26, stiffness: 260 }}>
        <h2 className="folha-titulo">{passo === "pagar" ? "Confira e pague" : "Pagamento"}</h2>
        <button className="fechar btn-shine-light" onClick={onFechar} aria-label="Fechar">✕</button>
        <AnimatePresence mode="wait">
          <motion.div key={passo === "pronto" ? "confirmando" : passo} initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -30 }}>
            {passo === "pagar" && !sessao && (
              <div className="resumo">
                {linhas.map(([i, nome, t]) => (
                  <div key={i}>
                    {i && <img src={miniatura(imagemDe(i))} alt="" />}
                    <span>{nome}<small>{t}</small></span>
                    {itens && <b>{reais(precoDe(i))}</b>}
                  </div>
                ))}
                <p><span>{itens || pacote ? "Total, uma vez" : "Cobrado todo mês"}</span><b>{reais(preco)}{!itens && !pacote && <i>/mês</i>}</b></p>
                <small>Depois de gerar ou baixar, não há reembolso. <a href="/reembolso" target="_blank" style={{ textDecoration: "underline" }}>Ver a política</a></small>
              </div>
            )}
            {passo === "erro" && (
              <>
                <p className="erro" role="alert">{erro}</p>
                <button className="btn-shine grande" onClick={saida === "conferir" ? () => setPasso("confirmando") : saida === "voltar" ? onFechar : pagar}>
                  {saida === "conferir" ? "Conferir pagamento" : saida === "voltar" ? "Voltar aos planos" : "Tentar de novo"}
                </button>
              </>
            )}
            {passo === "pagar" && !dados && <p className="carregando">Abrindo o pagamento…</p>}
            {passo === "pagar" && dados?.simulado && (
              <div className="simulacao">
                <span>SIMULAÇÃO</span>
                <p>O Stripe ainda não tem chaves configuradas. Nada é cobrado e nenhum dado de cartão é pedido.</p>
                <button className="btn-shine grande" onClick={() => setPasso("confirmando")}>Simular pagamento aprovado</button>
              </div>
            )}
            {passo === "pagar" && dados?.clientSecret && (
              <div className="stripe">
                <EmbeddedCheckoutProvider stripe={carregaStripe()} options={{ clientSecret: dados.clientSecret, onComplete: () => setPasso("confirmando") }}>
                  <EmbeddedCheckout />
                </EmbeddedCheckoutProvider>
              </div>
            )}
            {(passo === "confirmando" || passo === "pronto") && <Confirmacao pago={passo === "pronto"} linha={linha} />}
          </motion.div>
        </AnimatePresence>
      </motion.div>
    </motion.div>
  );
}
