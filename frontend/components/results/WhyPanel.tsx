"use client";

import { ArrowRight, CircleCheck, CircleHelp, CircleX, ExternalLink, FlaskConical, RotateCcw, ShieldCheck } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { explain, whatIf } from "@/lib/api";
import type { ExplainResponse, TraceProgram, TraceResult, TraceRule, WhatIfResponse } from "@/lib/explain-types";
import { factLabels, humanizeKey, programLabels, statusLabels, t } from "@/lib/i18n";
import type { FactKey, Facts, Lang, Status } from "@/lib/types";
import { caveatKey } from "@/lib/verdict";
import { Button, ErrorNotice, Spinner, STATUS_STYLE, Tag } from "@/components/shared/ui";

type Loaded = { key: string; data?: ExplainResponse; mocked?: boolean; failed?: boolean };

/** "Why this verdict": the decision path from the rules engine, plus a what-if tool. */
export function WhyPanel({ lang, facts }: { lang: Lang; facts: Facts }) {
  const [attempt, setAttempt] = useState(0);
  const key = `${attempt}|${JSON.stringify(facts)}`;
  const [state, setState] = useState<Loaded | null>(null);

  useEffect(() => {
    let live = true;
    explain(facts)
      .then((r) => live && setState({ key, data: r.data, mocked: r.mocked }))
      .catch(() => live && setState({ key, failed: true }));
    return () => {
      live = false;
    };
    // `key` is the serialized `facts` plus the retry count, so this re-runs when the facts change or on "Try again".
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  const current = state?.key === key ? state : null;
  const headingId = useId();

  return (
    <section aria-labelledby={headingId} className="flex flex-col gap-5">
      <div className="flex flex-col gap-2">
        <h3 id={headingId} className="font-display text-xl text-ink">
          {t(lang, "whyPanelTitle")}
        </h3>
        <p className="flex items-start gap-2 text-sm text-muted">
          <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-brand" />
          {t(lang, "whyEngineNote")}
        </p>
      </div>

      {!current && (
        <p role="status" className="flex items-center gap-3 text-ink">
          <Spinner className="size-5 text-brand" />
          {t(lang, "whyLoading")}
        </p>
      )}
      {current?.failed && (
        <ErrorNotice
          message={t(lang, "whyError")}
          retryLabel={t(lang, "tryAgain")}
          onRetry={() => setAttempt((n) => n + 1)}
        />
      )}
      {current?.data && (
        <>
          {current.mocked && (
            <p className="flex items-start gap-2 rounded-xl bg-brand-tint p-3 text-sm text-ink">
              <FlaskConical aria-hidden className="mt-0.5 size-4 shrink-0" />
              {t(lang, "whyOffline")}
            </p>
          )}
          <Trace lang={lang} trace={current.data} />
          <WhatIf lang={lang} facts={facts} mocked={Boolean(current.mocked)} />
        </>
      )}
    </section>
  );
}

// ---------- decision path ----------

function StatusChip({ lang, status }: { lang: Lang; status: Status }) {
  const style = STATUS_STYLE[status] ?? STATUS_STYLE.needs_info;
  const Icon = style.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-bold ${style.chip}`}>
      <Icon aria-hidden className="size-4" />
      {statusLabels[lang][status]?.label ?? status}
    </span>
  );
}

function localSummary(lang: Lang, trace: ExplainResponse): string {
  return trace.programs
    .map((p) => `${programLabels[lang][p.program]}: ${statusLabels[lang][p.status].label}.`)
    .join(" ");
}

function Trace({ lang, trace }: { lang: Lang; trace: ExplainResponse }) {
  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-col gap-2 rounded-2xl bg-sand p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-semibold text-muted">{t(lang, "pathVerdict")}:</span>
          <StatusChip lang={lang} status={trace.verdict} />
        </div>
        <p className="text-ink">{lang === "en" ? trace.summary : localSummary(lang, trace)}</p>
      </div>

      <ul className="flex flex-col gap-3">
        {trace.programs.map((p) => (
          <li key={p.program}>
            <PathDiagram lang={lang} program={p} trace={trace} />
          </li>
        ))}
      </ul>

      {trace.programs.map((p) => (
        <ProgramTrace key={p.program} lang={lang} program={p} rules={trace.rules.filter((r) => r.program === p.program)} />
      ))}
    </div>
  );
}

/** A small picture of the path: facts, then the deciding rule, then the verdict. Text below says the same. */
function PathDiagram({ lang, program, trace }: { lang: Lang; program: TraceProgram; trace: ExplainResponse }) {
  const decided = trace.rules.filter((r) => r.program === program.program && r.role === "decided");
  const lead = decided[0] ?? trace.rules.find((r) => r.program === program.program && r.role === "needs_fact");
  const factCount = new Set(
    trace.rules.filter((r) => r.program === program.program).flatMap((r) => Object.keys(r.facts_used)),
  ).size;
  const node = "min-w-0 flex-1 rounded-2xl border px-3 py-2 text-sm";
  return (
    <div aria-hidden className="flex flex-col gap-1">
      <p className="text-xs font-bold tracking-wide text-clay uppercase">{programLabels[lang][program.program]}</p>
      <div className="flex flex-col items-stretch gap-2 sm:flex-row sm:items-center">
        <div className={`${node} border-line-strong bg-surface text-ink`}>
          <p className="font-semibold">{t(lang, "pathFacts")}</p>
          <p className="text-muted">{t(lang, "pathFactsCount", { n: factCount })}</p>
        </div>
        <ArrowRight className="mx-auto size-5 shrink-0 rotate-90 text-brand sm:rotate-0" />
        <div className={`${node} border-brand bg-brand-tint text-ink`}>
          <p className="font-semibold">{t(lang, "pathRule")}</p>
          <p className="truncate text-muted" title={lead?.title}>
            {lead ? lead.rule_id : t(lang, "pathNoRule")}
          </p>
        </div>
        <ArrowRight className="mx-auto size-5 shrink-0 rotate-90 text-brand sm:rotate-0" />
        <div className={`${node} flex flex-col items-start gap-1 border-line-strong bg-surface`}>
          <p className="font-semibold text-ink">{t(lang, "pathVerdict")}</p>
          <StatusChip lang={lang} status={program.status} />
        </div>
      </div>
    </div>
  );
}

const RESULT_UI: Record<TraceResult, { icon: typeof CircleCheck; tone: "ok" | "danger" | "warn"; key: "resMet" | "resNotMet" | "resUnknown" }> = {
  met: { icon: CircleCheck, tone: "ok", key: "resMet" },
  not_met: { icon: CircleX, tone: "danger", key: "resNotMet" },
  unknown: { icon: CircleHelp, tone: "warn", key: "resUnknown" },
};

function factLabel(lang: Lang, k: string): string {
  return factLabels[lang][k as FactKey] ?? humanizeKey(k);
}

function factValue(lang: Lang, v: unknown): string {
  if (v === true) return t(lang, "yesWord");
  if (v === false) return t(lang, "noWord");
  if (typeof v === "number") return v.toLocaleString(lang === "es" ? "es-US" : "en-US");
  if (Array.isArray(v)) return v.join(", ");
  return humanizeKey(String(v));
}

function RuleCard({ lang, rule }: { lang: Lang; rule: TraceRule }) {
  const ui = RESULT_UI[rule.result];
  const used = Object.entries(rule.facts_used);
  const caveat = caveatKey(rule.source_status);
  return (
    <article className="flex flex-col gap-2 rounded-2xl border border-line bg-surface-2 p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h4 className="min-w-0 flex-1 font-semibold text-ink">{rule.title}</h4>
        <Tag icon={ui.icon} tone={ui.tone}>
          {t(lang, ui.key)}
        </Tag>
      </div>
      <p className="text-sm text-muted">
        <span className="font-mono text-xs">{rule.rule_id}</span>
      </p>
      <p lang="en" className="text-ink">
        {rule.reason}
      </p>
      {rule.result !== "not_met" && caveat && <p className="text-sm font-medium text-ink">{t(lang, caveat)}</p>}
      <div className="text-sm text-ink">
        <p className="font-semibold">{t(lang, "factsUsed")}</p>
        {used.length === 0 ? (
          <p className="text-muted">{t(lang, "factsNoneUsed")}</p>
        ) : (
          <ul className="flex flex-wrap gap-x-4 gap-y-1">
            {used.map(([k, v]) => (
              <li key={k}>
                {factLabel(lang, k)}: <span className="font-semibold">{factValue(lang, v)}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
      {rule.facts_missing.length > 0 && (
        <div className="text-sm text-amber-950">
          <p className="font-semibold">{t(lang, "factsMissing")}</p>
          <ul className="list-disc pl-5">
            {rule.facts_missing.map((k) => (
              <li key={k}>{factLabel(lang, k)}</li>
            ))}
          </ul>
        </div>
      )}
      <a
        href={rule.source_url}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex min-h-11 items-center gap-1 self-start text-sm font-semibold text-brand underline underline-offset-4"
      >
        {t(lang, "sourceLink")}: {rule.rule_id}
        <ExternalLink aria-hidden className="size-3.5" />
        <span className="sr-only">{t(lang, "opensNewTab")}</span>
      </a>
    </article>
  );
}

const LIMIT = 4;

function RuleList({ lang, rules, heading, open = true }: { lang: Lang; rules: TraceRule[]; heading: string; open?: boolean }) {
  if (rules.length === 0) return null;
  const shown = open ? rules.slice(0, LIMIT) : [];
  const rest = open ? rules.slice(LIMIT) : rules;
  return (
    <div className="flex flex-col gap-2">
      <h3 className="font-bold text-ink">
        {heading} ({rules.length})
      </h3>
      {shown.length > 0 && (
        <ol className="flex flex-col gap-2">
          {shown.map((r) => (
            <li key={r.rule_id}>
              <RuleCard lang={lang} rule={r} />
            </li>
          ))}
        </ol>
      )}
      {rest.length > 0 && (
        <details className="group rounded-2xl border border-line">
          <summary className="min-h-11 cursor-pointer rounded-2xl px-4 py-3 font-semibold text-brand">
            {t(lang, "whyShowAll", { n: rules.length })}
          </summary>
          <ol className="flex flex-col gap-2 p-3">
            {rest.map((r) => (
              <li key={r.rule_id}>
                <RuleCard lang={lang} rule={r} />
              </li>
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}

function ProgramTrace({ lang, program, rules }: { lang: Lang; program: TraceProgram; rules: TraceRule[] }) {
  const by = (role: TraceRule["role"]) => rules.filter((r) => r.role === role);
  return (
    <div className="flex flex-col gap-4 border-t border-line pt-4">
      <h3 className="flex flex-wrap items-center gap-2 text-lg font-bold text-ink">
        {programLabels[lang][program.program]}
        <StatusChip lang={lang} status={program.status} />
      </h3>
      <RuleList lang={lang} rules={by("decided")} heading={t(lang, "whyDeciding")} />
      <RuleList lang={lang} rules={by("supporting")} heading={t(lang, "whySupporting")} open={false} />
      <RuleList lang={lang} rules={by("needs_fact")} heading={t(lang, "whyNeedsFact")} />
      <RuleList lang={lang} rules={by("not_applicable")} heading={t(lang, "whyNotApply")} open={false} />
    </div>
  );
}

// ---------- what-if ----------

type Draft = Record<string, unknown>;

function WhatIf({ lang, facts, mocked }: { lang: Lang; facts: Facts; mocked: boolean }) {
  const [draft, setDraft] = useState<Draft>({});
  const [outcome, setOutcome] = useState<{ id: number; data: WhatIfResponse } | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const seq = useRef(0);
  const headingId = useId();

  const merged = { ...facts, ...draft } as Facts;
  const programs = facts.programs ?? ["medicaid"];
  const showWorkStudy = !mocked && programs.includes("snap") && facts.higher_education_student === true;

  function run(next: Draft) {
    setDraft(next);
    setFailed(false);
    const id = ++seq.current;
    if (Object.keys(next).length === 0) {
      setOutcome(null);
      setBusy(false);
      return;
    }
    setBusy(true);
    whatIf(facts, next)
      .then((r) => {
        if (id !== seq.current) return;
        setOutcome({ id, data: r.data });
        setBusy(false);
      })
      .catch(() => {
        if (id !== seq.current) return;
        // Drop the last outcome: it answered a different change, so it must not sit beside this error.
        setOutcome(null);
        setFailed(true);
        setBusy(false);
      });
  }

  const set = (changes: Draft) => run({ ...draft, ...changes });
  const schoolOn = merged.enrolled_in_school === true && merged.school_enrollment_level !== "less_than_half_time";

  return (
    <div className="flex flex-col gap-4 border-t border-line pt-5">
      <h3 id={headingId} className="flex items-center gap-2 font-display text-xl font-semibold text-ink">
        <FlaskConical aria-hidden className="size-5 text-clay" />
        {t(lang, "whatIfTitle")}
      </h3>
      <p className="text-ink">{t(lang, "whatIfIntro")}</p>

      <div role="group" aria-labelledby={headingId} className="grid gap-4 sm:grid-cols-2">
        <NumberControl
          lang={lang}
          label={t(lang, "whatIfHours")}
          value={merged.monthly_work_hours}
          onApply={(v) => set({ monthly_work_hours: v })}
        />
        <NumberControl
          lang={lang}
          label={t(lang, "whatIfIncome")}
          value={merged.monthly_earned_income}
          onApply={(v) => set({ monthly_earned_income: v })}
        />
        <Switch
          lang={lang}
          label={t(lang, "whatIfSchool")}
          checked={schoolOn}
          onChange={(on) =>
            set(on ? { enrolled_in_school: true, school_enrollment_level: "half_time" } : { enrolled_in_school: false })
          }
        />
        <Switch
          lang={lang}
          label={t(lang, "whatIfCaregiver")}
          checked={merged.caregiver_of_disabled_person === true}
          onChange={(on) => set({ caregiver_of_disabled_person: on })}
        />
        <Switch
          lang={lang}
          label={t(lang, "whatIfParent")}
          checked={merged.parent_of_child_under_14 === true}
          onChange={(on) => set({ parent_of_child_under_14: on })}
        />
        {showWorkStudy && (
          <Switch
            lang={lang}
            label={t(lang, "whatIfWorkStudy")}
            checked={merged.work_study === true}
            onChange={(on) => set({ work_study: on })}
          />
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Button variant="quiet" size="sm" onClick={() => run({})} disabled={Object.keys(draft).length === 0}>
          <RotateCcw aria-hidden className="size-4" />
          {t(lang, "whatIfReset")}
        </Button>
        {busy && (
          <span className="flex items-center gap-2 text-sm text-muted">
            <Spinner className="size-4 text-brand" />
            {t(lang, "whatIfBusy")}
          </span>
        )}
      </div>

      <div aria-live="polite" className="flex flex-col gap-3">
        {failed && (
          <ErrorNotice message={t(lang, "whatIfError")} retryLabel={t(lang, "tryAgain")} onRetry={() => run(draft)} />
        )}
        {outcome && Object.keys(draft).length > 0 && <Outcome lang={lang} outcome={outcome} />}
      </div>
      <p className="text-sm text-muted">{t(lang, "whatIfNote")}</p>
    </div>
  );
}

function NumberControl({
  lang,
  label,
  value,
  onApply,
}: {
  lang: Lang;
  label: string;
  value: number | null | undefined;
  onApply: (v: number) => void;
}) {
  const id = useId();
  const [text, setText] = useState<string | null>(null);
  const shown = text ?? (value == null ? "" : String(value));
  function submit(e: React.FormEvent) {
    e.preventDefault();
    const n = Number(shown);
    if (shown.trim() !== "" && Number.isFinite(n) && n >= 0) onApply(n);
  }
  return (
    <form onSubmit={submit} className="flex flex-col gap-1">
      <label htmlFor={id} className="font-medium text-ink">
        {label}
      </label>
      <div className="flex gap-2">
        <input
          id={id}
          type="number"
          inputMode="decimal"
          min={0}
          value={shown}
          onChange={(e) => setText(e.target.value)}
          className="min-h-12 w-full min-w-0 rounded-xl border border-line-strong bg-surface px-4 text-base text-ink focus:border-brand"
        />
        <Button type="submit" variant="secondary" size="sm">
          {t(lang, "whatIfApply")}
        </Button>
      </div>
    </form>
  );
}

function Switch({ lang, label, checked, onChange }: { lang: Lang; label: string; checked: boolean; onChange: (on: boolean) => void }) {
  const id = useId();
  return (
    <div className="flex min-h-12 items-center justify-between gap-3 rounded-xl border border-line-strong bg-surface px-4 py-2">
      <label htmlFor={id} className="font-medium text-ink">
        {label}
      </label>
      <label className="flex shrink-0 cursor-pointer items-center gap-2 text-sm font-semibold text-ink">
        <input
          id={id}
          type="checkbox"
          role="switch"
          checked={checked}
          onChange={(e) => onChange(e.target.checked)}
          className="size-6 accent-[var(--color-brand)]"
        />
        <span aria-hidden>{checked ? t(lang, "yesWord") : t(lang, "noWord")}</span>
      </label>
    </div>
  );
}

function Outcome({ lang, outcome }: { lang: Lang; outcome: { id: number; data: WhatIfResponse } }) {
  const d = outcome.data;
  const moves = d.after.programs
    .map((pa) => ({ pa, pb: d.before.programs.find((p) => p.program === pa.program) }))
    .filter((m): m is { pa: TraceProgram; pb: TraceProgram } => Boolean(m.pb));
  const res = (r: string) => (r === "not_shown" ? "-" : t(lang, RESULT_UI[r as TraceResult].key));
  return (
    <div key={outcome.id} className="flex animate-rise flex-col gap-3 rounded-2xl border border-brand bg-brand-tint p-4">
      <ul className="flex flex-col gap-2">
        {moves.map(({ pa, pb }) => (
          <li key={pa.program} className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-ink">{programLabels[lang][pa.program]}</span>
            <span className="text-sm text-muted">{t(lang, "whatIfBefore")}</span>
            <StatusChip lang={lang} status={pb.status} />
            <ArrowRight aria-hidden className="size-4 text-brand" />
            <span className="text-sm text-muted">{t(lang, "whatIfAfter")}</span>
            <span key={`${outcome.id}-${pa.status}`} className="animate-rise motion-reduce:animate-none">
              <StatusChip lang={lang} status={pa.status} />
            </span>
          </li>
        ))}
      </ul>
      <p role="status" className="font-semibold text-ink">
        {d.verdict_changed
          ? [
              t(lang, "whatIfFlip"),
              ...moves
                .filter((m) => m.pa.status !== m.pb.status)
                .map((m) =>
                  t(lang, "whatIfFlipped", {
                    program: programLabels[lang][m.pa.program],
                    from: statusLabels[lang][m.pb.status].label,
                    to: statusLabels[lang][m.pa.status].label,
                  }),
                ),
            ].join(" ")
          : t(lang, "whatIfSame")}
      </p>
      {d.changed_rules.length === 0 ? (
        <p className="text-sm text-ink">{t(lang, "whatIfNoRuleChange")}</p>
      ) : (
        <div>
          <p className="text-sm font-semibold text-ink">{t(lang, "whatIfRuleChanged")}</p>
          <ul className="mt-1 flex flex-col gap-1">
            {d.changed_rules.slice(0, 4).map((c) => (
              <li key={`${c.program}-${c.rule_id}`} className="text-sm text-ink">
                <span lang="en">{c.title}</span>
                {": "}
                <span className="font-semibold">
                  {res(c.before)} {lang === "es" ? "a" : "to"} {res(c.after)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
