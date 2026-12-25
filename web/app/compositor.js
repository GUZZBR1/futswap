"use client";
/* eslint-disable @next/next/no-img-element */
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { AnimatePresence, motion } from "motion/react";
import { api, arquivo, gerenciaAssinatura, recuperaCompra, saldoTotal } from "./api-cliente";
import Compra from "./compra";
import { catalogo, clubes, miniatura, oferta } from "./config";
import { ProximaCena } from "./depois";
import { Ambiente, Confete, Festa } from "./festa";
import { CopiaLink } from "./acesso";

const TERMOS = "2026-12-24"; // versão de /termos e /privacidade
const PEDIDO = "futswap-pedido"; // pedido em andamento, para sobreviver a um recarregamento
const VIDEOS = "futswap-videos"; // pedidos deste navegador, para rever enquanto a API os guarda
const UM_DIA = 24 * 60 * 60 * 1000; // a API apaga o vídeo e a foto depois disso
const TIME = "futswap-time"; // último time escolhido neste navegador
const ideias = ["Estádio lotado à noite", "Chuva no gramado", "Comemorando muito"];
// por que a geração parou, quando não foi uma falha comum
const recusas = {
  photo_no_face: "Não achamos um rosto nesta foto. Envie outra de frente, com o rosto bem visível.",
  photo_minor: "A pessoa da foto parece ter menos de 18 anos, e só criamos vídeos de adultos. Se você tem 18 ou mais, tente outra foto.",
  unsafe_result: "A imagem criada saiu fora das nossas regras e foi descartada. Você pode tentar de novo.",
};
const esperando = ["queued", "processing"];

const leVideos = () => { try { return JSON.parse(localStorage.getItem(VIDEOS) || "[]").filter((v) => Date.now() - v.criado < UM_DIA); } catch { return []; } };
const gravaVideos = (lista) => { localStorage.setItem(VIDEOS, JSON.stringify(lista)); return lista; };
const cenaDe = (slug) => slug.replace(/^video-/, "");
const nomeDaCena = (slug) => catalogo.find((c) => c.id === cenaDe(slug))?.nome || "Vídeo";

const semAssinatura = () => () => {};
const temVoz = () => !!(window.SpeechRecognition || window.webkitSpeechRecognition);

// Espera do vídeo: a cena escolhida ao fundo e uma barra estimada pelo tempo desde o pedido (nunca chega a 100%).
function Carregando({ cena, desde }) {
  const [agora, setAgora] = useState(() => Date.now());
  useEffect(() => { const id = setInterval(() => setAgora(Date.now()), 500); return () => clearInterval(id); }, []);
  const segundos = desde ? Math.max(0, (agora - Date.parse(desde)) / 1000) : 0;
  const parte = Math.round(95 * (1 - Math.exp(-segundos / 120)));
  return (
    <div className="espera" role="status">
      {cena && <img src={cena} alt="" />}
      <div className="espera-meio">
        <i className="espera-bola" aria-hidden="true">⚽</i>
        <b>{segundos > 70 ? "Gravando o seu vídeo" : "Montando a sua cena"}</b>
        <span className="espera-barra" aria-hidden="true"><i style={{ width: `${Math.max(6, parte)}%` }} /></span>
        <small>Pode levar alguns minutos. Se sair, o vídeo continua sendo feito e aparece aqui.</small>
      </div>
    </div>
  );
}

