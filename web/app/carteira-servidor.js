// Só no servidor: fala com a API sobre compras já confirmadas pelo Stripe.
// A mesma compra devolve sempre o mesmo token, então webhook e retorno do pagamento podem chamar.
import { ehClipe } from "./config";

const api = process.env.VIRAL_API_URL;
const chave = process.env.VIRAL_GRANT_KEY;
export const temCreditos = !!(api && chave);

async function chama(caminho, corpo) {
  if (!temCreditos) throw new Error("créditos: VIRAL_API_URL ou VIRAL_GRANT_KEY ausente");
  const r = await fetch(`${api}/v1${caminho}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Grant-Key": chave },
    body: JSON.stringify(corpo),
  });
  if (!r.ok) throw new Error(`créditos: a API respondeu ${r.status}`);
  return r.status === 204 ? null : r.json();
}

// sessao: a sessão do Checkout. Assinatura é identificada por ela mesma, para renovar e cancelar.
export async function concedeCreditos({ id, subscription, metadata }) {
  // compra avulsa traz os itens e libera só as reações compradas; um passe libera a biblioteca inteira
  const itens = Object.keys(metadata).filter((k) => /^itens\d+$/.test(k)).flatMap((k) => metadata[k].split(","));
  const clips = itens.length ? itens.filter(ehClipe).map((i) => i.slice(6)) : null;
  const fotos = itens.filter((i) => !ehClipe(i) && i.endsWith(":foto")).length; // crédito de foto não vira vídeo
  const purchaseId = typeof subscription === "string" ? subscription : subscription?.id || id;
  const r = await chama("/wallets", { purchaseId, credits: Number(metadata.creditos) - fotos, photoCredits: fotos, clips });
  return r.walletToken;
}

export const renovaCreditos = (purchaseId, periodId, credits) => chama("/wallets/renew", { purchaseId, periodId, credits });
export const encerraCreditos = (purchaseId) => chama("/wallets/revoke", { purchaseId });
