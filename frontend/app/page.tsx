"use client";

import { useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Placeholder screen: one input wired to the backend's /api/analyze.
// Replace with the real product UI once the idea is locked (docs/ideas.md).
export default function Home() {
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${API_URL}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ input }),
      });
      if (!res.ok) throw new Error(`API returned ${res.status}`);
      setOutput((await res.json()).output);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-6 p-8">
      <h1 className="text-2xl font-semibold">Nittany AI Project</h1>
      <form onSubmit={submit} className="flex flex-col gap-3">
        <textarea
          className="min-h-32 rounded border border-zinc-300 p-3 dark:border-zinc-700 dark:bg-zinc-900"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Describe the problem…"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="self-start rounded bg-blue-700 px-4 py-2 text-white disabled:opacity-50"
        >
          {loading ? "Thinking…" : "Analyze"}
        </button>
      </form>
      {error && <p className="text-red-600">{error}</p>}
      {output && <pre className="whitespace-pre-wrap rounded bg-zinc-100 p-4 dark:bg-zinc-900">{output}</pre>}
    </main>
  );
}
