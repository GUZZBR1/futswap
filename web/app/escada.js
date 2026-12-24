"use client";
// Gráfico dos lotes do acesso vitalício. Tudo aqui vem de vendas confirmadas: não há número de exemplo.
import { useEffect, useState } from "react";
import { loteAtual, lotes, oferta, reais } from "./config";

// null enquanto carrega ou se a API não responder: sem contagem não se mostra preço nem vagas
export function useVendas() {
  const [vendidos, setVendidos] = useState(null);
  useEffect(() => {
    let vivo = true;
    fetch("/v1/sales").then((r) => (r.ok ? r.json() : null))
      .then((v) => { if (vivo && v) setVendidos(oferta.demo ? v.test : v.live); })
      .catch(() => {});
    return () => { vivo = false; };
  }, []);
  return vendidos === null ? null : { vendidos, ...loteAtual(vendidos) };
}

const maior = lotes.at(-1)[1];

export default function Escada({ vendas, href }) {
  const Caixa = href ? "a" : "div";
  return (
    <Caixa className="escada" href={href}>
      {vendas && (<>
        <p className="escada-topo">
          <b>{Number.isFinite(vendas.restam) ? `${vendas.restam === 1 ? "Resta 1 vaga" : `Restam ${vendas.restam} vagas`} a ${reais(vendas.preco)}` : `Acesso vitalício por ${reais(vendas.preco)}`}</b>
          {vendas.proximo && <span>depois, {reais(vendas.proximo)}</span>}
        </p>
        <ol aria-label="Preço do acesso vitalício por lote">
          {lotes.map(([, preco], i) => (
            <li key={preco} data-lote={i < vendas.i ? "esgotado" : i === vendas.i ? "agora" : "depois"} style={{ "--alta": preco / maior }}>
              <b>{reais(preco).replace(",90", "")}</b>
              <i />
              <small>{i < vendas.i ? "esgotado" : i === vendas.i ? "agora" : "depois"}</small>
            </li>
          ))}
        </ol>
        {vendas.vendidos > 0 && <p className="escada-rodape">{vendas.vendidos === 1 ? "1 acesso vendido" : `${vendas.vendidos} acessos vendidos`}</p>}
      </>)}
    </Caixa>
  );
}
