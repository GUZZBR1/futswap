import Stripe from "stripe";
import { concedeCreditos, encerraCreditos, renovaCreditos } from "../../../carteira-servidor";

// Eventos que o endpoint precisa receber no Stripe:
// checkout.session.completed, checkout.session.async_payment_succeeded, invoice.paid, customer.subscription.deleted,
// charge.refunded, charge.dispute.created
// Reembolso total e contestação retiram o que resta da compra. O que já foi gerado não é cobrado de volta.
async function estorna(stripe, pagamento) {
  const { data: [sessao] } = await stripe.checkout.sessions.list({ payment_intent: pagamento, limit: 1 });
  if (sessao?.mode === "payment") return sessao.metadata?.linha && encerraCreditos(sessao.id);
  const { data: [parcela] } = await stripe.invoicePayments.list({ payment: { type: "payment_intent", payment_intent: pagamento }, expand: ["data.invoice"], limit: 1 });
  const id = parcela?.invoice.parent?.subscription_details?.subscription;
  if (!id) return;
  const assinatura = await stripe.subscriptions.retrieve(id);
  if (!assinatura.metadata?.linha) return;
  await encerraCreditos(id);
  // sem cancelar, o cliente seguiria sendo cobrado sem receber nada
  if (assinatura.status !== "canceled") await stripe.subscriptions.cancel(id);
}

async function trata(stripe, { type, data: { object } }) {
  if (type === "checkout.session.completed" || type === "checkout.session.async_payment_succeeded") {
    // sessão sem metadata não foi criada por este site
    if (object.payment_status === "paid" && object.metadata?.linha) await concedeCreditos(object);
  } else if (type === "invoice.paid" && ["subscription_create", "subscription_cycle"].includes(object.billing_reason)) {
    // contas presas numa versão da API anterior a 2025-03-31 mandam estes campos soltos na fatura
    const assinatura = object.parent?.subscription_details ?? { ...object.subscription_details, subscription: object.subscription };
    if (!assinatura?.metadata?.linha) return;
    // Se o aviso do Checkout se perdeu, a fatura cria a carteira. Repetir não soma nem desfaz um cancelamento.
    await concedeCreditos({ id: object.id, subscription: assinatura.subscription, metadata: assinatura.metadata });
    if (object.billing_reason === "subscription_cycle") await renovaCreditos(assinatura.subscription, object.id, Number(assinatura.metadata.creditos));
  } else if (type === "customer.subscription.deleted" && object.metadata?.linha) {
    await encerraCreditos(object.id);
  } else if ((type === "charge.refunded" && object.refunded) || type === "charge.dispute.created") {
    if (object.payment_intent) await estorna(stripe, object.payment_intent);
  }
}

export async function POST(request) {
  const chave = process.env.STRIPE_SECRET_KEY;
  const segredo = process.env.STRIPE_WEBHOOK_SECRET;
  if (!chave || !segredo) return new Response("webhook não configurado", { status: 503 });
  const stripe = new Stripe(chave);
  let evento;
  try {
    evento = stripe.webhooks.constructEvent(await request.text(), request.headers.get("stripe-signature"), segredo);
  } catch {
    return new Response("assinatura inválida", { status: 400 });
  }
  // Qualquer falha, inclusive falta de configuração, responde 500 para o Stripe reenviar.
  try {
    await trata(stripe, evento);
  } catch (e) {
    console.error(evento.type, evento.id, e.message);
    return new Response("evento não processado", { status: 500 });
  }
  return Response.json({ recebido: true });
}
