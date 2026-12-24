import Stripe from "stripe";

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
  if (["checkout.session.completed", "checkout.session.async_payment_succeeded"].includes(evento.type) && evento.data.object.payment_status === "paid") {
    // TODO: gravar o acesso do comprador no banco. Hoje só registra no log.
    console.log("pago:", evento.data.object.id);
  }
  return Response.json({ recebido: true });
}
