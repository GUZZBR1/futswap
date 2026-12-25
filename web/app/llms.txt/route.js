import { catalogo, oferta, reais } from "../config";
import { SITE } from "../seo";

export function GET() {
  return new Response(`# FutSwap

> Site em português que cria vídeos verticais de futebol com IA a partir da foto do cliente.

## Preços (em reais)
- Vídeo avulso: ${reais(oferta.avulso.video)}
- Pacote: ${oferta.pacote.videos} vídeos por ${reais(oferta.pacote.preco)}, pagamento único
- Passe Livre: ${reais(oferta.mensal)} por mês, ${oferta.creditos} vídeos

## Páginas
- [Início](${SITE}/)
- [Preços](${SITE}/planos)

As imagens são geradas por IA e não mostram fatos reais. O FutSwap não é afiliado a clubes, ligas ou jogadores.
`, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
}
