import Stripe from "stripe";
import { concedeCreditos, temCreditos } from "../../../carteira-servidor";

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
    console.log("pago:", evento.data.object.id);
    if (temCreditos) {
      try {
        await concedeCreditos(evento.data.object.id, evento.data.object.metadata.creditos);
      } catch (e) {
        console.error(e.message);
        return new Response("créditos não gravados", { status: 500 }); // o Stripe reenvia
      }
    }
  }
  return Response.json({ recebido: true });
}
