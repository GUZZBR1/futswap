import Stripe from "stripe";
import { concedeCreditos, temCreditos } from "../../carteira-servidor";
import { clubes, ehClipe, formatos, itemValido, oferta } from "../../config";

const chave = process.env.STRIPE_SECRET_KEY;
const publica = process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY;
const stripe = chave && publica ? new Stripe(chave) : null;
// Sem chaves, a compra é simulada. Nunca em produção na Vercel.
const podeSimular = !stripe && process.env.VERCEL_ENV !== "production";

export async function POST(request) {
  const corpo = await request.json().catch(() => ({}));
  const itens = Array.isArray(corpo?.itens) ? [...new Set(corpo.itens)] : null; // null = assinatura do Passe Livre
  // um time por cena e formato: repetido não entra
  const semRepetir = itens && new Set(itens.map((i) => String(i).replace(/:[^:]*:/, ":"))).size === itens.length;
  const linha = (itens ? itens.some(ehClipe) : corpo?.linha === "reacoes") ? "reacoes" : "cenas"; // cada página vende uma linha
  if (itens && linha === "reacoes" && !itens.every(ehClipe)) return Response.json({ erro: "Compre cenas e reações separadas." }, { status: 400 });
  if (itens && !(itens.length && itens.every(itemValido) && semRepetir)) return Response.json({ erro: "Cena inválida." }, { status: 400 });
  const time = itens || linha === "reacoes" ? null : clubes.find(([v]) => v === corpo?.time)?.[0]; // o Passe Livre é de um time só
  if (!itens && !time && linha === "cenas") return Response.json({ erro: "Escolha o seu time." }, { status: 400 });
  // reação pronta não gasta crédito, então também não dá
  const creditos = linha === "reacoes" ? 0 : itens ? itens.length : oferta.creditos;
  // cada campo de metadata aceita até 500 caracteres: os itens vão em blocos de 10
  const metadata = { creditos, linha, ...(itens ? Object.fromEntries(Array.from({ length: Math.ceil(itens.length / 10) }, (_, k) => [`itens${k}`, itens.slice(k * 10, k * 10 + 10).join(",")])) : time && { time }) };
  if (podeSimular) {
    // Créditos de graça só no computador de quem desenvolve, nunca num build publicado.
    const local = process.env.NODE_ENV !== "production" && temCreditos;
    const walletToken = local ? await concedeCreditos({ id: `sim_${crypto.randomUUID()}`, metadata }).catch(() => null) : null;
    return Response.json({ simulado: true, walletToken });
  }
  if (!stripe) return Response.json({ erro: "Pagamento não configurado." }, { status: 503 });
  const origem = process.env.SITE_URL || new URL(request.url).origin;
  try {
    // O preço sai do servidor: nada vindo do navegador entra na cobrança.
    const sessao = await stripe.checkout.sessions.create({
      mode: itens ? "payment" : "subscription",
      ui_mode: "embedded_page",
      redirect_on_completion: "if_required",
      return_url: `${origem}${linha === "reacoes" ? "/reacoes" : ""}/planos?session_id={CHECKOUT_SESSION_ID}`,
      locale: "pt-BR",
      integration_identifier: "futswap_landing_qkzmvtra",
      line_items: linha === "reacoes"
        ? [itens
          ? { quantity: itens.length, price_data: { currency: "brl", unit_amount: Math.round(oferta.reacoes.avulso * 100), product_data: { name: "FutSwap, reação avulsa" } } }
          : { quantity: 1, price_data: { currency: "brl", unit_amount: Math.round(oferta.reacoes.mensal * 100), recurring: { interval: "month" }, product_data: { name: "FutSwap, Passe Reações mensal" } } }]
        : itens
        ? formatos.map(([f, nome]) => ({ quantity: itens.filter((i) => i.endsWith(`:${f}`)).length, price_data: { currency: "brl", unit_amount: Math.round(oferta.avulso[f] * 100), product_data: { name: `FutSwap, ${nome.toLowerCase()} avulso` } } })).filter((l) => l.quantity)
        : [{ quantity: 1, price_data: { currency: "brl", unit_amount: Math.round(oferta.mensal * 100), recurring: { interval: "month" }, product_data: { name: "FutSwap, Passe Livre mensal" } } }],
      metadata,
      // a renovação e o cancelamento chegam pela assinatura, não pela sessão
      ...(!itens && { subscription_data: { metadata } }),
    });
    return Response.json({ clientSecret: sessao.client_secret, id: sessao.id });
  } catch (e) {
    console.error("checkout:", e.message);
    return Response.json({ erro: "Não foi possível abrir o pagamento." }, { status: 502 });
  }
}

export async function GET(request) {
  const id = new URL(request.url).searchParams.get("session_id");
  if (!stripe || !id?.startsWith("cs_")) return Response.json({ pago: false }, { status: 400 });
  try {
    const s = await stripe.checkout.sessions.retrieve(id);
    const pago = s.payment_status === "paid";
    // Se a API estiver fora, o pagamento continua confirmado; o navegador pede o token de novo depois.
    const walletToken = pago && temCreditos && s.metadata?.linha ? await concedeCreditos(s).catch((e) => (console.error(e.message), null)) : null;
    return Response.json({ pago, status: s.status, walletToken });
  } catch {
    return Response.json({ pago: false }, { status: 404 });
  }
}
