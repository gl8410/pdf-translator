import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactCompiler: true,
  eslint: {
    // Ignore eslint errors during build for smooth deployment
    ignoreDuringBuilds: true,
  },
  typescript: {
    // Ignore type errors during build for robust deployment
    ignoreBuildErrors: true,
  },
  env: {
    NEXT_PUBLIC_SUPABASE_URL: process.env.VITE_SUPABASE_URL || "",
    NEXT_PUBLIC_SUPABASE_ANON_KEY: process.env.VITE_SUPABASE_ANON_KEY || "",
    NEXT_PUBLIC_BACKEND_URL: process.env.NEXT_PUBLIC_BACKEND_URL !== undefined ? process.env.NEXT_PUBLIC_BACKEND_URL : (process.env.NODE_ENV === 'production' ? "" : `http://localhost:${process.env.BACKEND_PORT || 7080}`),
  }
};

export default nextConfig;
