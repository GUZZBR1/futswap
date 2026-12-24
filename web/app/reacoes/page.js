"use client";
/* eslint-disable @next/next/no-img-element */
import { useState } from "react";
import { MotionConfig, motion } from "motion/react";
import { capaDe, miniatura, oferta, reacoes, reais } from "../config";
import { gerenciaAssinatura } from "../api-cliente";
import { CopiaLink } from "../acesso";
import Galeria, { comprarReacao, donaDe, useReacoes } from "../galeria";
import Escada, { useVendas } from "../escada";
import { Aparece, Botao, Carrossel, Clipe, Depoimentos, Escudos, Frases, Manchete, Online, Roda, Rodape, Secundario, Titulo, Topo, inclina, usePassou, useRolagemSuave } from "../pecas";

const PLANOS = "/reacoes/planos";
const situacoes = ["Gol aos 49 do segundo tempo?", "O VAR anulou de novo?", "O rival foi rebaixado?", "Bola na trave na final?"];
const destaques = ["bia-var", "nando-trave", "cida-campeao"];
const previa = (id) => `/v1/library/${id}/preview`;
// o torcedor com a camisa de cada time, intercalado com as reações no carrossel
const torcedor = [["flamengo", "arquibancada"], ["corinthians", "camisa"], ["palmeiras", "comemoracao"], ["saopaulo", "camisa"], ["santos", "arquibancada"], ["flamengo", "camisa"], ["palmeiras", "camisa"], ["santos", "camisa"]]
  .map(([time, cena]) => ({ href: `/planos?plano=avulso&cena=${cena}&time=${time}&formato=video`, img: miniatura(`/cenas/${time}/${cena}.jpg`) }));
// uma foto do torcedor a cada duas reações; enquanto a biblioteca carrega, só as fotos
const intercala = (reacoesProntas) => reacoesProntas.length
  ? torcedor.flatMap((foto, i) => [foto, ...reacoesProntas.slice(i * 2, i * 2 + 2)])
  : torcedor;
// um rosto por personagem
const personagens = [...new Map(reacoes.map((r) => [r.persona, r])).values()];

function Personagens() {
  const [quem, setQuem] = useState(personagens[0].persona);
  const nome = personagens.find((p) => p.persona === quem).personaName;
  return (
    <div className="mx-auto mt-8 grid max-w-5xl grid-cols-1 gap-3 px-4 sm:px-6 lg:grid-cols-[340px_minmax(0,1fr)] lg:gap-4">
      <div role="tablist" aria-label="Personagens" className="flex gap-2 overflow-x-auto pb-1 [scrollbar-width:none] lg:flex-col lg:gap-0 lg:rounded-3xl lg:bg-card lg:px-2 lg:py-1 lg:ring-1 lg:ring-line">
        {personagens.map((p) => (
          <button key={p.persona} role="tab" aria-selected={quem === p.persona} onClick={() => setQuem(p.persona)} className={`cursor-pointer flex shrink-0 items-center gap-3 rounded-2xl p-2.5 text-left transition-colors lg:w-full lg:rounded-xl lg:px-3 lg:py-3 ${quem === p.persona ? "bg-hover ring-1 ring-line-2" : "bg-card ring-1 ring-line hover:bg-hover lg:bg-transparent lg:ring-0"}`}>
            <img className="rosto" src={capaDe(p.id)} alt="" />
            <span className="block truncate text-[15px] font-semibold">{p.personaName}</span>
          </button>
        ))}
      </div>
      <div role="tabpanel" className="min-w-0 rounded-3xl bg-card p-4 ring-1 ring-line sm:p-5">
        <div className="text-[17px] font-semibold">Reações de {nome}</div>
        <motion.div key={quem} tabIndex={0} role="group" aria-label={`Reações de ${nome}`} className="mt-4 flex snap-x gap-2.5 overflow-x-auto pb-1" initial="o" animate="v" variants={{ v: { transition: { staggerChildren: 0.08 } } }}>
          {reacoes.filter((r) => r.persona === quem).map((r) => (
            <motion.a key={r.id} href={comprarReacao(r.id)} variants={{ o: { opacity: 0, x: 30 }, v: { opacity: 1, x: 0 } }} className="cromo relative aspect-[9/16] w-[150px] shrink-0 snap-start overflow-hidden rounded-2xl bg-hover sm:w-[176px] lg:w-[258px]">
              <Clipe video={previa(r.id)} capa={capaDe(r.id)} nome={`${r.title}, ${nome}`} />
              <span className="rodape-card text-[14px]">{r.title}</span>
            </motion.a>
          ))}
        </motion.div>
      </div>
    </div>
  );
}

