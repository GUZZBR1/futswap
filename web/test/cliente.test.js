// Carteiras guardadas no navegador.
import { beforeEach, expect, test, vi } from "vitest";
import { api, guardaCarteira, saldoTotal } from "../app/api-cliente.js";

let dados;
beforeEach(() => {
  dados = {};
  vi.stubGlobal("localStorage", { getItem: (k) => dados[k] ?? null, setItem: (k, v) => { dados[k] = String(v); } });
});

test("lista estragada não trava quem já comprou", async () => {
  dados = { "futswap-carteira": "a", "futswap-carteiras": "{quebrado" };
  vi.stubGlobal("fetch", async () => Response.json({ credits: 2, photoCredits: 0, previewsLeft: 6 }));
  expect((await saldoTotal()).credits).toBe(2);
  guardaCarteira("b");
  expect(JSON.parse(dados["futswap-carteiras"])).toEqual(["a", "b"]);
});

test("soma as compras e usa uma com saldo", async () => {
  dados = { "futswap-carteira": "vazia", "futswap-carteiras": '["vazia","cheia"]' };
  vi.stubGlobal("fetch", async (_, { headers }) => Response.json({ credits: headers["X-Wallet-Token"] === "cheia" ? 3 : 0, photoCredits: 0, previewsLeft: 9 }));
  expect((await saldoTotal(true)).credits).toBe(3);
  expect(dados["futswap-carteira"]).toBe("cheia");
});

test("sem resposta é diferente de recusa: só o primeiro caso repete o mesmo pedido", async () => {
  vi.stubGlobal("fetch", async () => { throw new TypeError(); });
  await expect(api("/orders")).rejects.toMatchObject({ semResposta: true });
  vi.stubGlobal("fetch", async () => Response.json({ detail: "não" }, { status: 422 }));
  await expect(api("/orders")).rejects.not.toHaveProperty("semResposta");
});
