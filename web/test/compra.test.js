// Compra paga cuja confirmação não chegou a esta aba: fechou, recarregou ou o Pix demorou.
import { beforeEach, expect, test, vi } from "vitest";
import { esqueceCompra, leAcesso, lembraCompra, recuperaCompra } from "../app/api-cliente.js";

const DIA = 86400000;
let dados, sessoes, pedidas;
beforeEach(() => {
  dados = {};
  sessoes = {};
  pedidas = [];
  vi.useRealTimers();
  vi.stubGlobal("window", new EventTarget());
  vi.stubGlobal("localStorage", { getItem: (k) => dados[k] ?? null, setItem: (k, v) => { dados[k] = String(v); }, removeItem: (k) => { delete dados[k]; } });
  vi.stubGlobal("fetch", async (url) => {
    const id = url.split("session_id=")[1];
    pedidas.push(id);
    if (!sessoes[id]) throw new TypeError();
    return Response.json(sessoes[id]);
  });
});
const guardadas = () => JSON.parse(dados["futswap-carteiras"] || "[]");

test("aba fechada no meio do pagamento: a próxima visita entrega os créditos e abre o estúdio", async () => {
  lembraCompra("cs_1");
  sessoes.cs_1 = { pago: true, status: "complete", walletToken: "t1" };
  expect(await recuperaCompra()).toBe(false);
  expect(guardadas()).toEqual(["t1"]);
  expect(leAcesso()).toBe(true);
  pedidas = [];
  await recuperaCompra(); // já entregue: não pergunta de novo
  expect(pedidas).toEqual([]);
});

test("uma compra nova não apaga outra que ainda espera o Pix", async () => {
  lembraCompra("cs_pix");
  lembraCompra("cs_2");
  sessoes.cs_pix = { pago: false, status: "complete", walletToken: null };
  sessoes.cs_2 = { pago: true, status: "complete", walletToken: "t2" };
  expect(await recuperaCompra()).toBe(true);
  sessoes.cs_pix = { pago: true, status: "complete", walletToken: "tpix" };
  expect(await recuperaCompra()).toBe(false);
  expect(guardadas().sort()).toEqual(["t2", "tpix"]);
});

test("pagamento abandonado não abre o estúdio nem aparece como pendente", async () => {
  lembraCompra("cs_1");
  sessoes.cs_1 = { pago: false, status: "open", walletToken: null };
  expect(await recuperaCompra()).toBe(false);
  expect(leAcesso()).toBe(false);
  sessoes.cs_1 = { pago: false, status: "expired", walletToken: null };
  await recuperaCompra();
  pedidas = [];
  await recuperaCompra();
  expect(pedidas).toEqual([]);
});

test("site fora do ar não perde a compra", async () => {
  lembraCompra("cs_1");
  await recuperaCompra();
  sessoes.cs_1 = { pago: true, status: "complete", walletToken: "t1" };
  await recuperaCompra();
  expect(guardadas()).toEqual(["t1"]);
});

test("para de perguntar quando o servidor não entrega mais o token", async () => {
  vi.useFakeTimers({ toFake: ["Date"], now: Date.now() });
  lembraCompra("cs_1");
  vi.setSystemTime(Date.now() + 8 * DIA);
  await recuperaCompra();
  expect(pedidas).toEqual([]);
});

test("compra guardada no formato antigo ainda é recuperada", async () => {
  dados["futswap-compra"] = "cs_antiga";
  sessoes.cs_antiga = { pago: true, status: "complete", walletToken: "t0" };
  await recuperaCompra();
  expect(guardadas()).toEqual(["t0"]);
});

test("compra confirmada na própria janela sai da lista", async () => {
  lembraCompra("cs_1");
  esqueceCompra("cs_1");
  await recuperaCompra();
  expect(pedidas).toEqual([]);
});
