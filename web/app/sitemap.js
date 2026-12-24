import { SITE } from "./seo";

export default function sitemap() {
  return ["/", "/planos", "/reembolso"].map((caminho) => ({ url: SITE + caminho }));
}
