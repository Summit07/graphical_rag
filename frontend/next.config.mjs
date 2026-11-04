/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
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
