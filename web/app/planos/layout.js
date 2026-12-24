import { oferta, reais } from "../config";
import { DadosEstruturados, SITE, oferece } from "../seo";

export const metadata = {
  title: "Preços de foto e vídeo de futebol com IA | FutSwap",
  description: `Foto avulsa por ${reais(oferta.avulso.foto)}, vídeo por ${reais(oferta.avulso.video)} ou Passe Livre com ${oferta.creditos} criações por ${reais(oferta.mensal)} por mês.`,
  alternates: { canonical: "/planos" },
};

const produto = {
  "@type": "Product",
  name: "FutSwap: foto e vídeo de futebol com IA",
  description: metadata.description,
  image: `${SITE}/opengraph-image`,
  brand: { "@type": "Brand", name: "FutSwap" },
  offers: [oferece("Foto avulsa", oferta.avulso.foto, "/planos?plano=avulso"), oferece("Vídeo avulso", oferta.avulso.video, "/planos?plano=avulso"), oferece("Passe Livre mensal", oferta.mensal, "/planos")],
};

export default function Layout({ children }) {
  return <><DadosEstruturados dados={produto} />{children}</>;
}
