import Stripe from "stripe";
import { concedeCreditos, encerraCreditos, renovaCreditos } from "../../../carteira-servidor";

// Eventos que o endpoint precisa receber no Stripe:
// checkout.session.completed, checkout.session.async_payment_succeeded, invoice.paid, customer.subscription.deleted
async function trata({ type, data: { object } }) {
  if (type === "checkout.session.completed" || type === "checkout.session.async_payment_succeeded") {
    // sessão sem metadata não foi criada por este site
    if (object.payment_status === "paid" && object.metadata?.linha) await concedeCreditos(object);
  } else if (type === "invoice.paid" && object.billing_reason === "subscription_cycle") {
    // contas presas numa versão da API anterior a 2025-03-31 mandam estes campos soltos na fatura
    const assinatura = object.parent?.subscription_details ?? { ...object.subscription_details, subscription: object.subscription };
    if (assinatura?.metadata?.linha) await renovaCreditos(assinatura.subscription, object.id, Number(assinatura.metadata.creditos));
  } else if (type === "customer.subscription.deleted" && object.metadata?.linha) {
    await encerraCreditos(object.id);
  }
}

export async function POST(request) {
  const chave = process.env.STRIPE_SECRET_KEY;
  const segredo = process.env.STRIPE_WEBHOOK_SECRET;
  if (!chave || !segredo) return new Response("webhook não configurado", { status: 503 });
  let evento;
  try {
    evento = new Stripe(chave).webhooks.constructEvent(await request.text(), request.headers.get("stripe-signature"), segredo);
  } catch {
    return new Response("assinatura inválida", { status: 400 });
  }
  // Qualquer falha, inclusive falta de configuração, responde 500 para o Stripe reenviar.
  try {
    await trata(evento);
  } catch (e) {
    console.error(evento.type, evento.id, e.message);
    return new Response("evento não processado", { status: 500 });
  }
  return Response.json({ recebido: true });
}
