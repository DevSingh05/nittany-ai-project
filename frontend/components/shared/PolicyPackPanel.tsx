"use client";

import { ChevronDown, CircleCheck, CircleHelp, ExternalLink, Scale, TriangleAlert } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { formatDate } from "@/lib/i18n";
import { getPolicyPack, pt, type PackMetadata } from "@/lib/policyPack";
import type { Lang } from "@/lib/types";
import { Tag } from "@/components/shared/ui";

function usePolicyPack(): { pack: PackMetadata | null; loaded: boolean } {
  const [state, setState] = useState<{ pack: PackMetadata | null; loaded: boolean }>({ pack: null, loaded: false });
  useEffect(() => {
    let live = true;
    getPolicyPack().then((pack) => {
      if (live) setState({ pack, loaded: true });
    });
    return () => {
      live = false;
    };
  }, []);
  return state;
}

/** Fields look like "medicaid.parameters.age_max". Show them with spaces so they read as words. */
const readable = (path: string) => path.replace(/[._]/g, " ");

/** A small About-the-rules panel: which state pack is active, how fresh, and what is verified. */
export function PolicyPackPanel({ lang }: { lang: Lang }) {
  const { pack, loaded } = usePolicyPack();
  const ref = useRef<HTMLDetailsElement>(null);

  // Footer links (#policy-pack, #sources) open this panel.
  useEffect(() => {
    const openIfTargeted = () => {
      if (["policy-pack", "sources"].includes(window.location.hash.slice(1)) && ref.current) ref.current.open = true;
    };
    openIfTargeted();
    window.addEventListener("hashchange", openIfTargeted);
    return () => window.removeEventListener("hashchange", openIfTargeted);
  }, []);

  const byProgram = new Map<string, PackMetadata["fields"]>();
  for (const f of pack?.fields ?? []) {
    const key = f.path.split(".")[0];
    byProgram.set(key, [...(byProgram.get(key) ?? []), f]);
  }

  return (
    <section id="policy-pack" aria-labelledby="policy-pack-heading" className="mx-auto w-full max-w-5xl scroll-mt-20 px-4 pt-6 sm:px-6">
      <details ref={ref} className="group rounded-xl border border-line">
        <summary className="flex min-h-12 cursor-pointer list-none items-center gap-3 rounded-2xl px-4 py-3 [&::-webkit-details-marker]:hidden">
          <Scale aria-hidden className="size-5 shrink-0 text-brand" />
          <span className="flex flex-1 flex-col gap-0.5 sm:flex-row sm:items-center sm:gap-3">
            <span id="policy-pack-heading" className="font-semibold text-ink">
              {pt(lang, "title")}
            </span>
            <span className="text-sm text-muted">
              {pack
                ? pt(lang, "summary", {
                    state: pack.state_name,
                    date: formatDate(pack.as_of, lang),
                    verified: pack.verified_count,
                    total: pack.field_count,
                  })
                : loaded
                  ? pt(lang, "unavailable")
                  : pt(lang, "loading")}
            </span>
          </span>
          <ChevronDown aria-hidden className="size-5 shrink-0 text-muted transition-transform group-open:rotate-180" />
        </summary>

        <div className="flex flex-col gap-4 border-t border-line px-4 py-4 text-sm">
          <p className="max-w-3xl leading-relaxed text-muted">{pt(lang, "intro")}</p>

          {pack && (
            <>
              <dl className="grid gap-x-6 gap-y-1 sm:grid-cols-2">
                <div className="flex justify-between gap-3 border-b border-line py-1.5">
                  <dt className="text-muted">{pt(lang, "asOf")}</dt>
                  <dd className="font-semibold text-ink">{formatDate(pack.as_of, lang)}</dd>
                </div>
                <div className="flex justify-between gap-3 border-b border-line py-1.5">
                  <dt className="text-muted">{pt(lang, "programs")}</dt>
                  <dd className="font-semibold text-ink">{pack.programs.map((p) => p.toUpperCase()).join(", ")}</dd>
                </div>
              </dl>

              <div className="flex flex-col gap-3">
                <h2 className="font-semibold text-ink">{pt(lang, "fields")}</h2>
                {[...byProgram.entries()].map(([program, fields]) => (
                  <div key={program} className="flex flex-col gap-1.5">
                    <h3 className="text-xs font-semibold tracking-wide text-muted uppercase">{program}</h3>
                    <ul className="grid gap-1 sm:grid-cols-2">
                      {fields.map((f) => (
                        <li key={f.path} className="flex items-start justify-between gap-2 rounded-lg bg-surface-2 px-2.5 py-1.5">
                          <span className="min-w-0 break-words text-ink">{readable(f.path.slice(program.length + 1))}</span>
                          {f.verified ? (
                            <Tag icon={CircleCheck} tone="ok" className="shrink-0">
                              {pt(lang, "verified")}
                            </Tag>
                          ) : (
                            <Tag icon={CircleHelp} tone="warn" className="shrink-0">
                              {pt(lang, "unverified")}
                            </Tag>
                          )}
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>

              <div className="flex flex-col gap-1.5">
                <h2 id="sources" className="scroll-mt-20 font-semibold text-ink">{pt(lang, "sources")}</h2>
                <ul className="grid gap-x-6 gap-y-0.5 sm:grid-cols-2">
                  {pack.sources.map((s) => (
                    <li key={s.id}>
                      <a
                        href={s.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex min-h-8 items-center gap-1 font-medium text-brand underline-offset-4 hover:underline"
                      >
                        {s.title}
                        <ExternalLink aria-hidden className="size-3.5" />
                        <span className="sr-only">{pt(lang, "opensNewTab")}</span>
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            </>
          )}

          <p className="max-w-3xl border-l-2 border-brand pl-3 leading-relaxed text-ink">{pt(lang, "addState")}</p>
        </div>
      </details>
    </section>
  );
}

/** Shown above the results when the active pack has fields nobody has verified. Never shown for PA today. */
export function UnverifiedNotice({ lang, fields }: { lang: Lang; fields?: string[] }) {
  if (!fields || fields.length === 0) return null;
  return (
    <div role="status" className="mb-6 flex items-start gap-3 rounded-2xl border border-warn bg-warn-soft p-4 text-warn">
      <TriangleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
      <div className="flex flex-col gap-1">
        <p className="font-semibold">{pt(lang, "unverifiedNoticeTitle")}</p>
        <p className="leading-relaxed">{pt(lang, "unverifiedNotice", { fields: fields.map(readable).join(", ") })}</p>
      </div>
    </div>
  );
}
