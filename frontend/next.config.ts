import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Pas de 'output: standalone' pour Vercel
  reactStrictMode: true,
};

export default nextConfig;