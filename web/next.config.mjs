/** @type {import('next').NextConfig} */
const nextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  // O navegador fala com a API pela mesma origem do site.
  async rewrites() {
    const api = process.env.VIRAL_API_URL || "http://127.0.0.1:8000";
    return [{ source: "/v1/:path*", destination: `${api}/v1/:path*` }];
  },
};

export default nextConfig;
