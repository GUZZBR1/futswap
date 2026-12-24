import Stripe from "stripe";
import { concedeCreditos, temCreditos } from "../../carteira-servidor";
import { clubes, ehClipe, experiencias, itemValido, loteAtual, oferta } from "../../config";

const chave = process.env.STRIPE_SECRET_KEY;
const publica = process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY;
const stripe = chave && publica ? new Stripe(chave) : null;
// Sem chaves, a compra é simulada. Nunca em produção na Vercel.
const podeSimular = !stripe && process.env.VERCEL_ENV !== "production";
const dinheiroReal = /^(sk|rk)_live_/.test(chave || "");
// O retorno do pagamento entrega o token por uma semana: um id de sessão antigo no histórico não serve mais.
const PRAZO_DO_TOKEN = 7 * 24 * 60 * 60;

// As cenas pedidas que a API não gera hoje. Sem resposta dela, nada é dado como disponível.
async function semEntrega(itens) {
  const lista = await fetch(`${process.env.VIRAL_API_URL}/v1/experiences`, { cache: "no-store", signal: AbortSignal.timeout(3000) }).then((r) => (r.ok ? r.json() : [])).catch(() => []);
  const prontas = new Set(lista.filter((e) => e.availability === "available").map((e) => e.slug));
  return itens.filter((i) => {
    const [cena, , formato] = i.split(":");
    return !ehClipe(i) && !prontas.has(experiencias[`${cena}:${formato}`]);
  });
}

// O lote do acesso vitalício sai das vendas confirmadas. Sem a contagem não se cobra um preço chutado.
async function precoVitalicio() {
  const r = await fetch(`${process.env.VIRAL_API_URL}/v1/sales`, { cache: "no-store", signal: AbortSignal.timeout(3000) });
  if (!r.ok) throw new Error(`vendas: a API respondeu ${r.status}`);
  return loteAtual((await r.json())[dinheiroReal ? "live" : "test"]).preco;
}

export async function POST(request) {
  const corpo = await request.json().catch(() => ({}));
  const itens = Array.isArray(corpo?.itens) ? [...new Set(corpo.itens)] : null; // null = Passe Livre ou acesso vitalício
  // um time por cena e formato: repetido não entra
  const semRepetir = itens && new Set(itens.map((i) => String(i).replace(/:[^:]*:/, ":"))).size === itens.length;
  const linha = (itens ? itens.some(ehClipe) : corpo?.linha === "reacoes") ? "reacoes" : "cenas"; // cada página vende uma linha
  if (itens && linha === "reacoes" && !itens.every(ehClipe)) return Response.json({ erro: "Compre cenas e reações separadas." }, { status: 400 });
  if (itens && !(itens.length && itens.every(itemValido) && semRepetir)) return Response.json({ erro: "Cena inválida." }, { status: 400 });
  const time = itens || linha === "reacoes" ? null : clubes.find(([v]) => v === corpo?.time)?.[0]; // o Passe Livre é de um time só
  if (!itens && !time && linha === "cenas") return Response.json({ erro: "Escolha o seu time." }, { status: 400 });
  const assinatura = !itens && linha === "cenas";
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
  // sem a chave de concessão o cliente pagaria e não receberia nada
  if (!stripe || !temCreditos) return Response.json({ erro: "Pagamento não configurado." }, { status: 503 });
  if (dinheiroReal && itens && (await semEntrega(itens)).length) return Response.json({ erro: "Uma das cenas escolhidas ainda não está disponível." }, { status: 422 });
  const origem = process.env.SITE_URL || new URL(request.url).origin;
  try {
    // O preço sai do servidor: nada vindo do navegador entra na cobrança.
    const cobra = (valor, nome, quantity = 1, mais) => ({ quantity, price_data: { currency: "brl", unit_amount: Math.round(valor * 100), product_data: { name: `FutSwap, ${nome}` }, ...mais } });
    const vitalicio = !itens && linha === "reacoes" ? await precoVitalicio() : null;
    const linhas = itens
      ? [linha === "reacoes" ? cobra(oferta.reacoes.avulso, "reação avulsa", itens.length) : cobra(oferta.avulso.video, "vídeo avulso", itens.length)]
      : [assinatura ? cobra(oferta.mensal, "Passe Livre mensal", 1, { recurring: { interval: "month" } }) : cobra(vitalicio, "acesso vitalício às reações")];
    const sessao = await stripe.checkout.sessions.create({
      mode: assinatura ? "subscription" : "payment",
      ui_mode: "embedded_page",
      redirect_on_completion: "if_required",
      return_url: `${origem}${linha === "reacoes" ? "/reacoes" : ""}/planos?session_id={CHECKOUT_SESSION_ID}`,
      locale: "pt-BR",
      integration_identifier: "futswap_landing_qkzmvtra",
      line_items: linhas,
      metadata,
      // a renovação e o cancelamento chegam pela assinatura, não pela sessão
      ...(assinatura && { subscription_data: { metadata } }),
    });
    return Response.json({ clientSecret: sessao.client_secret, id: sessao.id, ...(vitalicio && { preco: vitalicio }) });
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
    const recente = Date.now() / 1000 - s.created < PRAZO_DO_TOKEN;
    const walletToken = pago && recente && temCreditos && s.metadata?.linha ? await concedeCreditos(s).catch((e) => (console.error(e.message), null)) : null;
    return Response.json({ pago, status: s.status, walletToken });
  } catch {
    return Response.json({ pago: false }, { status: 404 });
  }
}
