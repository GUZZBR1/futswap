// Endereço público: trocar aqui (ou SITE_URL) quando houver domínio próprio.
export const SITE = process.env.SITE_URL || "https://futswap.vercel.app";

// "<" escapado para o JSON não fechar o <script>
export function DadosEstruturados({ dados }) {
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify({ "@context": "https://schema.org", ...dados }).replace(/</g, "\\u003c") }} />;
}

export const oferece = (nome, preco, caminho) => ({ "@type": "Offer", name: nome, price: preco.toFixed(2), priceCurrency: "BRL", availability: "https://schema.org/InStock", url: SITE + caminho });
