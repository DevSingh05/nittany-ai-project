"use client";

import { CircleCheck, CircleHelp, ExternalLink, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { formatDate, t } from "@/lib/i18n";
import { getPolicyPack, pt, type PackMetadata } from "@/lib/policyPack";
import type { Lang } from "@/lib/types";
import { ErrorNotice, Tag } from "@/components/shared/ui";

function usePolicyPack(): { pack: PackMetadata | null; failed: boolean; retry: () => void } {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<{ attempt: number; pack: PackMetadata | null; failed: boolean } | null>(null);
  useEffect(() => {
    let live = true;
    getPolicyPack()
      .then((pack) => live && setState({ attempt, pack, failed: false }))
      .catch(() => live && setState({ attempt, pack: null, failed: true }));
    return () => {
      live = false;
    };
  }, [attempt]);
  const current = state?.attempt === attempt ? state : null;
  return { pack: current?.pack ?? null, failed: !!current?.failed, retry: () => setAttempt((n) => n + 1) };
}

/** Fields look like "medicaid.parameters.age_max". Show them with spaces so they read as words. */
const readable = (path: string) => path.replace(/[._]/g, " ");

/** Rules we use: which state pack is active, how fresh, what is verified, and its sources. Shows an error with a retry if the pack did not load. */
export function PolicyPackDetails({ lang }: { lang: Lang }) {
  const { pack, failed, retry } = usePolicyPack();
  if (failed) return <ErrorNotice message={t(lang, "packError")} retryLabel={t(lang, "tryAgain")} onRetry={retry} />;
  if (!pack) return null;
  const byProgram = new Map<string, PackMetadata["fields"]>();
  for (const f of pack.fields) {
    const key = f.path.split(".")[0];
    byProgram.set(key, [...(byProgram.get(key) ?? []), f]);
  }
  return (
    <div className="flex flex-col gap-4 text-sm">
      <p className="text-ink">
        {pt(lang, "summary", {
          state: pack.state_name,
          date: formatDate(pack.as_of, lang),
          verified: pack.verified_count,
          total: pack.field_count,
        })}
      </p>
      {[...byProgram.entries()].map(([program, fields]) => (
        <div key={program} className="flex flex-col gap-1.5">
          <h3 className="text-xs font-semibold tracking-wide text-muted uppercase">{program}</h3>
          <ul className="grid gap-1 sm:grid-cols-2">
            {fields.map((f) => (
              <li key={f.path} className="flex items-start justify-between gap-2 border-b border-line px-1 py-1.5">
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
  );
}

/** Source links from the active policy pack. Renders nothing if the pack did not load. */
export function PolicyPackSources({ lang }: { lang: Lang }) {
  const { pack } = usePolicyPack();
  if (!pack) return null;
  return (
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
