import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  experimental: {
    outputFileTracingRoot: path.resolve(__dirname),
  },
  webpack: (config, { dev }) => {
    if (dev) {
      config.watchOptions = {
        aggregateTimeout: 300,
        poll: process.env.WATCHPACK_POLLING === "true" ? 1000 : false,
        followSymlinks: false,
        ignored: [
          "**/node_modules/**",
          "**/.git/**",
          "**/.next/**",
          "**/backend/**",
          "**/venv/**",
          "**/.venv/**",
          "**/eval_results/**",
        ],
      };
    }
    return config;
  },
  async rewrites() {
    return [
      {
        source: "/api/py/:path*",
        destination: `${process.env.INTERNAL_BACKEND_URL || "http://backend:8000"}/:path*`,
      },
    ];
  },
};

export default nextConfig;
