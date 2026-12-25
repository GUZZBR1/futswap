// Chamadas do navegador à API (mesma origem; ver rewrites em next.config.mjs).
export const CARTEIRA = "futswap-carteira"; // token dos créditos
export const COMPRA = "futswap-compra"; // id da sessão paga que ainda não virou carteira

// Este navegador já comprou: abre o estúdio. Não é controle de acesso, quem cobra é a API.
const ACESSO = "futswap-acesso";
export const leAcesso = () => localStorage.getItem(ACESSO) === "1";
export const liberaAcesso = () => localStorage.setItem(ACESSO, "1");
export const ouveAcesso = (f) => { window.addEventListener("storage", f); return () => window.removeEventListener("storage", f); };

const TODAS = "futswap-carteiras"; // cada compra é uma carteira; comprar de novo não pode perder a anterior

// valor estragado no navegador não pode travar o estúdio de quem já pagou
const guardadas = () => { try { const l = JSON.parse(localStorage.getItem(TODAS) || "[]"); return Array.isArray(l) ? l : []; } catch { return []; } };
const carteiras = () => [...new Set([localStorage.getItem(CARTEIRA), ...guardadas()].filter(Boolean))];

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

// soma as compras e deixa em uso uma carteira com saldo para o que vai ser criado
export async function saldoTotal(video = false) {
  const validas = await leCarteiras();
  if (!validas.length) return null;
  const tem = (s) => s.credits + (video ? 0 : s.photoCredits) > 0;
  const util = validas.find((s) => tem(s) && s.previewsLeft > 0) || validas.find(tem);
  if (util) localStorage.setItem(CARTEIRA, util.token);
  return {
    credits: validas.reduce((t, s) => t + s.credits + s.photoCredits, 0),
    assinatura: validas.find((s) => s.subscriptionId)?.token,
  };
}

// Sem login: o link leva as compras deste navegador para outro aparelho. Vai no "#", que não chega ao servidor.
export async function copiaLinkDeAcesso(pagina) {
  await navigator.clipboard.writeText(`${location.origin}${pagina}#acesso=${carteiras().join(",")}`);
}

// abre o link de acesso: guarda só os tokens que a API reconhece. Devolve as carteiras aceitas
export async function recebeLink() {
  const tokens = location.hash.match(/^#acesso=([a-f0-9,]+)$/)?.[1].split(",").filter((t) => t.length === 64).slice(0, 20) || [];
  if (!tokens.length) return [];
  const lidas = await Promise.all(tokens.map((t) => fetch("/v1/wallets/me", { headers: { "X-Wallet-Token": t } }).then((r) => (r.ok ? r.json().then((s) => ({ ...s, token: t })) : null)).catch(() => null)));
  const aceitas = lidas.filter(Boolean);
  aceitas.forEach((s) => guardaCarteira(s.token));
  return aceitas;
}

// portal do Stripe: trocar o cartão ou cancelar
export async function gerenciaAssinatura(token) {
  const r = await fetch("/api/portal", { method: "POST", body: JSON.stringify({ token }) }).then((x) => x.json()).catch(() => ({ erro: "Sem conexão." }));
  if (!r.url) throw new Error(r.erro);
  location.assign(r.url);
}

const cabecalhos = (token) => ({
  "X-Wallet-Token": localStorage.getItem(CARTEIRA) || "",
  ...(token && { Authorization: `Bearer ${token}` }),
});

export async function api(caminho, { token, headers, ...opcoes } = {}) {
  const r = await fetch(`/v1${caminho}`, { ...opcoes, headers: { ...cabecalhos(token), ...headers } }).catch(() => null);
  if (!r) throw Object.assign(new Error("Sem conexão. Tente de novo."), { semResposta: true });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "O estúdio está indisponível agora.");
  return r;
}

// Arquivos protegidos não abrem direto em <img>/<video>: baixa com o token e devolve um endereço local.
export async function arquivo(caminho, token, headers) {
  const r = await api(caminho.replace(/^\/v1/, ""), { token, headers });
  return URL.createObjectURL(await r.blob());
}
