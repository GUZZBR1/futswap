import templates from "./templates.json"; // gerado por `python -m harness.library export`

// Com chave de produção da Stripe (pk_live_) nenhum número ou depoimento de exemplo aparece.
const vendendo = Boolean(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY?.startsWith("pk_live_"));

// Cenas que a API sabe gerar, por "cena:formato". O que não está aqui não é vendido com dinheiro de verdade.
export const experiencias = {
  "gol:foto": "gol-no-estadio",
  "arquibancada:foto": "selfie-na-arquibancada",
  "chute:foto": "chute-no-gramado",
  "reacao:video": "reacao-irritada",
};

// Edite aqui.
export const oferta = {
  // true = a página mostra visitantes e depoimentos de exemplo, com aviso.
  demo: !vendendo,
  online: 4, // usado só no demo; fora dele a página conta os visitantes de verdade
  creditos: 3, // vídeos por mês no Passe Livre. No avulso, cada vídeo vale 1 crédito
  // Preços calculados em docs/precos.md: mudou um valor aqui, o checkout e a página mudam juntos.
  mensal: 49.9, // Passe Livre, por mês
  avulso: { video: 34.9 }, // um vídeo no plano individual
  reacoes: { avulso: 14.9 }, // uma reação; a biblioteca toda é o acesso vitalício, abaixo
};

// Acesso vitalício à biblioteca: o preço sobe quando as vagas do lote acabam. [vagas, preço]; o último não tem limite.
// A contagem é de vendas confirmadas, lida de /v1/sales, e o checkout cobra o lote do momento.
export const lotes = [[10, 39.9], [20, 59.9], [30, 79.9], [50, 99.9], [Infinity, 129.9]];
export function loteAtual(vendidos) {
  let antes = 0;
  const i = lotes.findIndex(([vagas]) => vendidos < (antes += vagas));
  return { i, preco: lotes[i][1], restam: antes - vendidos, proximo: lotes[i + 1]?.[1] };
}

// e-mail ou WhatsApp do atendimento, mostrado na política de reembolso. Preencher antes de vender.
export const contato = "";

export const reais = (v) => `R$${v.toFixed(2).replace(".", ",")}`;

export const clubes = [["flamengo", "Flamengo"], ["corinthians", "Corinthians"], ["palmeiras", "Palmeiras"], ["saopaulo", "São Paulo"], ["santos", "Santos"], ["gremio", "Grêmio"]];
export const cenas = [
  { id: "estadio", nome: "De torcedor a jogador", tipo: "Entrada em campo" },
  { id: "casa", nome: "Ídolo na sua casa", tipo: "Churrasco" },
  { id: "contratacao", nome: "Anúncio de contratação", tipo: "Mercado da bola" },
  { id: "campeao", nome: "Campeão por um dia", tipo: "Final" },
];
// plano individual: cada cena vende como foto e/ou vídeo
export const catalogo = [
  { id: "camisa", nome: "Você com a camisa do seu time" },
  { id: "gol", nome: "Gol no estádio" },
  { id: "arquibancada", nome: "Selfie na arquibancada" },
  { id: "chute", nome: "Chute no gramado" },
  ...cenas,
  { id: "comemoracao", nome: "Comemoração" },
  { id: "reacao", nome: "Reação irritada" },
  { id: "parabens", nome: "Parabéns de craque" },
];
export const formatos = [["video", "Vídeo"]];
export const reacoes = templates;
// cada item comprado é "cena:time:formato" ou, na página de reações, "clipe:id"
export const ehClipe = (item) => String(item).startsWith("clipe:");
const clipeDe = (item) => templates.find((t) => `clipe:${t.id}` === item);
export const capaDe = (id) => `/v1/library/${id}/poster`;
export const imagemDe = (item) => { const [c, v] = item.split(":"); return ehClipe(item) ? capaDe(v) : `/cenas/${v}/${c}.jpg`; };
export const miniatura = (url) => url.replace(/^\/cenas\/(.*)\.jpg$/, "/cenas/mini/$1.webp");
export const precoDe = (item) => (ehClipe(item) ? oferta.reacoes.avulso : oferta.avulso[item.split(":")[2]]);
export const somaDe = (itens) => itens.reduce((t, i) => t + precoDe(i), 0);
export const itemValido = (item) => Boolean(clipeDe(item)) || catalogo.some((c) => clubes.some(([v]) => formatos.some(([f]) => `${c.id}:${v}:${f}` === item)));

// demonstração em vídeo de uma cena; as que ainda não têm a sua mostram a entrada em campo
export const exemploDe = (id) => cenas.find((c) => c.id === id) || cenas[0];
// nome e detalhe de um item, para o resumo do pagamento
export const nomeDe = (item) => {
  const clipe = clipeDe(item);
  if (clipe) return [clipe.title, `Vídeo · ${clipe.personaName}`];
  const [c, v, f] = item.split(":");
  return [catalogo.find((x) => x.id === c).nome, `${formatos.find(([x]) => x === f)[1]} · ${clubes.find(([x]) => x === v)[1]}`];
};

export const beneficiosReacoes = [`As ${templates.length} reações liberadas para baixar`, "As reações que entrarem depois também", "Baixe quantas vezes quiser", "Vídeos em 9:16, prontos para postar", "Celular e computador"];
export const beneficios = [`${oferta.creditos} vídeos por mês, você escolhe`, "Prévia antes de animar", "Reações prontas da biblioteca", "Vídeos em 9:16 sem marca d'água", "Celular e computador"];
