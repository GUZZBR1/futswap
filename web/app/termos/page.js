import Documento from "../documento";

export const metadata = {
  title: "Termos de uso | FutSwap",
  description: "As regras para criar vídeos de futebol com a sua foto no FutSwap.",
  alternates: { canonical: "/termos" },
};

// Mudou o texto? Troque a versão aqui, em TERMOS (compositor.js) e em TERMS_VERSION (api/main.py).
const secoes = [
  ["O que é o FutSwap", "Um serviço da Spyglass que usa inteligência artificial para criar vídeos curtos de futebol a partir de uma foto sua. As cenas são inventadas: nada do que aparece aconteceu de verdade."],
  ["A foto precisa ser sua", "Envie só uma foto sua, e só se você tiver 18 anos ou mais. Não envie foto de outra pessoa, de famosos nem de crianças. Podemos recusar a foto se o rosto não aparecer ou se a pessoa parecer menor de idade."],
  ["O que não pode", "Não use o FutSwap para nudez, conteúdo sexual, violência, ódio, golpe, humilhação ou para fazer alguém acreditar que a cena é real. Conferimos os detalhes escritos, a foto e a imagem criada, e recusamos o que descumprir estas regras."],
  ["O resultado", "A inteligência artificial erra: rosto, mãos, camisa e escudo podem sair diferentes do esperado. Se o arquivo vier com defeito, vale a política de reembolso."],
  ["O vídeo é seu", "Você pode guardar e postar o vídeo nas suas redes. Diga que foi feito com inteligência artificial. Não use para vender ou anunciar produtos: nomes, escudos e camisas de clubes pertencem aos seus donos, e o FutSwap não é ligado a nenhum clube."],
  ["Créditos e pagamento", "Cada vídeo usa um crédito. Se a geração falhar ou for recusada, o crédito volta. O Passe Livre é cobrado todo mês até você cancelar no estúdio, e os créditos dele não acumulam de um mês para o outro."],
  ["Seu acesso", "Não há senha: o acesso fica guardado neste navegador e no link de acesso. Quem tiver esse link usa os seus créditos, então não compartilhe."],
  ["Baixe em 24 horas", "O vídeo fica disponível por 24 horas e depois é apagado. Não conseguimos recuperar um vídeo apagado."],
  ["Seus direitos", "Estes termos seguem as leis do Brasil e não retiram nenhum direito previsto no Código de Defesa do Consumidor."],
];

export default function Termos() {
  return <Documento titulo="Termos de uso" atualizado="24/12/2026" secoes={secoes} fim={["Fale com a gente", "Dúvidas e problemas com o serviço:"]} />;
}
