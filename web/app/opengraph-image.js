import { ImageResponse } from "next/og";

export const alt = "FutSwap: foto e vídeo de futebol com IA";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", padding: 90, background: "#0b0c0a", color: "#fff" }}>
        <div style={{ display: "flex", fontSize: 44, color: "#8a8d85" }}>FutSwap</div>
        <div style={{ display: "flex", fontSize: 84, lineHeight: 1.1, marginTop: 24 }}>Foto e vídeo de futebol com IA</div>
        <div style={{ display: "flex", fontSize: 38, marginTop: 36, color: "#c9ccc4" }}>Envie uma foto e entre no jogo</div>
      </div>
    ),
    size,
  );
}
