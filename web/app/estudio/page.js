"use client";
import { useSyncExternalStore } from "react";
import { MotionConfig } from "motion/react";
import { leAcesso, ouveAcesso } from "../api-cliente";
import Compositor from "../compositor";
import { Topo } from "../pecas";

export default function Estudio() {
  const liberado = useSyncExternalStore(ouveAcesso, leAcesso, () => null); // null = ainda no servidor
  return (
    <MotionConfig reducedMotion="user">
      <Topo casa="/" destino="/planos" acao={liberado === false ? "Quero o FutSwap" : "Comprar mais"} />
      <main className="mx-auto max-w-[1400px] px-4 pt-[calc(92px+var(--sale-h))] pb-24 sm:px-6">
        {liberado && <Compositor />}
        {liberado === false && (
          <section className="estudio">
            <h1>O seu estúdio abre depois da compra.<span>Já comprou em outro aparelho? Abra aqui o seu link de acesso.</span></h1>
            <a className="btn-shine gira-botao" style={{ maxWidth: 320, marginInline: "auto" }} href="/planos">Ver os planos</a>
          </section>
        )}
      </main>
    </MotionConfig>
  );
}
