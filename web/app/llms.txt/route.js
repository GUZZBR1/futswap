import { oferta, reais } from "../config";
import { SITE } from "../seo";

export function GET() {
  return new Response(`# FutSwap

> Site em português que cria fotos e vídeos verticais de futebol com IA a partir da foto do cliente, e vende vídeos prontos de reação de torcedores fictícios.

## Preços (em reais)
- Foto avulsa: ${reais(oferta.avulso.foto)}
- Vídeo avulso: ${reais(oferta.avulso.video)}
- Passe Livre: ${reais(oferta.mensal)} por mês, ${oferta.creditos} fotos ou vídeos
- Reação avulsa: ${reais(oferta.reacoes.avulso)}
- Passe Reações: ${reais(oferta.reacoes.mensal)} por mês

## Páginas
- [Início](${SITE}/)
- [Preços](${SITE}/planos)
- [Reações prontas](${SITE}/reacoes)
- [Preços das reações](${SITE}/reacoes/planos)

As imagens são geradas por IA e não mostram fatos reais. O FutSwap não é afiliado a clubes, ligas ou jogadores.
`, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
}
