"use client";
import { useEffect, useState } from "react";
import { copiaLinkDeAcesso, liberaAcesso, recebeLink } from "./api-cliente";

// Fica no layout: quando o endereço traz um link de acesso, guarda as compras e recarrega sem ele.
export default function AbreLink() {
  useEffect(() => {
    if (!location.hash.startsWith("#acesso=")) return;
    recebeLink().then((aceitas) => {
      // o estúdio de cenas só abre para quem comprou cenas
      const abre = aceitas.some((c) => c.clips === undefined || c.credits + c.photoCredits > 0);
      if (abre) liberaAcesso();
      if (!aceitas.length) alert("Este link de acesso não vale mais ou está incompleto.");
      history.replaceState(null, "", location.pathname);
      if (abre && location.pathname === "/") location.replace("/estudio"); // links antigos apontam para a inicial
      else location.reload();
    });
  }, []);
  return null;
}

export function CopiaLink({ pagina = "/estudio" }) {
  const [aviso, setAviso] = useState("");
  const copia = () => copiaLinkDeAcesso(pagina).then(() => setAviso("Link copiado. Guarde com você: quem tiver o link usa suas compras."), () => setAviso("Não foi possível copiar."));
  return (
    <>
      <button className="sair" onClick={copia}>Copiar link para usar em outro aparelho</button>
      {aviso && <p className="ajuda" role="status">{aviso}</p>}
    </>
  );
}
