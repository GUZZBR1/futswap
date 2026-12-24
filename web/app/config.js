// Edite aqui.
export const oferta = {
  // true = a página mostra números de exemplo, com o aviso "números de exemplo".
  // Antes de publicar, coloque false e preencha "vendidos" com o número real.
  demo: true,
  vendidos: 117,
  online: 4, // usado só no demo; fora dele a página conta os visitantes de verdade
  creditos: 5, // por mês no Passe Livre; 1 crédito = 1 foto ou 1 vídeo. No avulso, cada item vale 1 crédito
  mensal: 29, // preço de exemplo do Passe Livre, por mês
  avulso: { foto: 19, video: 39 }, // preços de exemplo de uma cena no plano individual
};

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
export const formatos = [["foto", "Foto"], ["video", "Vídeo"]];
// cada item comprado é "cena:time:formato"
export const imagemDe = (item) => { const [c, v] = item.split(":"); return `/cenas/${v}/${c}.jpg`; };
export const miniatura = (url) => url.replace("/cenas/", "/cenas/mini/");
export const precoDe = (item) => oferta.avulso[item.split(":")[2]];
export const somaDe = (itens) => itens.reduce((t, i) => t + precoDe(i), 0);
export const itemValido = (item) => catalogo.some((c) => clubes.some(([v]) => formatos.some(([f]) => `${c.id}:${v}:${f}` === item)));

export const beneficios = [`${oferta.creditos} créditos por mês: cada um vira uma foto ou um vídeo`, "Prévia antes de animar", "Reações prontas da biblioteca", "Vídeos em 9:16 sem marca d'água", "Celular e computador"];
