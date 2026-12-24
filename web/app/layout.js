import localFont from "next/font/local";
import "./ref/chunks/reel.css";
import "./globals.css";
import AbreLink from "./acesso";
import { DadosEstruturados, SITE } from "./seo";

const geist = localFont({ src: "./geist.woff2", weight: "100 900" });

export const metadata = {
  metadataBase: new URL(SITE),
  title: "Foto e vídeo de futebol com IA a partir da sua foto | FutSwap",
  description: "Envie uma foto e a IA coloca você no estádio. Fotos e vídeos verticais para Instagram e TikTok, com prévia antes de animar.",
  alternates: { canonical: "/" },
  openGraph: { type: "website", locale: "pt_BR", siteName: "FutSwap" },
  twitter: { card: "summary_large_image" },
};

const marca = {
  "@graph": [
    { "@type": "Organization", "@id": `${SITE}/#org`, name: "FutSwap", url: SITE, logo: `${SITE}/apple-icon.png` },
    { "@type": "WebSite", "@id": `${SITE}/#site`, name: "FutSwap", url: SITE, inLanguage: "pt-BR", publisher: { "@id": `${SITE}/#org` } },
  ],
};

export default function RootLayout({ children }) {
  return (
    <html lang="pt-BR" className="h-full" style={{ "--font-geist-sans": geist.style.fontFamily }} data-scroll-behavior="smooth">
      <body className="min-h-full"><DadosEstruturados dados={marca} />{children}<AbreLink /></body>
    </html>
  );
}
