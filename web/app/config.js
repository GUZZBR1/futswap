// Edite aqui.
export const oferta = {
  // true = a página mostra números de exemplo, com o aviso "números de exemplo".
  // Antes de publicar, coloque false e preencha "vendidos" com o número real.
  demo: true,
  vendidos: 117,
  online: 4, // usado só no demo; fora dele a página conta os visitantes de verdade
  precos: [49, 70, 97, 147, 197, 247, 297, 397, 497],
  vagas: [10, 10, 100, 30, 30, 30, 30, 30], // vagas por faixa (a última não acaba)
};

// Faixa de preço atual a partir do total vendido (usada na página e na cobrança)
export function faixaDe(vendidos) {
  let soma = 0;
  for (let i = 0; i < oferta.vagas.length; i++) {
    soma += oferta.vagas[i];
    if (vendidos < soma) return { atual: i, restam: soma - vendidos };
  }
  return { atual: oferta.precos.length - 1, restam: null };
}

export const beneficios = ["Todas as cenas da biblioteca", "Cenas novas toda semana", "Vídeos em 9:16 sem marca d'água", "Celular e computador"];
