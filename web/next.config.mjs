/** @type {import('next').NextConfig} */
const nextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  // Cabeçalhos de segurança em tudo; em produção o navegador ainda guarda fotos e vídeos por um dia
  async headers() {
    const seguranca = [{ source: "/:path*", headers: [
      { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "Strict-Transport-Security", value: "max-age=63072000" },
      { key: "Content-Security-Policy", value: "frame-ancestors 'none'; base-uri 'self'; object-src 'none'" },
    ] }];
    if (process.env.NODE_ENV !== "production") return seguranca;
    const headers = [{ key: "Cache-Control", value: "public, max-age=86400, stale-while-revalidate=604800" }];
    return [...seguranca, ...["cenas", "clubes", "videos"].map((pasta) => ({ source: `/${pasta}/:arquivo*`, headers }))];
  },
  async redirects() {
    // reações prontas saíram do site; o código fica para quando voltarem
    return ["/biblioteca", "/reacoes", "/reacoes/planos"].map((source) => ({ source, destination: "/", permanent: false }));
  },
  // O navegador fala com a API pela mesma origem do site.
  async rewrites() {
    const api = process.env.VIRAL_API_URL || "http://127.0.0.1:8000";
    return [{ source: "/v1/:path*", destination: `${api}/v1/:path*` }];
  },
};

export default nextConfig;
