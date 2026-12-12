import type { NextConfig } from "next";
import { readFileSync } from "node:fs";

// Build stamp shown in the footer: package version and the day the build ran.
const pkg = JSON.parse(readFileSync(new URL("./package.json", import.meta.url), "utf8")) as { version: string };

const nextConfig: NextConfig = {
  env: {
    NEXT_PUBLIC_APP_VERSION: pkg.version,
    NEXT_PUBLIC_BUILD_DATE: new Date().toISOString().slice(0, 10),
    // Always given a value at build time, so the bundler replaces the check in lib/api.ts with a constant and
    // leaves the offline demo code (lib/offline-demo.ts) out of a normal build. Only the exact string "true" turns it on.
    NEXT_PUBLIC_USE_MOCKS: process.env.NEXT_PUBLIC_USE_MOCKS === "true" ? "true" : "false",
  },
  devIndicators: false,
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
