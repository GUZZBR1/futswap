import Stripe from "stripe";
import { concedeCreditos, temCreditos } from "../../carteira-servidor";
import { faixaDe, oferta } from "../../config";

const chave = process.env.STRIPE_SECRET_KEY;
const publica = process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY;
const stripe = chave && publica ? new Stripe(chave) : null;
// Sem chaves, a compra é simulada. Nunca em produção na Vercel.
const podeSimular = !stripe && process.env.VERCEL_ENV !== "production";

export async function POST(request) {
  if (podeSimular) {
    // Créditos de graça só no computador de quem desenvolve, nunca num build publicado.
    const local = process.env.NODE_ENV !== "production" && temCreditos;
    const walletToken = local ? await concedeCreditos(`sim_${crypto.randomUUID()}`).catch(() => null) : null;
    return Response.json({ simulado: true, walletToken });
  }
  if (!stripe) return Response.json({ erro: "Pagamento não configurado." }, { status: 503 });
  const origem = process.env.SITE_URL || new URL(request.url).origin;
  try {
    // O preço sai do servidor: nada vindo do navegador entra na cobrança.
    const sessao = await stripe.checkout.sessions.create({
      mode: "payment",
      ui_mode: "embedded_page",
      redirect_on_completion: "if_required",
      return_url: `${origem}/?session_id={CHECKOUT_SESSION_ID}`,
      locale: "pt-BR",
      integration_identifier: "futswap_landing_qkzmvtra",
      line_items: [{ quantity: 1, price_data: { currency: "brl", unit_amount: oferta.precos[faixaDe(oferta.vendidos).atual] * 100, product_data: { name: `FutSwap, ${oferta.creditos} créditos` } } }],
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
    const walletToken = pago && temCreditos ? await concedeCreditos(s.id).catch((e) => (console.error(e.message), null)) : null;
    return Response.json({ pago, status: s.status, walletToken });
  } catch {
    return Response.json({ pago: false }, { status: 404 });
  }
}
