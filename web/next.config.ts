import type { NextConfig } from "next";

const API_URL = process.env.API_URL ?? "http://localhost:8000";

const config: NextConfig = {
  output: "standalone",
  async rewrites() {
    // Browser calls /api/*; Next forwards to the FastAPI service (no CORS needed).
    // On Vercel a Python function serves /api itself (deploy/vercel).
    if (process.env.VERCEL) return [];
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
};

export default config;
