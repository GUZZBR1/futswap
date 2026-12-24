import { SITE } from "./seo";

export default function sitemap() {
  return ["/", "/planos", "/reacoes", "/reacoes/planos"].map((caminho) => ({ url: SITE + caminho }));
}
