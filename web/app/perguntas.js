import { oferta, reais } from "./config";
import { DadosEstruturados } from "./seo";

const lista = [
  ["Como criar um vídeo no estádio com IA?", "Envie uma foto sua de rosto visível, escolha a cena, confira a prévia e anime. O vídeo é gerado por inteligência artificial."],
  ["Quanto custa?", `Um vídeo com você custa ${reais(oferta.avulso.video)}. O Passe Livre custa ${reais(oferta.mensal)} por mês e dá ${oferta.creditos} vídeos. Nas reações prontas, o acesso vitalício é pago uma vez e o preço sobe por lote de vendas.`],
  ["Preciso assinar?", "Não. Dá para pagar só uma cena, sem mensalidade."],
  ["Como cancelo a assinatura?", "No estúdio, em Gerenciar ou cancelar assinatura. O acesso continua até o fim do mês pago."],
  ["Posso usar em outro aparelho?", "Sim. No estúdio, copie o seu link de acesso e abra no outro aparelho. Não compartilhe o link: quem o tiver usa suas compras."],
  ["As imagens são reais?", "Não. São criações de inteligência artificial e não mostram fatos que aconteceram. O FutSwap não é afiliado a clubes, ligas ou jogadores."],
];

export default function Perguntas() {
  return (
    <section id="perguntas" className="mx-auto max-w-3xl scroll-mt-24 px-4 pt-36 sm:px-6">
      <h2 className="text-center text-[32px] font-semibold tracking-[-0.02em]">Perguntas frequentes</h2>
      <div className="mt-8 flex flex-col gap-3">
        {lista.map(([p, r]) => (
          <details key={p} className="rounded-2xl bg-card p-4 ring-1 ring-line">
            <summary className="cursor-pointer text-[16px] font-medium">{p}</summary>
            <p className="mt-3 text-[15px] leading-relaxed text-ink-2">{r}</p>
          </details>
        ))}
      </div>
      <DadosEstruturados dados={{ "@type": "FAQPage", mainEntity: lista.map(([name, text]) => ({ "@type": "Question", name, acceptedAnswer: { "@type": "Answer", text } })) }} />
    </section>
  );
}
