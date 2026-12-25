"use client";
import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { copiaLinkDeAcesso, liberaAcesso, recebeLink, recuperaCompra } from "./api-cliente";

// Fica no layout: busca compras pagas que ficaram sem confirmação e, quando o endereço traz um link de acesso,
// guarda as compras dele e recarrega.
export default function AbreLink() {
  const pagina = usePathname(); // trocar de página não remonta o layout: confere de novo
  useEffect(() => {
    if (!location.hash.startsWith("#acesso=")) { recuperaCompra(); return; }
    recebeLink().then((aceitas) => {
      // o estúdio de cenas só abre para quem comprou cenas
      const abre = aceitas.some((c) => c.clips === undefined || c.credits + c.photoCredits > 0);
      if (abre) liberaAcesso();
      if (!aceitas.length) alert("Este link de acesso não vale mais ou está incompleto.");
      history.replaceState(null, "", location.pathname);
      if (abre && location.pathname === "/") location.replace("/estudio"); // links antigos apontam para a inicial
      else location.reload();
    });
  }, [pagina]);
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
