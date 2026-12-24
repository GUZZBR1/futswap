"use client";
/* eslint-disable @next/next/no-img-element */
import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "motion/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { beneficiosReacoes, capaDe, oferta, reacoes, somaDe, reais } from "../../config";
import { donaDe, useReacoes } from "../../galeria";
import Escada, { useVendas } from "../../escada";
import Compra from "../../compra";
import Logo from "../../logo";

export default function PlanosReacoes() {
  const router = useRouter();
  const { prontos, carteiras, lido } = useReacoes();
  const [plano, setPlano] = useState("passe");
  const [vista, setVista] = useState(reacoes[0].id); // reação na prévia
  const [marcadas, setMarcadas] = useState([]);
  const [compra, setCompra] = useState(null);
  const vendas = useVendas();
  const passe = vendas?.preco; // lote atual do acesso vitalício
  const abas = [
    { id: "passe", nome: "Acesso Vitalício", resumo: passe ? `${reais(passe)} uma vez` : "pague uma vez" },
    { id: "avulso", nome: "Reação Avulsa", resumo: `${reais(oferta.reacoes.avulso)} cada vídeo` },
  ];

  const avulso = plano === "avulso";
  // o que já foi comprado não aparece para comprar de novo
  const aVenda = prontos.filter((r) => !donaDe(carteiras, r.id));
  const itens = marcadas.filter((id) => aVenda.some((r) => r.id === id)).map((id) => `clipe:${id}`);
  const total = avulso ? somaDe(itens) : passe;
  const atual = reacoes.find((r) => r.id === vista);
  const minhasTodas = prontos.length > 0 && !aVenda.length;
  const quantas = `${itens.length} ${itens.length === 1 ? "reação" : "reações"}`;

  // ?plano=avulso&clipe=tonho-gol abre com a reação marcada; ?session_id é a volta do Stripe
  useEffect(() => {
    const q = new URLSearchParams(location.search);
    const t = setTimeout(() => {
      if (q.get("plano") === "avulso") setPlano("avulso");
      const r = reacoes.find((x) => x.id === q.get("clipe"));
      if (r) { setVista(r.id); setMarcadas([r.id]); }
      if (q.get("session_id")) { history.replaceState(null, "", location.pathname); setCompra({ sessao: q.get("session_id") }); }
    });
    return () => clearTimeout(t);
  }, []);

  // no passe a prévia passa sozinha por tudo que está incluído
  useEffect(() => {
    if (avulso || compra) return;
    const t = setInterval(() => setVista((v) => reacoes[(reacoes.findIndex((r) => r.id === v) + 1) % reacoes.length].id), 3000);
    return () => clearInterval(t);
  }, [avulso, compra]);

  const marca = (id) => {
    setVista(id);
    setMarcadas((m) => (m.includes(id) ? m.filter((x) => x !== id) : [...m, id]));
  };
  const fechar = useCallback(() => setCompra(null), []);
  // o Next guarda esta página ao sair: sem limpar, o pagamento reabriria na volta
  const liberar = useCallback(() => { setCompra(null); setMarcadas([]); router.push("/reacoes"); }, [router]);

  return (
    <MotionConfig reducedMotion="user">
      <header className="planos-topo">
        <Link href="/reacoes"><Logo /></Link>
        <Link className="planos-voltar btn-shine-light" href="/reacoes">← Voltar</Link>
      </header>

      <main className="planos">
        <section className="palco" aria-label="Prévia">
          {prontos.some((r) => r.id === vista) && (
            <AnimatePresence initial={false}>
              <motion.div key={vista} className="palco-quadro" initial={{ opacity: 0, scale: 1.04 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.45 }}>
                <img className="palco-fundo" src={capaDe(vista)} alt="" />
                <video className="palco-foto" src={`/v1/library/${vista}/preview`} poster={capaDe(vista)} aria-label={atual.title} autoPlay muted loop playsInline />
              </motion.div>
            </AnimatePresence>
          )}
          <div className="palco-legenda">
            <span>{atual.personaName}</span>
            <strong>{atual.title}</strong>
          </div>
        </section>

        <section className="painel">
          <div className="abas" role="tablist" aria-label="Planos">
            {abas.map((a) => (
              <button key={a.id} type="button" role="tab" aria-selected={plano === a.id} onClick={() => setPlano(a.id)}>
                {plano === a.id && <motion.i layoutId="aba" />}
                <b>{a.nome}</b>
                <small>{a.resumo}</small>
              </button>
            ))}
          </div>

          {!avulso && (
            <>
              <div className="bloco">
                <h1>Acesso vitalício às reações</h1>
                {passe && <p className="preco"><b>{reais(passe)}</b> uma única vez</p>}
                <p className="ajuda">Todos os vídeos de torcedor para a sua página, sem mensalidade.</p>
                <Escada vendas={vendas} />
              </div>
              <div className="bloco incluso"><ul>{beneficiosReacoes.map((b) => <li key={b}>{b}</li>)}</ul></div>
            </>
          )}

          {avulso && (
            <div className="bloco">
              <h1>Quais reações você quer?</h1>
              <p className="ajuda">Marque quantas quiser.</p>
              <div className="tipos">
                {aVenda.map((r) => (
                  <button key={r.id} type="button" role="checkbox" aria-checked={marcadas.includes(r.id)} className="tipo" onClick={() => marca(r.id)}>
                    <img src={capaDe(r.id)} alt="" loading="lazy" />
                    <i aria-hidden="true" />
                    <span>{r.title}<br />{r.personaName}</span>
                  </button>
                ))}
              </div>
              {passe && total > passe && (
                <button type="button" className="subir cromo" onClick={() => setPlano("passe")}>
                  Sai mais barato: o <b>Acesso Vitalício</b> custa {reais(passe)} uma vez e libera as {reacoes.length} reações.
                </button>
              )}
            </div>
          )}
          {lido && !prontos.length && <p className="erro" role="alert">As reações estão indisponíveis agora. Tente de novo em alguns minutos.</p>}

          <div className="fecha-compra">
            <div>
              <small>{avulso ? quantas : "Acesso Vitalício"}</small>
              <b>{total ? reais(total) : avulso ? reais(0) : "…"}</b>
            </div>
            <button type="button" className="btn-shine" disabled={!prontos.length || (avulso ? !itens.length : !passe || minhasTodas)} onClick={() => setCompra(avulso ? { itens } : {})}>{!avulso ? (minhasTodas ? "Você já tem tudo" : "Garantir meu acesso") : itens.length ? `Pagar ${reais(total)}` : "Escolha uma ou mais"}</button>
          </div>
          <p className="garantias">Pagamento único, sem mensalidade. Seu cartão não passa pelo nosso servidor.</p>
        </section>
      </main>

      <AnimatePresence>{compra && <Compra linha="reacoes" preco={passe} itens={compra.itens} sessao={compra.sessao} onFechar={fechar} onLiberado={liberar} />}</AnimatePresence>
    </MotionConfig>
  );
}
