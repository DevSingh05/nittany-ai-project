import { defineConfig } from "vitest/config";

// Unit tests for lib/ only (plain TypeScript, no DOM). Run with `pnpm test`.
export default defineConfig({
  test: {
    environment: "node",
    include: ["lib/**/*.test.ts"],
  },
});
