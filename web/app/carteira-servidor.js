// Só no servidor: pede à API os créditos de uma compra já confirmada.
// A mesma compra devolve sempre o mesmo token, então webhook e retorno do pagamento podem chamar.
import { oferta } from "./config";

const api = process.env.VIRAL_API_URL;
const chave = process.env.VIRAL_GRANT_KEY;
export const temCreditos = !!(api && chave);

export async function concedeCreditos(compra) {
  const r = await fetch(`${api}/v1/wallets`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Grant-Key": chave },
    body: JSON.stringify({ purchaseId: compra, credits: oferta.creditos }),
  });
  if (!r.ok) throw new Error(`créditos: a API respondeu ${r.status}`);
  return (await r.json()).walletToken;
}
