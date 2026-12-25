import Documento from "../documento";

export const metadata = {
  title: "Política de reembolso | FutSwap",
  description: "Quando há reembolso, o que fazer em caso de defeito e como cancelar a assinatura do FutSwap.",
  alternates: { canonical: "/reembolso" },
};

const secoes = [
  ["Depois de gerar ou baixar, não há reembolso", "Cada vídeo é feito na hora, só para você. Depois que você gera um vídeo, ou baixa uma reação, aquela compra não é reembolsada: o arquivo já é seu."],
  ["Se você ainda não usou", "Sem nada gerado nem baixado, peça em até 7 dias depois da compra e devolvemos o valor inteiro."],
  ["Se der defeito", "Se a geração falhar, o crédito não é gasto e você pode tentar de novo. Se o arquivo entregue vier com defeito ou não der para usar, peça em até 30 dias um novo crédito ou o dinheiro de volta."],
  ["Assinatura", "Cancele quando quiser no estúdio, em Gerenciar ou cancelar assinatura. O acesso continua até o fim do mês pago e não há nova cobrança. Mês em que você já gerou ou baixou algo não é reembolsado."],
  ["Como o dinheiro volta", "O reembolso vai para o mesmo meio de pagamento. No cartão, o prazo para aparecer na fatura depende do banco. Depois do reembolso, os créditos e as reações daquela compra deixam de funcionar, e uma assinatura reembolsada é cancelada."],
  ["Seus direitos", "Esta política não retira nenhum direito previsto no Código de Defesa do Consumidor."],
];

export default function Reembolso() {
  return <Documento titulo="Política de reembolso" secoes={secoes} fim={["Como pedir", "Informe a data e o valor da compra em:"]} />;
}
