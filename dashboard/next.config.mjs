// The browser calls Next.js, which forwards to the Python API, so no CORS setup is needed.
const api = process.env.WIRELINE_API ?? "http://127.0.0.1:8001";

export default {
  devIndicators: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${api}/:path*` }];
  },
};
