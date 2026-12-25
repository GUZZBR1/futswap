// Contas de créditos, webhook e checkout, com Stripe e API simulados.
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

const stripe = vi.hoisted(() => ({
  webhooks: { constructEvent: vi.fn((corpo) => JSON.parse(corpo)) },
  checkout: { sessions: { create: vi.fn(), retrieve: vi.fn(), list: vi.fn() } },
  invoicePayments: { list: vi.fn() },
  subscriptions: { retrieve: vi.fn(), cancel: vi.fn() },
}));
vi.mock("stripe", () => ({ default: class { constructor() { return stripe; } } }));

let chamadas, experiencias;
beforeEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  chamadas = [];
  experiencias = [{ slug: "gol-no-estadio", availability: "available" }];
  vi.stubEnv("VIRAL_API_URL", "http://api");
  vi.stubEnv("VIRAL_GRANT_KEY", "chave");
  vi.stubEnv("STRIPE_SECRET_KEY", "rk_test_x");
  vi.stubEnv("STRIPE_WEBHOOK_SECRET", "whsec_x");
  vi.stubEnv("NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY", "pk_test_x");
  vi.stubGlobal("fetch", async (url, opcoes) => {
    if (url.endsWith("/v1/experiences")) return Response.json(experiencias);
    chamadas.push([url.replace("http://api/v1", ""), JSON.parse(opcoes.body)]);
    return url.endsWith("/wallets") ? Response.json({ walletToken: "t" }) : new Response(null, { status: 204 });
  });
});
afterEach(() => { vi.unstubAllEnvs(); vi.unstubAllGlobals(); });

const webhook = async (type, object) => {
  const { POST } = await import("../app/api/stripe/webhook/route.js");
  return POST(new Request("http://x", { method: "POST", body: JSON.stringify({ type, data: { object } }) }));
};
const checkout = async (corpo) => {
  const { POST } = await import("../app/api/checkout/route.js");
  return POST(new Request("http://x/api/checkout", { method: "POST", body: JSON.stringify(corpo) }));
};

describe("concessão", () => {
  test("foto avulsa vira saldo só de foto e reação libera só o clipe comprado", async () => {
    const { concedeCreditos } = await import("../app/carteira-servidor.js");
    await concedeCreditos({ id: "cs_1", metadata: { creditos: "3", itens0: "gol:santos:foto,gol:santos:video", itens1: "chute:santos:foto" } });
    await concedeCreditos({ id: "cs_2", metadata: { creditos: "0", itens0: "clipe:tonho-gol" } });
    expect(chamadas[0][1]).toEqual({ purchaseId: "cs_1", credits: 1, photoCredits: 2, clips: [] });
    expect(chamadas[1][1]).toEqual({ purchaseId: "cs_2", credits: 0, photoCredits: 0, clips: ["tonho-gol"] });
  });

  test("assinatura é identificada por ela mesma e libera a biblioteca", async () => {
    const { concedeCreditos } = await import("../app/carteira-servidor.js");
    await concedeCreditos({ id: "cs_3", subscription: "sub_1", metadata: { creditos: "5" } });
    expect(chamadas[0][1]).toEqual({ purchaseId: "sub_1", credits: 5, photoCredits: 0, clips: null });
  });
});

describe("webhook", () => {
  const parent = { subscription_details: { subscription: "sub_1", metadata: { linha: "cenas", creditos: "3" } } };

  test("renovação cria a carteira se faltar e repõe a franquia da fatura", async () => {
    expect((await webhook("invoice.paid", { id: "in_1", billing_reason: "subscription_cycle", parent })).status).toBe(200);
    expect(chamadas).toEqual([
      ["/wallets", { purchaseId: "sub_1", credits: 3, photoCredits: 0, clips: null }],
      ["/wallets/renew", { purchaseId: "sub_1", periodId: "in_1", credits: 3 }],
    ]);
  });

  test("primeira fatura concede mesmo sem o aviso do Checkout", async () => {
    await webhook("invoice.paid", { id: "in_0", billing_reason: "subscription_create", parent });
    expect(chamadas.map(([caminho]) => caminho)).toEqual(["/wallets"]);
  });

  test("reembolso total de compra avulsa retira a compra", async () => {
    stripe.checkout.sessions.list.mockResolvedValue({ data: [{ id: "cs_1", mode: "payment", metadata: { linha: "cenas" } }] });
    await webhook("charge.refunded", { refunded: true, payment_intent: "pi_1" });
    expect(chamadas).toEqual([["/wallets/revoke", { purchaseId: "cs_1" }]]);
  });

  test("reembolso parcial não mexe em nada", async () => {
    await webhook("charge.refunded", { refunded: false, payment_intent: "pi_1" });
    expect(chamadas).toEqual([]);
  });

  test("contestação de assinatura retira o acesso e cancela a cobrança", async () => {
    stripe.checkout.sessions.list.mockResolvedValue({ data: [] });
    stripe.invoicePayments.list.mockResolvedValue({ data: [{ invoice: { parent: { subscription_details: { subscription: "sub_1" } } } }] });
    stripe.subscriptions.retrieve.mockResolvedValue({ status: "active", metadata: { linha: "cenas" } });
    await webhook("charge.dispute.created", { payment_intent: "pi_1" });
    expect(chamadas).toEqual([["/wallets/revoke", { purchaseId: "sub_1" }]]);
    expect(stripe.subscriptions.cancel).toHaveBeenCalledWith("sub_1");
  });

  test("falha da API responde 500 para a Stripe reenviar", async () => {
    vi.stubGlobal("fetch", async () => new Response(null, { status: 503 }));
    vi.spyOn(console, "error").mockImplementation(() => {});
    expect((await webhook("customer.subscription.deleted", { id: "sub_1", metadata: { linha: "cenas" } })).status).toBe(500);
  });
});