export default function Compositor() {
  const [texto, setTexto] = useState("");
  const [cenas, setCenas] = useState([]);
  const [escolha, setEscolha] = useState(null);
  const [time, setTime] = useState("flamengo");
  const [foto, setFoto] = useState(null); // { arquivo, url }
  const [ouvindo, setOuvindo] = useState(false);
  const [pedido, setPedido] = useState(null); // { id, token }
  const [estado, setEstado] = useState(null); // pedido como a API devolve
  const [midia, setMidia] = useState(null); // { url, video }
  const [videos, setVideos] = useState([]); // { id, token, slug, time, criado }
  const [compra, setCompra] = useState(null); // { itens | pacote, time, cena }: pagamento aberto por cima do estúdio
  const [saldo, setSaldo] = useState(null);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState("");
  const [avisa, setAvisa] = useState(false); // tocou em Criar faltando algo
  const mic = useRef(null);
  const envio = useRef(null); // pedido sem resposta: tentar de novo repete o mesmo, não cria outro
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
      setVideos(gravaVideos(leVideos()));
      const salvo = localStorage.getItem(PEDIDO);
      if (salvo) setPedido(JSON.parse(salvo));
    })();
    return () => mic.current?.abort();
  }, [atualizaSaldo]);

  useEffect(() => () => { if (foto) URL.revokeObjectURL(foto.url); }, [foto]);
  useEffect(() => () => { if (midia) URL.revokeObjectURL(midia.url); }, [midia]);

  // acompanha o pedido até o resultado ou a falha
  const rodando = !estado || esperando.includes(estado.status);
  useEffect(() => {
    if (!pedido || !rodando) return;
    let vivo = true;
    let conferindo = false; // uma consulta por vez
    let parado = 0; // consultas seguidas com a imagem pronta e nada animando
    const confere = async () => {
      if (conferindo) return;
      conferindo = true;
      try {
        const o = await (await api(`/orders/${pedido.id}`, { token: pedido.token })).json();
        if (!vivo) return;
        // o servidor anima sozinho; parado aqui, a fila ou a cota recusou e fica o botão para tentar de novo
        if (o.status === "preview_ready" && ++parado < 3) return;
        if (!esperando.includes(o.status)) {
          const caminho = o.result?.media.url;
          if (caminho) {
            const url = await arquivo(caminho, pedido.token);
            if (vivo) setMidia({ url, video: !!o.result?.media.mime.startsWith("video/") });
            localStorage.removeItem(PEDIDO); // já entregue: da próxima vez o estúdio abre para criar, e este fica em "Seus vídeos"
          }
          atualizaSaldo();
          if (["deleted", "expired"].includes(o.status)) { esquece(pedido.id); outro(); }
        }
        if (vivo) setEstado(o);
      } catch (e) {
        if (vivo) setErro(e.message);
      } finally {
        conferindo = false;
      }
    };
    confere(); // resultado já pronto abre na hora
    const id = setInterval(confere, 2500);
    return () => { vivo = false; clearInterval(id); };
  }, [pedido, rodando, atualizaSaldo]);

  // volta à escolha da cena; o vídeo continua em "Seus vídeos" e a foto continua pronta para usar
  function outro() {
    localStorage.removeItem(PEDIDO);
    setPedido(null);
    setEstado(null);
    setMidia(null);
  }
  const esquece = (id) => setVideos(gravaVideos(leVideos().filter((v) => v.id !== id)));
  function abre(v) {
    localStorage.setItem(PEDIDO, JSON.stringify({ id: v.id, token: v.token }));
    setErro("");
    setMidia(null);
    setEstado(null);
    setPedido({ id: v.id, token: v.token });
    scrollTo({ top: 0, behavior: "smooth" });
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

  const falta = !foto ? "Envie a sua foto no botão ＋." : "";
  const criar = (slug = atual.slug, detalhes = texto.trim()) => (falta ? setAvisa(true) : executa(async () => {
    await saldoTotal(true); // escolhe a carteira certa
    const mesmo = JSON.stringify([slug, time, detalhes, foto.url]);
    if (envio.current?.mesmo !== mesmo) {
      const corpo = new FormData();
      corpo.append("file", foto.arquivo);
      const { uploadId } = await (await api("/uploads", { method: "POST", body: corpo })).json();
      envio.current = { mesmo, uploadId, chave: crypto.randomUUID() };
    }
    const { uploadId, chave } = envio.current;
    const r = await api("/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Idempotency-Key": chave },
      body: JSON.stringify({ experienceSlug: slug, inputs: { club: time, ...(detalhes && { text: detalhes }) }, uploadId, autoApprove: true, acceptedTermsVersion: TERMOS, consent: "photo_is_mine_adult" }),
    }).catch((e) => { if (!e.semResposta) envio.current = null; throw e; });
    envio.current = null;
    const { order, accessToken } = await r.json();
    const novo = { id: order.id, token: accessToken };
    localStorage.setItem(PEDIDO, JSON.stringify(novo));
    setVideos(gravaVideos([{ ...novo, slug, time, criado: Date.now() }, ...leVideos()]));
    setMidia(null);
    setEstado(order);
    setPedido(novo);
    scrollTo({ top: 0, behavior: "smooth" });
  }));

  // próxima cena depois de um vídeo: com a foto ainda aqui, já começa; sem ela, volta ao estúdio com a cena marcada
  function proxima(cena) {
    setEscolha(`video-${cena}`);
    setTexto("");
    if (foto) return criar(`video-${cena}`, "");
    outro();
    setAvisa(true);
  }
  const fechaCompra = useCallback(() => setCompra(null), []);
  const pagou = () => { setCompra(null); atualizaSaldo(); proxima(compra.cena); };
  const compraCena = (opcao, cena) => setCompra({ cena, time, ...(opcao === "avulso" ? { itens: [`${cena}:${time}:video`] } : { pacote: opcao === "pacote" }) });


  // animar (se o envio automático falhou) ou tentar de novo
  const age = (acao) => executa(async () => {
    const o = await (await api(`/orders/${pedido.id}/${acao}`, { method: "POST", token: pedido.token })).json();
    setMidia(null);
    setEstado(o);
  });

  const apagar = () => executa(async () => {
    await api(`/orders/${pedido.id}`, { method: "DELETE", token: pedido.token });
    esquece(pedido.id);
    outro();
  });

  async function compartilha() {
    const arq = new File([await (await fetch(midia.url)).blob()], "futswap.mp4", { type: "video/mp4" });
    if (navigator.canShare?.({ files: [arq] })) await navigator.share({ files: [arq] }).catch(() => {});
    else setErro("Este navegador não compartilha vídeo. Use Baixar.");
  }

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
  const pronto = status === "ready" && midia;
  const outros = videos.filter((v) => v.id !== pedido?.id);
  const este = videos.find((v) => v.id === pedido?.id);
  const clube = este?.time || time;
  const festeja = pronto && !!este && !este.visto; // a comemoração toca uma vez por vídeo
  const viu = useCallback(() => setVideos(gravaVideos(leVideos().map((v) => (v.id === pedido?.id ? { ...v, visto: true } : v)))), [pedido]);

  return (
    <motion.section className="estudio" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8 }}>
      <p className="selo">{saldo ? `${saldo.credits} ${saldo.credits === 1 ? "crédito" : "créditos"}` : "✓ Estúdio liberado"}</p>
      {!pedido && <h1>O que você quer viver?<span>Escolha a cena e envie sua foto.</span></h1>}

      {!pedido && (
        <>
          <div className={`compositor ${ouvindo ? "ouvindo" : ""}`}>
            <textarea value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={200} rows={2} aria-label="Detalhes da cena" placeholder="Detalhes (opcional)" />
            <div className="acoes">
              <label className="redondo" title="Sua foto">
                {foto ? <img src={foto.url} alt="Sua foto" /> : "＋"}
                <input type="file" accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif" aria-label="Enviar sua foto" onChange={(e) => e.target.files[0] && setFoto({ arquivo: e.target.files[0], url: URL.createObjectURL(e.target.files[0]) })} />
              </label>
              {voz && <button className={`redondo ${ouvindo ? "ativo" : ""}`} onClick={ditar} aria-pressed={ouvindo} aria-label="Falar">🎤</button>}
              <button className="btn-shine gerar" disabled={!atual || ocupado} onClick={() => criar()}>{ocupado ? "Enviando…" : atual?.type === "video" ? "Gerar vídeo" : "Criar"}</button>
            </div>
          </div>
          <p className="aceite">Ao gerar, você confirma que a foto é sua, que tem 18 anos ou mais e aceita os <a href="/termos" target="_blank">Termos</a> e a <a href="/privacidade" target="_blank">Privacidade</a>.</p>
          {avisa && falta && <p className="erro" role="alert">{falta}</p>}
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

      {pronto && <><Ambiente time={clube} />{festeja ? <Festa time={clube} aoFim={viu} /> : <Confete time={clube} />}<h1 className="golaco">Golaço!<span>O seu vídeo está pronto.</span></h1></>}
      {pedido && (
        <div className={`resultado ${pronto ? "trofeu" : "cromo"}`} aria-live="polite">
          {midia && <div className="moldura">{midia.video ? <video src={midia.url} controls autoPlay loop muted playsInline /> : <img src={midia.url} alt="Resultado" />}</div>}
          {(rodando || (status === "ready" && !midia)) && <Carregando cena={atual || estado ? miniatura(`/cenas/${time}/${(estado?.experienceSlug || atual.slug).slice(6)}.jpg`) : null} desde={estado?.createdAt} />}
          {status === "preview_ready" && <button className="btn-shine grande" disabled={ocupado} onClick={() => age("approve")}>Gerar o vídeo</button>}
          {pronto && (
            <>
              <div className="leva">
                <a className="btn-shine" href={midia.url} download={midia.video ? "futswap.mp4" : "futswap.png"}>Baixar</a>
                {midia.video && <button type="button" className="btn-shine-light" onClick={compartilha}>Compartilhar</button>}
              </div>
              <p>Gerado por IA. Fica guardado por 24 horas: baixe o seu.</p>
            </>
          )}
          {status === "failed" && (
            <>
              <p>{recusas[estado.failure?.code] || "Não deu certo desta vez."} Seu crédito não foi gasto.</p>
              {estado.failure?.canRetry && <button className="btn-shine grande" disabled={ocupado} onClick={() => age("retry")}>Tentar de novo</button>}
            </>
          )}
          {!rodando && !pronto && <button className="sair" disabled={ocupado} onClick={() => { if (estado?.failure?.code?.startsWith("photo_")) setFoto(null); outro(); }}>Começar outra</button>}
        </div>
      )}
      {pronto && saldo && <ProximaCena key={pedido.id} feita={cenaDe(estado.experienceSlug)} time={time} creditos={saldo.credits} temFoto={!!foto} ocupado={ocupado} aoGerar={proxima} aoComprar={compraCena} />}

      {outros.length > 0 && (
        <>
          <p className="rotulo">Seus vídeos de hoje</p>
          <div className="seus">
            {outros.map((v) => (
              <button key={v.id} type="button" onClick={() => abre(v)}>
                <img src={miniatura(`/cenas/${v.time}/${cenaDe(v.slug)}.jpg`)} alt="" />
                <span>{nomeDaCena(v.slug)}</span>
              </button>
            ))}
          </div>
        </>
      )}
      {pronto && <button className="sair" disabled={ocupado} onClick={apagar}>Apagar este vídeo</button>}

      {erro && <p className="erro" role="alert">{erro}</p>}

      {saldo?.assinatura && <button className="sair" disabled={ocupado} onClick={() => executa(() => gerenciaAssinatura(saldo.assinatura))}>Gerenciar ou cancelar assinatura</button>}

      <CopiaLink />
      <AnimatePresence>{compra && <Compra preco={oferta.mensal} itens={compra.itens} pacote={compra.pacote} time={compra.time} onFechar={fechaCompra} onLiberado={pagou} />}</AnimatePresence>

    </motion.section>
  );
}
