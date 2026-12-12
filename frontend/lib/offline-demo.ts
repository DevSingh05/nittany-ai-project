// OFFLINE DEMO ONLY. The single door to every mock: fixture people and documents, the scripted interview,
// the small TypeScript rules, and the hand-built PDFs.
//
// lib/api.ts loads this file through one dynamic import, and only when the build sets
// NEXT_PUBLIC_USE_MOCKS=true. Nothing else may import it or the files it re-exports:
// lib/api.test.ts checks that, and scripts/check-bundle.mjs checks that a normal build does not contain them.
export { mockEvaluate, mockExtract, mockInsights, mockInterview, mockPacket, mockPersonas } from "./mock";
export { mockExplain, mockWhatIf } from "./mock-explain";
export { mockBundle, mockDraft } from "./ring2-mock";
export { rollupLocal } from "./ring1-rollup-mock";
