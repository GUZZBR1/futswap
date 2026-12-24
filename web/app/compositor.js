"use client";
/* eslint-disable @next/next/no-img-element */
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { motion } from "motion/react";
import { api, arquivo, gerenciaAssinatura, recuperaCompra, saldoTotal } from "./api-cliente";
import { clubes, miniatura } from "./config";
import { CopiaLink } from "./acesso";

const TERMOS = "2026-12-23";
const PEDIDO = "futswap-pedido"; // pedido em andamento, para sobreviver a um recarregamento
const TIME = "futswap-time"; // último time escolhido neste navegador
const ideias = ["Estádio lotado à noite", "Chuva no gramado", "Comemorando muito"];
const esperando = ["queued", "processing"];

const semAssinatura = () => () => {};
const temVoz = () => !!(window.SpeechRecognition || window.webkitSpeechRecognition);

export default function Compositor({ onSair }) {
  const [texto, setTexto] = useState("");
  const [cenas, setCenas] = useState([]);
  const [escolha, setEscolha] = useState(null);
  const [time, setTime] = useState("flamengo");
  const [foto, setFoto] = useState(null); // { arquivo, url }
  const [aceito, setAceito] = useState(false);
  const [ouvindo, setOuvindo] = useState(false);
  const [pedido, setPedido] = useState(null); // { id, token }
  const [estado, setEstado] = useState(null); // pedido como a API devolve
  const [midia, setMidia] = useState(null); // { url, video }
  const [saldo, setSaldo] = useState(null);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState("");
  const [avisa, setAvisa] = useState(false); // tocou em Criar faltando algo
  const mic = useRef(null);
  const voz = useSyncExternalStore(semAssinatura, temVoz, () => false);
  const atual = cenas.find((c) => c.slug === escolha) || cenas[0];

  const atualizaSaldo = useCallback(() => saldoTotal().then(setSaldo), []);

  useEffect(() => {
    (async () => {
      await recuperaCompra();
      const guardado = localStorage.getItem(TIME);
      if (clubes.some(([v]) => v === guardado)) setTime(guardado);
      atualizaSaldo();
      api("/experiences").then((r) => r.json()).then((l) => setCenas(l.filter((c) => c.availability === "available" && c.slug.startsWith("video-")))).catch((e) => setErro(e.message));
      const salvo = localStorage.getItem(PEDIDO);
      if (salvo) setPedido(JSON.parse(salvo));
    })();
    return () => mic.current?.abort();
  }, [atualizaSaldo]);

  useEffect(() => () => { if (foto) URL.revokeObjectURL(foto.url); }, [foto]);
  useEffect(() => () => { if (midia) URL.revokeObjectURL(midia.url); }, [midia]);

  // acompanha o pedido até a prévia, o resultado ou a falha
  const rodando = !estado || esperando.includes(estado.status);
  useEffect(() => {
    if (!pedido || !rodando) return;
    let vivo = true;
    const confere = async () => {
      try {
        const o = await (await api(`/orders/${pedido.id}`, { token: pedido.token })).json();
        if (!vivo) return;
        if (!esperando.includes(o.status)) {
          const caminho = o.previewUrl || o.result?.media.url;
          if (caminho) {
            const url = await arquivo(caminho, pedido.token);
            if (vivo) setMidia({ url, video: !!o.result?.media.mime.startsWith("video/") });
          }
          atualizaSaldo();
          if (["deleted", "expired"].includes(o.status)) descarta();
        }
        if (vivo) setEstado(o);
      } catch (e) {
        if (vivo) setErro(e.message);
      }
    };
    confere(); // resultado já pronto abre na hora
    const id = setInterval(confere, 1500);
    return () => { vivo = false; clearInterval(id); };
  }, [pedido, rodando, atualizaSaldo]);

  function descarta() {
    localStorage.removeItem(PEDIDO);
    setPedido(null);
    setEstado(null);
    setMidia(null);
    setFoto(null);
  }

  async function executa(acao) {
    setErro("");
    setOcupado(true);
    try {
      await acao();
    } catch (e) {
      setErro(e.message);
    }
    setOcupado(false);
    atualizaSaldo();
  }

  const falta = !foto ? "Envie a sua foto no campo “Enviar sua foto”." : !aceito ? "Marque a caixa: a foto é sua e você é maior de 18 anos." : "";
  const criar = () => (falta ? setAvisa(true) : executa(async () => {
    await saldoTotal(atual.type === "video"); // escolhe a carteira certa
    const corpo = new FormData();
    corpo.append("file", foto.arquivo);
    const { uploadId } = await (await api("/uploads", { method: "POST", body: corpo })).json();
    const r = await api("/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
      body: JSON.stringify({ experienceSlug: atual.slug, inputs: { club: time, ...(texto.trim() && { text: texto.trim() }) }, uploadId, acceptedTermsVersion: TERMOS, consent: "photo_is_mine_adult" }),
    });
    const { order, accessToken } = await r.json();
    const novo = { id: order.id, token: accessToken };
    localStorage.setItem(PEDIDO, JSON.stringify(novo));
    setEstado(order);
    setPedido(novo);
  }));

  // aprovar a prévia, pedir outra ou tentar de novo
  const age = (acao) => executa(async () => {
    const o = await (await api(`/orders/${pedido.id}/${acao}`, { method: "POST", token: pedido.token })).json();
    setMidia(null);
    setEstado(o);
  });

  const apagar = () => executa(async () => {
    await api(`/orders/${pedido.id}`, { method: "DELETE", token: pedido.token });
    descarta();
  });

  function ditar() {
    if (ouvindo) return mic.current?.stop();
    const Voz = window.SpeechRecognition || window.webkitSpeechRecognition;
    const r = new Voz();
    const antes = texto ? `${texto.trim()} ` : "";
    r.lang = "pt-BR";
    r.interimResults = true;
    r.onresult = (e) => setTexto(antes + [...e.results].map((x) => x[0].transcript).join(""));
    r.onend = () => setOuvindo(false);
    r.onerror = () => setOuvindo(false);
    mic.current = r;
    r.start();
    setOuvindo(true);
  }

  const status = estado?.status;

  return (
    <motion.section className="estudio" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8 }}>
      <p className="selo">{saldo ? `${saldo.credits} ${saldo.credits === 1 ? "crédito" : "créditos"}` : "✓ Estúdio liberado"}</p>
      <h1>O que você quer viver?<span>Escolha a cena, envie sua foto e aprove o resultado.</span></h1>

      {!pedido && (
        <>
          <div className={`compositor ${ouvindo ? "ouvindo" : ""}`}>
            <label className="envio">
              {foto ? <img src={foto.url} alt="Sua foto" /> : <span className="envio-icone" aria-hidden="true">📷</span>}
              <span><b>{foto ? "Foto escolhida" : "Enviar sua foto"}</b><small>{foto ? "Toque para trocar" : "Rosto visível · JPG, PNG ou WebP"}</small></span>
              <input type="file" accept="image/jpeg,image/png,image/webp" aria-label="Enviar sua foto" onChange={(e) => e.target.files[0] && setFoto({ arquivo: e.target.files[0], url: URL.createObjectURL(e.target.files[0]) })} />
            </label>
            <textarea value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={200} rows={2} aria-label="Detalhes da cena" placeholder="Detalhes (opcional)" />
            <div className="acoes">
              {voz && <button className={`redondo ${ouvindo ? "ativo" : ""}`} onClick={ditar} aria-pressed={ouvindo} aria-label="Falar">🎤</button>}
              <button className="btn-shine gerar" disabled={!atual || ocupado} onClick={criar}>{ocupado ? "Enviando…" : atual?.type === "video" ? "Ver prévia" : "Criar"}</button>
            </div>
          </div>
          {avisa && falta && <p className="erro" role="alert">{falta}</p>}
          <label className="aceite" data-falta={avisa && !aceito}><input type="checkbox" checked={aceito} onChange={(e) => setAceito(e.target.checked)} /> A foto é minha e sou maior de 18 anos.</label>
          <div className="ideias">{ideias.map((i) => <button key={i} className="btn-shine-light" onClick={() => setTexto(i)}>{i}</button>)}</div>
          <p className="rotulo">Seu time</p>
          <div className="times" role="radiogroup" aria-label="Time">
            {clubes.map(([v, nome]) => (
              <button key={v} type="button" role="radio" aria-checked={time === v} onClick={() => { setTime(v); localStorage.setItem(TIME, v); }}>
                <img src={`/clubes/${v}.png`} alt="" />{nome}
              </button>
            ))}
          </div>
          <p className="rotulo">Escolha a cena</p>
          <div className="modelos">
            {cenas.map((c) => (
              <button key={c.slug} onClick={() => setEscolha(c.slug)} aria-pressed={atual?.slug === c.slug} className={`modelo cromo ${atual?.slug === c.slug ? "sel" : ""}`}>
                <img className="foto zoom" src={miniatura(`/cenas/${time}/${c.slug.slice(6)}.jpg`)} alt="" />
                <span className="rodape-card">{c.title}<small>vídeo</small></span>
              </button>
            ))}
          </div>
        </>
      )}

      {pedido && (
        <div className="resultado cromo" aria-live="polite">
          {midia && (midia.video ? <video src={midia.url} controls autoPlay loop muted playsInline /> : <img src={midia.url} alt={status === "preview_ready" ? "Prévia" : "Resultado"} />)}
          {rodando && <p>{estado ? "Montando a cena…" : "Abrindo o seu resultado…"}</p>}
          {status === "preview_ready" && (
            <>
              <p>Gostou desta imagem? Só ela será animada.</p>
              <button className="btn-shine grande" disabled={ocupado} onClick={() => age("approve")}>Animar esta (1 crédito)</button>
              {estado.previewsRemaining > 0 && <button className="sair" disabled={ocupado} onClick={() => age("preview")}>Gerar outra imagem (restam {estado.previewsRemaining})</button>}
            </>
          )}
          {status === "ready" && midia && <p><a href={midia.url} download={midia.video ? "futswap.mp4" : "futswap.png"}>Baixar</a> · gerado por IA</p>}
          {status === "failed" && (
            <>
              <p>Não deu certo desta vez. Seu crédito não foi gasto.</p>
              {estado.failure?.canRetry && <button className="btn-shine grande" disabled={ocupado} onClick={() => age("retry")}>Tentar de novo</button>}
            </>
          )}
          {!rodando && <button className="sair" disabled={ocupado} onClick={apagar}>Apagar e começar outra</button>}
        </div>
      )}

      {erro && <p className="erro" role="alert">{erro}</p>}

      {saldo?.assinatura && <button className="sair" disabled={ocupado} onClick={() => executa(() => gerenciaAssinatura(saldo.assinatura))}>Gerenciar ou cancelar assinatura</button>}

      <CopiaLink />

      {process.env.NODE_ENV !== "production" && <button className="sair" onClick={onSair}>Sair do estúdio (só aparece em teste)</button>}
    </motion.section>
  );
}