describe("checkout", () => {
  beforeEach(() => stripe.checkout.sessions.create.mockResolvedValue({ id: "cs_1", client_secret: "s" }));

  test("sem a chave de concessão não cobra", async () => {
    vi.stubEnv("VIRAL_GRANT_KEY", "");
    expect((await checkout({ itens: ["gol:santos:video"] })).status).toBe(503);
    expect(stripe.checkout.sessions.create).not.toHaveBeenCalled();
  });

  test("foto não se vende mais", async () => {
    expect((await checkout({ itens: ["gol:santos:foto"] })).status).toBe(400);
  });

  test("com dinheiro real só vende o que a API gera", async () => {
    vi.stubEnv("STRIPE_SECRET_KEY", "rk_live_x");
    experiencias = [{ slug: "video-arbitro", availability: "available" }];
    expect((await checkout({ itens: ["arbitro:santos:video"] })).status).toBe(200);
    expect((await checkout({ itens: ["gol:santos:video"] })).status).toBe(422);
    experiencias = [];
    expect((await checkout({ itens: ["arbitro:santos:video"] })).status).toBe(422);
  });

  test("em teste a vitrine inteira continua comprável", async () => {
    expect((await checkout({ itens: ["casa:santos:video"] })).status).toBe(200);
  });

  test("o preço sai do servidor, em centavos inteiros", async () => {
    await checkout({ itens: ["gol:santos:video"], preco: 1 });
    expect(stripe.checkout.sessions.create.mock.calls[0][0].line_items[0].price_data.unit_amount).toBe(2990);
  });

  test("pacote é pagamento único e dá os créditos dele", async () => {
    expect((await checkout({ pacote: true, time: "santos" })).status).toBe(200);
    const sessao = stripe.checkout.sessions.create.mock.calls[0][0];
    expect(sessao.mode).toBe("payment");
    expect(sessao.subscription_data).toBeUndefined();
    expect(sessao.metadata.creditos).toBe(3);
    expect(sessao.line_items[0].price_data.unit_amount).toBe(5990);
  });

  test("a fatura identifica o FutSwap, no avulso e na assinatura", async () => {
    vi.stubEnv("STRIPE_PRODUTO_PASSE", "prod_passe");
    await checkout({ itens: ["gol:santos:video"] });
    await checkout({ time: "santos" });
    const [[avulso], [passe]] = stripe.checkout.sessions.create.mock.calls;
    expect(avulso.payment_intent_data).toEqual({ statement_descriptor_suffix: "FUTSWAP" });
    expect(avulso.line_items[0].price_data.product_data).toBeDefined();
    expect(passe.payment_intent_data).toBeUndefined();
    expect(passe.line_items[0].price_data.product).toBe("prod_passe");
  });

  test("reações prontas não são mais vendidas", async () => {
    expect((await checkout({ linha: "reacoes" })).status).toBe(410);
    expect((await checkout({ itens: ["clipe:tonho-gol"] })).status).toBe(410);
    expect(stripe.checkout.sessions.create).not.toHaveBeenCalled();
  });

  test("sessão antiga não devolve o token", async () => {
    const { GET } = await import("../app/api/checkout/route.js");
    const agora = Math.floor(Date.now() / 1000);
    const le = async (created) => {
      stripe.checkout.sessions.retrieve.mockResolvedValue({ id: "cs_1", created, payment_status: "paid", status: "complete", metadata: { linha: "cenas", creditos: "1" } });
      return (await GET(new Request("http://x/api/checkout?session_id=cs_1"))).json();
    };
    expect((await le(agora)).walletToken).toBe("t");
    expect((await le(agora - 8 * 86400)).walletToken).toBe(null);
  });
});
