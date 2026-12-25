import { SITE } from "./seo";

export default function sitemap() {
  return ["/", "/planos", "/reembolso", "/termos", "/privacidade"].map((caminho) => ({ url: SITE + caminho }));
}
