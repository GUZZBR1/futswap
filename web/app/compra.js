"use client";
import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { loadStripe } from "@stripe/stripe-js";
import { EmbeddedCheckout, EmbeddedCheckoutProvider } from "@stripe/react-stripe-js";
import { CARTEIRA, COMPRA } from "./api-cliente";
import { beneficios, oferta } from "./config";

const chavePublica = process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY;
let stripePromise;
const carregaStripe = () => (stripePromise ??= loadStripe(chavePublica));
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

function Confirmacao({ pago }) {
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
      <p>{pago ? "Liberando o seu estúdio." : "Só um instante."}</p>
    </div>
  );
}

// sessao: id vindo do retorno do Stripe (meios de pagamento que redirecionam)
export default function Compra({ preco, sessao, onFechar, onLiberado }) {
  const [passo, setPasso] = useState(sessao ? "confirmando" : "card");
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState("");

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
      for (let i = 0; i < 20 && vivo; i++) {
        await espera(i ? 1500 : 1600);
        if (dados?.simulado) break;
        const r = await fetch(`/api/checkout?session_id=${id}`).then((x) => x.json()).catch(() => ({}));
        if (r.pago) {
          localStorage.setItem(COMPRA, id);
          if (r.walletToken) localStorage.setItem(CARTEIRA, r.walletToken);
          break;
        }
        if (i === 19 || r.status === "open") {
          if (vivo) { setErro("O pagamento ainda não foi confirmado. Se você pagou, recarregue a página em alguns minutos."); setPasso("card"); }
          return;
        }
      }
      if (vivo) setPasso("pronto");
    })();
    return () => { vivo = false; };
  }, [passo, sessao, dados]);

  useEffect(() => {
    if (passo !== "pronto") return;
    const t = setTimeout(onLiberado, 2200);
    return () => clearTimeout(t);
  }, [passo, onLiberado]);

  async function pagar() {
    setErro("");
    setDados(null);
    setPasso("pagar");
    const r = await fetch("/api/checkout", { method: "POST" }).then((x) => x.json()).catch(() => ({ erro: "Sem conexão." }));
    if (r.erro) { setErro(r.erro); setPasso("card"); return; }
    if (r.walletToken) localStorage.setItem(CARTEIRA, r.walletToken);
    setDados(r);
  }

  return (
    <motion.div className="fundo" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={(e) => e.target === e.currentTarget && onFechar()}>
      <motion.div className="folha" role="dialog" aria-modal="true" aria-label="Comprar o FutSwap" initial={{ y: 80, scale: 0.96 }} animate={{ y: 0, scale: 1 }} exit={{ y: 80, opacity: 0 }} transition={{ type: "spring", damping: 26, stiffness: 260 }}>
        <button className="fechar" onClick={onFechar} aria-label="Fechar">✕</button>
        <AnimatePresence mode="wait">
          <motion.div key={passo === "pronto" ? "confirmando" : passo} initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -30 }}>
            {passo === "card" && (
              <>
                <div className="bilhete cromo">
                  <small>Você vai receber</small>
                  <strong>{oferta.creditos} créditos</strong>
                  <div className="fitas">{["estadio", "casa", "contratacao", "campeao"].map((c, i) => <motion.img key={c} src={`/cenas/${c}.jpg`} alt="" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 + i * 0.1 }} />)}</div>
                  <ul>{beneficios.map((b) => <li key={b}>{b}</li>)}</ul>
                  <p><b>R${preco}</b> uma vez</p>
                </div>
                {erro && <p className="erro" role="alert">{erro}</p>}
                <button className="btn-shine grande" onClick={pagar}>Ir para o pagamento</button>
              </>
            )}
            {passo === "pagar" && !dados && <p className="carregando">Abrindo o pagamento…</p>}
            {passo === "pagar" && dados?.simulado && (
              <div className="simulacao">
                <span>SIMULAÇÃO</span>
                <p>O Stripe ainda não tem chaves configuradas. Nada é cobrado e nenhum dado de cartão é pedido.</p>
                <p className="total">Total: R${preco}</p>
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
            {(passo === "confirmando" || passo === "pronto") && <Confirmacao pago={passo === "pronto"} />}
          </motion.div>
        </AnimatePresence>
      </motion.div>
    </motion.div>
  );
}
