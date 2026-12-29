import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Active le standalone uniquement sur Render/Docker, laisse Vercel gérer par défaut
  output: process.env.RENDER ? 'standalone' : undefined,
  
  // Vos autres configurations éventuelles...
};

export default nextConfig;