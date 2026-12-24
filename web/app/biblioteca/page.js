import Link from "next/link";
import Galeria from "../galeria";

export default function Biblioteca() {
  return (
    <main className="mx-auto max-w-6xl px-4 pt-10 pb-24 text-center sm:px-6">
      <h1 className="text-[34px] font-semibold tracking-[-0.03em] sm:text-[52px]">Reações de torcedor</h1>
      <p className="mt-3 text-ink-3">Personagens fictícios, gerados por IA. Para a sua página postar.</p>
      <Galeria />
      <p className="sair"><Link href="/">Voltar</Link></p>
    </main>
  );
}
