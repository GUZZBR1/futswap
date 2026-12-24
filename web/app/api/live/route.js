// Conta quem está com a página aberta. Memória do processo: serve para um servidor só.
// Em hospedagem serverless, troque o Map por um Redis.
const vistos = new Map();

export async function POST(request) {
  const id = (await request.text()).slice(0, 40);
  const agora = Date.now();
  for (const [k, t] of vistos) if (agora - t > 30000) vistos.delete(k);
  if (id && vistos.size < 10000) vistos.set(id, agora);
  return Response.json({ online: vistos.size });
}
