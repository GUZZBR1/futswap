// Chamadas do navegador à API (mesma origem; ver rewrites em next.config.mjs).
export const CARTEIRA = "futswap-carteira"; // token dos créditos
export const COMPRA = "futswap-compra"; // id da sessão paga, para buscar o token de novo se preciso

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
export async function arquivo(caminho, token) {
  const r = await api(caminho.replace(/^\/v1/, ""), { token });
  return URL.createObjectURL(await r.blob());
}
