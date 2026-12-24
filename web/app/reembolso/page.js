import Link from "next/link";
import { contato } from "../config";

export const metadata = {
  title: "Política de reembolso | FutSwap",
  description: "Prazo de 7 dias para desistir da compra, o que fazer em caso de falha e como cancelar a assinatura do FutSwap.",
  alternates: { canonical: "/reembolso" },
};

const secoes = [
  ["Desistência em 7 dias", "Você pode desistir de uma compra feita pelo site em até 7 dias, sem precisar explicar o motivo, como prevê o artigo 49 do Código de Defesa do Consumidor. Devolvemos o valor inteiro."],
  ["Falha na geração", "Se uma foto ou um vídeo falhar, o crédito não é gasto e você pode tentar de novo. Se o resultado sair com defeito ou não der para usar, peça um novo crédito ou o dinheiro de volta em até 30 dias."],
  ["Assinatura", "Cancele quando quiser no estúdio, em Gerenciar ou cancelar assinatura. O acesso continua até o fim do mês pago e não há nova cobrança. Nos primeiros 7 dias da assinatura, devolvemos o valor inteiro."],
  ["Como o dinheiro volta", "O reembolso vai para o mesmo meio de pagamento. No cartão, o prazo para aparecer na fatura depende do banco. Depois do reembolso, os créditos e as reações daquela compra deixam de funcionar, e uma assinatura reembolsada é cancelada."],
];

export default function Reembolso() {
  return (
    <main className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
      <Link className="text-[14px] text-ink-2 underline" href="/">Voltar ao FutSwap</Link>
      <h1 className="mt-6 font-semibold" style={{ fontSize: 34, lineHeight: 1.15 }}>Política de reembolso</h1>
      {secoes.map(([titulo, texto]) => (
        <section key={titulo} className="mt-8">
          <h2 className="text-[20px] font-semibold">{titulo}</h2>
          <p className="mt-2 text-[16px] leading-relaxed text-ink-2">{texto}</p>
        </section>
      ))}
      <section className="mt-8">
        <h2 className="text-[20px] font-semibold">Como pedir</h2>
        <p className="mt-2 text-[16px] leading-relaxed text-ink-2">
          {contato ? <>Fale com a gente em <b>{contato}</b> informando a data e o valor da compra.</> : "O canal de atendimento ainda está sendo definido."}
        </p>
      </section>
    </main>
  );
}
