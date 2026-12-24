// Chamadas do navegador à API (mesma origem; ver rewrites em next.config.mjs).
export const CARTEIRA = "futswap-carteira"; // token dos créditos
export const COMPRA = "futswap-compra"; // id da sessão paga que ainda não virou carteira

const TODAS = "futswap-carteiras"; // cada compra é uma carteira; comprar de novo não pode perder a anterior

const carteiras = () => [...new Set([localStorage.getItem(CARTEIRA), ...JSON.parse(localStorage.getItem(TODAS) || "[]")].filter(Boolean))];

export function guardaCarteira(token) {
  localStorage.setItem(TODAS, JSON.stringify([...new Set([...carteiras(), token])]));
  localStorage.setItem(CARTEIRA, token);
}

// uma compra paga sem carteira ainda (API fora na hora): pede de novo. Devolve true se continua pendente
export async function recuperaCompra() {
  const id = localStorage.getItem(COMPRA);
  if (!id) return false;
  const r = await fetch(`/api/checkout?session_id=${id}`).then((x) => x.json()).catch(() => ({}));
  if (!r.walletToken) return true;
  guardaCarteira(r.walletToken);
  localStorage.removeItem(COMPRA);
  return false;
}

// todas as compras deste navegador: { credits, previewsLeft, clips, token }; sem clips = biblioteca inteira
export async function leCarteiras() {
  const lista = await Promise.all(carteiras().map(async (token) => {
    const s = await api("/wallets/me", { headers: { "X-Wallet-Token": token } }).then((r) => r.json()).catch(() => null);
    return s && { ...s, token };
  }));
  return lista.filter(Boolean);
}

// soma os créditos de todas as compras e deixa em uso uma carteira que ainda tenha saldo
export async function saldoTotal() {
  const validas = await leCarteiras();
  if (!validas.length) return null;
  const util = validas.find((s) => s.credits > 0 && s.previewsLeft > 0) || validas.find((s) => s.credits > 0);
  if (util) localStorage.setItem(CARTEIRA, util.token);
  return { credits: validas.reduce((t, s) => t + s.credits, 0) };
}

const cabecalhos = (token) => ({
  "X-Wallet-Token": localStorage.getItem(CARTEIRA) || "",
  ...(token && { Authorization: `Bearer ${token}` }),
});

export async function api(caminho, { token, headers, ...opcoes } = {}) {
  const r = await fetch(`/v1${caminho}`, { ...opcoes, headers: { ...cabecalhos(token), ...headers } }).catch(() => null);
  if (!r) throw new Error("Sem conexão.");
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "O estúdio está indisponível agora.");
  return r;
}

// Arquivos protegidos não abrem direto em <img>/<video>: baixa com o token e devolve um endereço local.
export async function arquivo(caminho, token, headers) {
  const r = await api(caminho.replace(/^\/v1/, ""), { token, headers });
  return URL.createObjectURL(await r.blob());
}
