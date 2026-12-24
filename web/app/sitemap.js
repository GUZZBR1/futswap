import { SITE } from "./seo";

export default function sitemap() {
  return ["/", "/planos", "/reacoes", "/reacoes/planos", "/reembolso"].map((caminho) => ({ url: SITE + caminho }));
}
