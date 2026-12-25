import Link from "next/link";
import { contato } from "./config";

// Página de texto corrido: reembolso, termos e privacidade. secoes: [título, texto]
export default function Documento({ titulo, secoes, fim, atualizado }) {
  return (
    <main className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
      <Link className="text-[14px] text-ink-2 underline" href="/">Voltar ao FutSwap</Link>
      <h1 className="mt-6 font-semibold" style={{ fontSize: 34, lineHeight: 1.15 }}>{titulo}</h1>
      {atualizado && <p className="mt-2 text-[14px] text-ink-3">Versão de {atualizado}</p>}
      {[...secoes, fim].map(([nome, texto]) => (
        <section key={nome} className="mt-8">
          <h2 className="text-[20px] font-semibold">{nome}</h2>
          <p className="mt-2 text-[16px] leading-relaxed text-ink-2">{texto}</p>
        </section>
      ))}
      <p className="mt-4 text-[16px] text-ink-2"><b>{contato}</b></p>
    </main>
  );
}
