/** @type {import('next').NextConfig} */
const nextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  // Em produção o navegador guarda fotos e vídeos por um dia
  async headers() {
    if (process.env.NODE_ENV !== "production") return [];
    const headers = [{ key: "Cache-Control", value: "public, max-age=86400, stale-while-revalidate=604800" }];
    return ["cenas", "clubes", "videos"].map((pasta) => ({ source: `/${pasta}/:arquivo*`, headers }));
  },
  async redirects() {
    return [{ source: "/biblioteca", destination: "/reacoes", permanent: false }];
  },
  // O navegador fala com a API pela mesma origem do site.
  async rewrites() {
    const api = process.env.VIRAL_API_URL || "http://127.0.0.1:8000";
    return [{ source: "/v1/:path*", destination: `${api}/v1/:path*` }];
  },
};

export default nextConfig;
