import Stripe from "stripe";

// Abre o portal do Stripe para quem tem a carteira de uma assinatura: trocar cartão e cancelar.
export async function POST(request) {
  const chave = process.env.STRIPE_SECRET_KEY;
  const api = process.env.VIRAL_API_URL;
  if (!chave || !api) return Response.json({ erro: "Pagamento não configurado." }, { status: 503 });
  const { token } = await request.json().catch(() => ({}));
  if (typeof token !== "string" || !/^[a-f0-9]{64}$/.test(token)) return Response.json({ erro: "Assinatura não encontrada." }, { status: 404 });
  try {
    const carteira = await fetch(`${api}/v1/wallets/me`, { headers: { "X-Wallet-Token": token } }).then((r) => (r.ok ? r.json() : null));
    if (!carteira?.subscriptionId) return Response.json({ erro: "Assinatura não encontrada." }, { status: 404 });
    const stripe = new Stripe(chave);
    const { customer } = await stripe.subscriptions.retrieve(carteira.subscriptionId);
    const { data: [atual] } = await stripe.billingPortal.configurations.list({ active: true, limit: 1 });
    const { id: configuration } = atual || await stripe.billingPortal.configurations.create({
      features: {
        subscription_cancel: { enabled: true, mode: "at_period_end" },
        payment_method_update: { enabled: true },
        invoice_history: { enabled: true },
      },
    });
    const sessao = await stripe.billingPortal.sessions.create({ customer, configuration, return_url: `${process.env.SITE_URL || new URL(request.url).origin}/estudio` });
    return Response.json({ url: sessao.url });
  } catch (e) {
    console.error("portal:", e.message);
    return Response.json({ erro: "Não foi possível abrir a assinatura." }, { status: 502 });
  }
}