export default function Reacoes() {
  const { prontos, carteiras, pendente, lido } = useReacoes();
  const minhas = prontos.filter((r) => donaDe(carteiras, r.id)).length;
  const liberado = minhas > 0;
  const passou = usePassou(PLANOS, liberado);
  const vendas = useVendas();
  const chamada = vendas ? `Liberar tudo por ${reais(vendas.preco)}` : "Liberar as reações";
  const temVideo = prontos.length > 0; // sem a API não há vídeo nem capa para mostrar
  useRolagemSuave();

  return (
    <MotionConfig reducedMotion="user">
      <Topo atual="/reacoes" liberado={liberado} acao="Quero as reações" planos={PLANOS} />

      <main className="mx-auto max-w-[1400px] px-4 pt-[calc(92px+var(--sale-h))] pb-24 sm:px-6">
        {liberado ? (
          <section className="estudio" style={{ maxWidth: 1152 }}>
            <p className="selo">{minhas === prontos.length ? "Todas as reações liberadas" : `${minhas} ${minhas === 1 ? "reação liberada" : "reações liberadas"}`}</p>
            <h1>Suas reações estão prontas.<span>Baixe e poste onde quiser.</span></h1>
            <Galeria />
            <CopiaLink pagina="/reacoes" />
            {carteiras.some((c) => c.subscriptionId) && <button className="sair" onClick={() => gerenciaAssinatura(carteiras.find((c) => c.subscriptionId).token).catch((e) => alert(e.message))}>Gerenciar ou cancelar assinatura</button>}
          </section>
        ) : (<>
        <div className="capa">
          <Carrossel itens={intercala(prontos.map((r) => ({ href: comprarReacao(r.id), img: capaDe(r.id) })))} />
          <section className="capa-texto">
            <Manchete linhas={["Crie os vídeos de futebol", "que você jamais conseguiria gravar."]} />
            <div className="mx-auto mt-6 max-w-2xl text-[18px] leading-relaxed text-ink-2">
              <Frases lista={situacoes} />
              <p className="mt-2">Vídeos de torcedores fictícios, gerados por IA, para a sua página de futebol. Pague uma vez e use todos, ou leve só o que quiser.</p>
            </div>

            <Escada vendas={vendas} href={PLANOS} />

            <div className="rostos mt-5">
              {temVideo && personagens.map((p) => <a key={p.id} href={comprarReacao(p.id)} title={p.personaName}><img className="rosto" src={capaDe(p.id)} alt={p.personaName} width="44" height="44" /></a>)}
            </div>

            <div className="group mt-3 flex justify-center"><Escudos /></div>

            <div className="mt-9 flex justify-center">
              <div className="flex w-full max-w-[360px] flex-col gap-3 sm:inline-flex sm:w-auto sm:max-w-none">
                <div className="flex flex-col gap-3 sm:flex-row sm:justify-center">
                  <Botao href={PLANOS}>{chamada}</Botao>
                  <Secundario href="#galeria">Ver todos os vídeos</Secundario>
                </div>
                <a className="link-avulso" href={`${PLANOS}?plano=avulso`}>Ou compre só uma reação, por {reais(oferta.reacoes.avulso)}</a>
              </div>
            </div>

            <div className="mt-6 flex flex-col items-center gap-2">
              <Online />
            </div>
            {pendente && <p className="aviso" role="status">Seu pagamento foi confirmado. As reações ainda estão sendo liberadas: recarregue a página em alguns minutos, sem pagar de novo.</p>}
          </section>
        </div>

        {/* já no primeiro desenho: inseridas depois, empurravam a página. Só somem se a API não tiver vídeo */}
        {(!lido || temVideo) && (<>
          <section id="exemplos" className="scroll-mt-28 pt-36">
            <Titulo a="O lance acabou agora." b="Sua reação já pode sair." />
            <Aparece><p className="mx-auto mt-6 max-w-2xl text-center text-[20px] leading-relaxed text-ink sm:text-[24px]">Escolha a emoção, baixe o vídeo e poste enquanto o jogo ainda é assunto.</p></Aparece>
            <div className="destaque mx-auto mt-8 max-w-5xl">
              <Aparece className="grande cromo relative overflow-hidden rounded-2xl bg-hover ring-1 ring-line">
                <Clipe video={previa("tonho-gol")} capa={capaDe("tonho-gol")} nome="Tonho comemora o gol" style={{ width: "55%" }} />
                <motion.div className="metade corte" initial={{ x: "60%" }} whileInView={{ x: 0 }} viewport={{ once: true }} transition={{ duration: 1.1, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}>
                  <Clipe video={previa("juca-campeao")} capa={capaDe("juca-campeao")} nome="Juca campeão" style={{ left: "38%", width: "62%" }} />
                </motion.div>
                <span className="risco" />
                <span className="rodape-card text-[22px]">Do gol ao título</span>
                <a className="toque" href={comprarReacao("tonho-gol")} aria-label="Comprar a reação Gol!" />
              </Aparece>
              {destaques.map((id, i) => {
                const { title } = reacoes.find((r) => r.id === id);
                return (
                  <Aparece key={id} delay={0.12 * (i + 1)} whileHover={{ y: -10 }} {...inclina} className="menor cromo relative overflow-hidden rounded-2xl bg-hover ring-1 ring-line">
                    <Clipe video={previa(id)} capa={capaDe(id)} nome={title} />
                    <span className="rodape-card text-[15px]">{title}</span>
                    <a className="toque" href={comprarReacao(id)} aria-label={`Comprar a reação ${title}`} />
                  </Aparece>
                );
              })}
            </div>
            <p className="mt-4 text-center text-[13px] text-ink-3">Personagens fictícios, gerados por IA.</p>
          </section>

          <section className="so-grande pt-36">
            <div className="px-4"><Titulo a="Tem reação para tudo" b="que acontece em campo." /></div>
            <Roda cartas={(lido ? prontos : reacoes).slice(0, 18).map((r) => ({ href: comprarReacao(r.id), img: capaDe(r.id), alt: `${r.title}, ${r.personaName}`, legenda: <><b>{r.title}</b><small>{r.personaName}</small></> }))} />
          </section>
        </>)}

        <section id="galeria" className="mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 text-center sm:px-6">
          <Titulo a="A reação já está pronta." b="É só postar." />
          <Galeria curta />
        </section>

        {temVideo && (<>
          <Depoimentos fotos={[capaDe("lurdes-risada"), capaDe("seu-ze-gol-no-fim")]} />

          <section className="so-grande pt-36">
            <Titulo a="Escolha o seu torcedor." b="Ele reage por você." />
            <Personagens />
          </section>
        </>)}

        <section id="preco" className="mx-auto max-w-6xl scroll-mt-24 px-4 pt-36 sm:px-6">
          <Titulo a="Escolha sua jogada." b="Tudo de uma vez ou reação a reação." />
          <div className="escolha" data-compra="">
            <a className="escolha-cartao destaque-passe" href={PLANOS}>
              <small>Acesso Vitalício</small>
              <b>{vendas ? reais(vendas.preco) : "…"}<i> uma vez</i></b>
              <p>As {reacoes.length} reações e as que entrarem depois. Sem mensalidade.</p>
              <span className="btn-shine">Garantir meu acesso</span>
            </a>
            <a className="escolha-cartao" href={`${PLANOS}?plano=avulso`}>
              <small>Reação Avulsa</small>
              <b>{reais(oferta.reacoes.avulso)}<i> o vídeo</i></b>
              <p>Escolha uma ou mais. Pague só o que quiser.</p>
              <span className="btn-shine-light">Escolher reações</span>
            </a>
          </div>
        </section>

        <section className="so-grande px-4 pt-36 pb-10 text-center sm:px-6">
          <Titulo a="Seu próximo viral" b="já tem cara." className="mx-auto max-w-2xl text-[40px] leading-[1.05] font-semibold tracking-[-0.03em] sm:text-[60px]" />
          <div className="mt-9 flex justify-center"><Botao href={PLANOS}>{chamada}</Botao></div>
        </section>
        </>)}

        <Rodape frase="Vídeos de torcedor prontos para a sua página." links={[...(liberado ? [] : [["#galeria", "Todos os vídeos"]]), ["/", "Você no jogo"], [PLANOS, "Acesso Vitalício"], [`${PLANOS}?plano=avulso`, "Reação Avulsa"]]} />
      </main>

      {lido && !liberado && passou && <aside className="barra-mobile" aria-label="Comprar"><Botao href={PLANOS} className="h-12 w-full text-[15px]">{chamada}</Botao></aside>}
    </MotionConfig>
  );
}
