import { lotes, oferta, reais } from "../config";
import { SITE } from "../seo";

export function GET() {
  return new Response(`# FutSwap

> Site em português que cria vídeos verticais de futebol com IA a partir da foto do cliente, e vende vídeos prontos de reação de torcedores fictícios.

## Preços (em reais)
- Vídeo avulso: ${reais(oferta.avulso.video)}
- Passe Livre: ${reais(oferta.mensal)} por mês, ${oferta.creditos} vídeos
- Reação avulsa: ${reais(oferta.reacoes.avulso)}
- Acesso vitalício a todas as reações: pago uma vez, de ${reais(lotes[0][1])} a ${reais(lotes.at(-1)[1])} conforme o lote de vendas

## Páginas
- [Início](${SITE}/)
- [Preços](${SITE}/planos)
- [Reações prontas](${SITE}/reacoes)
- [Preços das reações](${SITE}/reacoes/planos)

As imagens são geradas por IA e não mostram fatos reais. O FutSwap não é afiliado a clubes, ligas ou jogadores.
`, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
}
