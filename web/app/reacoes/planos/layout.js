import { oferta, reais } from "../../config";
import { DadosEstruturados, SITE, oferece } from "../../seo";

export const metadata = {
  title: "Preços dos vídeos de reação de torcedor | FutSwap",
  description: `Reação avulsa por ${reais(oferta.reacoes.avulso)} ou todas as reações por ${reais(oferta.reacoes.mensal)} por mês.`,
  alternates: { canonical: "/reacoes/planos" },
};

const produto = {
  "@type": "Product",
  name: "FutSwap Reações: vídeos de torcedor",
  description: metadata.description,
  image: `${SITE}/opengraph-image`,
  brand: { "@type": "Brand", name: "FutSwap" },
  offers: [oferece("Reação avulsa", oferta.reacoes.avulso, "/reacoes/planos?plano=avulso"), oferece("Passe Reações mensal", oferta.reacoes.mensal, "/reacoes/planos")],
};

export default function Layout({ children }) {
  return <><DadosEstruturados dados={produto} />{children}</>;
}
