import Documento from "../documento";

export const metadata = {
  title: "Política de privacidade | FutSwap",
  description: "O que o FutSwap faz com a sua foto, por quanto tempo guarda e como pedir para apagar.",
  alternates: { canonical: "/privacidade" },
};

const secoes = [
  ["Quem cuida dos seus dados", "A Spyglass, responsável pelo FutSwap."],
  ["O que recebemos", "A foto que você envia, o time, a cena e os detalhes que você escreve. No pagamento, o Stripe recebe os dados do cartão e o seu e-mail; o número do cartão não passa pelos nossos servidores."],
  ["Para que usamos a foto", "Só para criar o vídeo que você pediu. O sistema localiza o rosto, descreve traços como cabelo, barba, óculos e idade aparente, e compara a foto com a imagem criada para escolher a mais parecida. Essa descrição e essa comparação não são guardadas. Não usamos a sua foto para treinar modelos nem para anúncios, e não vendemos os seus dados."],
  ["Sua autorização", "Usamos a foto porque você a envia e pede o vídeo. Você pode desistir a qualquer momento apagando o vídeo no estúdio ou escrevendo para a gente."],
  ["Por quanto tempo", "Foto, imagem, vídeo e detalhes escritos são apagados dos nossos servidores em até 24 horas depois do pedido, ou na hora se você apagar o vídeo no estúdio. Fica só o registro do pedido e da compra: data, cena, time, situação e um código que identifica o arquivo da foto, mas não permite vê-la."],
  ["Quem mais participa", "Vercel (site), Railway (servidor), Modal (criação da imagem e do vídeo), Groq (só os detalhes escritos, nunca a foto) e Stripe (pagamento). Essas empresas podem processar dados fora do Brasil, inclusive nos Estados Unidos, e manter cópias técnicas pelo prazo delas."],
  ["Neste navegador", "Guardamos aqui o seu acesso, o time escolhido e a lista dos vídeos do dia, para o estúdio funcionar."],
  ["Menores de 18 anos", "O FutSwap não é para menores. Se uma foto de criança ou adolescente foi enviada, escreva para a gente e apagamos."],
  ["Seus direitos", "Pela Lei Geral de Proteção de Dados você pode pedir para saber o que temos, corrigir, apagar e retirar a autorização. Também pode reclamar à Autoridade Nacional de Proteção de Dados."],
];

export default function Privacidade() {
  return <Documento titulo="Política de privacidade" atualizado="24/12/2026" secoes={secoes} fim={["Como pedir", "Para qualquer pedido sobre os seus dados, escreva para:"]} />;
}
