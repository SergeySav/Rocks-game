/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Enable static export for SSG
  output: 'standalone',
  // Environment variables
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || 'https://predictiq-3.preview.emergentagent.com/api',
  },
  // Rewrite API requests to backend
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${process.env.NEXT_PUBLIC_API_URL || 'https://predictiq-3.preview.emergentagent.com/api'}/:path*`,
      },
    ];
  },
}

module.exports = nextConfig
