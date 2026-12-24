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
    if (url.endsWith("/v1/sales")) return Response.json({ live: 10, test: 0 });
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
    experiencias = [{ slug: "reacao-irritada", availability: "available" }];
    expect((await checkout({ itens: ["reacao:santos:video"] })).status).toBe(200);
    expect((await checkout({ itens: ["gol:santos:video"] })).status).toBe(422);
    experiencias = [];
    expect((await checkout({ itens: ["reacao:santos:video"] })).status).toBe(422);
  });

  test("em teste a vitrine inteira continua comprável", async () => {
    expect((await checkout({ itens: ["casa:santos:video"] })).status).toBe(200);
  });

  test("o preço sai do servidor, em centavos inteiros", async () => {
    await checkout({ itens: ["gol:santos:video"], preco: 1 });
    expect(stripe.checkout.sessions.create.mock.calls[0][0].line_items[0].price_data.unit_amount).toBe(3490);
  });

  test("acesso vitalício é pagamento único no lote das vendas reais", async () => {
    const cobrado = async () => {
      const resposta = await (await checkout({ linha: "reacoes", preco: 1 })).json();
      const pedido = stripe.checkout.sessions.create.mock.calls.at(-1)[0];
      expect(pedido.mode).toBe("payment");
      expect(pedido.subscription_data).toBeUndefined();
      return [resposta.preco, pedido.line_items[0].price_data.unit_amount];
    };
    expect(await cobrado()).toEqual([39.9, 3990]);
    vi.stubEnv("STRIPE_SECRET_KEY", "rk_live_x"); // 10 vendas reais: o primeiro lote acabou
    vi.resetModules(); // a chave é lida quando o módulo carrega
    expect(await cobrado()).toEqual([59.9, 5990]);
  });

  test("sem a contagem de vendas não cobra o vitalício", async () => {
    vi.stubGlobal("fetch", async () => new Response(null, { status: 503 }));
    vi.spyOn(console, "error").mockImplementation(() => {});
    expect((await checkout({ linha: "reacoes" })).status).toBe(502);
    expect(stripe.checkout.sessions.create).not.toHaveBeenCalled();
  });

  test("os lotes viram na venda certa", async () => {
    const { loteAtual } = await import("../app/config.js");
    expect([0, 9, 10, 29, 30, 110].map((n) => loteAtual(n).preco)).toEqual([39.9, 39.9, 59.9, 59.9, 79.9, 129.9]);
    expect(loteAtual(9).restam).toBe(1);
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
