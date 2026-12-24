import localFont from "next/font/local";
import "./ref/chunks/reel.css";
import "./globals.css";

const geist = localFont({ src: "./geist.woff2", weight: "100 900" });

export const metadata = {
  title: "FutSwap: crie os vídeos de futebol que você jamais conseguiria gravar",
  description: "Vídeos, fotos e memes de futebol com IA, prontos para TikTok e Instagram.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="pt-BR" className="h-full" style={{ "--font-geist-sans": geist.style.fontFamily }} data-scroll-behavior="smooth">
      <body className="min-h-full">{children}</body>
    </html>
  );
}
