"use client";

import { CalendarClock, CircleCheck, Download, Eye, EyeOff, FolderArchive, Scale, Stethoscope, TriangleAlert } from "lucide-react";
import { useEffect, useId, useState, type ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import { formatDate } from "@/lib/i18n";
import { r2t, type Ring2Key } from "@/lib/ring2-i18n";
import {
  SECTION_KEYS,
  downloadBundle,
  downloadDraft,
  previewBundle,
  previewDraft,
  type BundleRequest,
  type DraftBlock,
  type DraftKind,
  type DraftPreview,
  type DraftRequest,
  type SectionKey,
} from "@/lib/ring2";
import type { ApiResult } from "@/lib/api";
import type { ExtractedDocument, Facts, Lang, ProgramResult } from "@/lib/types";
import { docTypeLabels } from "@/lib/i18n";
import { Button, Spinner, Tag } from "@/components/shared/ui";

type Props = {
  lang: Lang;
  facts: Facts;
  results: ProgramResult[];
  documents: ExtractedDocument[];
  name: string;
};

const SECTION_LABEL: Record<SectionKey, Ring2Key> = {
  summary: "sectionSummary",
  rules: "sectionRules",
  checklist: "sectionChecklist",
  documents: "sectionDocuments",
  appeal: "sectionAppeal",
  clinician: "sectionClinician",
};

/** Loads a preview whenever `key` changes. Setting state only after the request resolves. */
function usePreview(load: () => Promise<ApiResult<DraftPreview>>, key: string) {
  const [state, setState] = useState<{ key: string; data?: DraftPreview; mocked?: boolean; failed?: boolean } | null>(null);
  useEffect(() => {
    let alive = true;
    load()
      .then((r) => alive && setState({ key, data: r.data, mocked: r.mocked }))
      .catch(() => alive && setState({ key, failed: true }));
    return () => {
      alive = false;
    };
    // `load` is rebuilt every render. `key` captures everything it reads.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  const current = state?.key === key ? state : null;
  return { data: current?.data, mocked: !!current?.mocked, failed: !!current?.failed, loading: current === null };
}

function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export function NextSteps({ lang, facts, results, documents, name }: Props) {
  const base: DraftRequest = { facts, results, documents, lang };
  const baseKey = JSON.stringify(base);

  const appeal = usePreview(() => previewDraft("appeal", base), `appeal|${baseKey}`);
  const clinician = usePreview(() => previewDraft("clinician-letter", base), `clin|${baseKey}`);

  const [include, setInclude] = useState<SectionKey[]>(["summary", "checklist", "documents"]);
  const [picked, setPicked] = useState<number[]>(() => documents.map((_, i) => i));
  const [redact, setRedact] = useState(false);
  const allPicked = picked.length === documents.length;
  const bundleReq: BundleRequest = {
    ...base,
    name: name.trim() || null,
    include,
    document_indexes: allPicked ? null : picked,
    redact,
  };
  const bundle = usePreview(() => previewBundle(bundleReq), `bundle|${baseKey}|${JSON.stringify([include, picked, redact, name])}`);

  const toggle = <T,>(list: T[], v: T) => (list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);

  return (
    <section aria-labelledby="next-steps-heading" className="flex flex-col gap-4">
      <div className="flex flex-col gap-1">
        <h2 id="next-steps-heading" className="font-display text-2xl font-semibold text-ink">
          {r2t(lang, "title")}
        </h2>
        <p className="max-w-2xl text-muted">{r2t(lang, "intro")}</p>
        <p className="max-w-2xl text-sm text-muted">{r2t(lang, "privacy")}</p>
      </div>
      <ul className="flex flex-col gap-4">
        <li>
          <DraftCard
            lang={lang}
            id="appeal"
            icon={Scale}
            title={r2t(lang, "appealTitle")}
            body={r2t(lang, "appealBody")}
            preview={appeal}
            tag={appeal.data?.suggested}
            extra={
              appeal.data &&
              (appeal.data.deadline ? (
                <p className="flex items-center gap-2 text-sm font-semibold text-ink">
                  <CalendarClock aria-hidden className="size-4" />
                  {r2t(lang, "appealDeadline", { d: formatDate(appeal.data.deadline, lang) })}
                </p>
              ) : (
                <p className="text-sm text-muted">{r2t(lang, "appealNoDeadline")}</p>
              ))
            }
            onDownload={() => downloadDraft("appeal", base)}
          />
        </li>
        <li>
          <DraftCard
            lang={lang}
            id="clinician"
            icon={Stethoscope}
            title={r2t(lang, "clinicianTitle")}
            body={r2t(lang, "clinicianBody")}
            preview={clinician}
            tag={clinician.data?.suggested}
            onDownload={() => downloadDraft("clinician-letter" satisfies DraftKind, base)}
          />
        </li>
        <li>
          <DraftCard
            lang={lang}
            id="bundle"
            icon={FolderArchive}
            title={r2t(lang, "bundleTitle")}
            body={r2t(lang, "bundleBody")}
            preview={bundle}
            onDownload={() => downloadBundle(bundleReq)}
            controls={
              <div className="flex flex-col gap-4">
                <fieldset className="flex flex-col gap-1">
                  <legend className="mb-1 font-semibold text-ink">{r2t(lang, "bundleChoose")}</legend>
                  {SECTION_KEYS.map((s) => (
                    <Check
                      key={s}
                      label={r2t(lang, SECTION_LABEL[s])}
                      checked={include.includes(s)}
                      onChange={() => setInclude((l) => toggle(l, s))}
                    />
                  ))}
                </fieldset>
                {include.includes("documents") && (
                  <fieldset className="flex flex-col gap-1">
                    <legend className="mb-1 font-semibold text-ink">{r2t(lang, "bundleDocs")}</legend>
                    {documents.length === 0 && <p className="text-sm text-muted">{r2t(lang, "noDocs")}</p>}
                    {documents.map((d, i) => (
                      <Check
                        key={i}
                        label={`${docTypeLabels[lang][d.doc_type] ?? d.doc_type}${d.filename ? `: ${d.filename}` : ""}`}
                        checked={picked.includes(i)}
                        onChange={() => setPicked((l) => toggle(l, i))}
                      />
                    ))}
                  </fieldset>
                )}
                <div className="flex flex-col gap-1">
                  <Check label={r2t(lang, "bundleRedact")} checked={redact} onChange={() => setRedact((v) => !v)} describedBy="redact-help" />
                  <p id="redact-help" className="pl-9 text-sm text-muted">
                    {r2t(lang, "bundleRedactHelp")}
                  </p>
                </div>
              </div>
            }
            extra={
              bundle.data && (
                <div className="flex flex-col gap-2 text-sm text-ink">
                  <div>
                    <p className="font-semibold">{r2t(lang, "bundleLeftOut")}</p>
                    {bundle.data.left_out.length ? (
                      <ul className="list-disc pl-5">
                        {bundle.data.left_out.map((x) => (
                          <li key={x}>{x}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-muted">{r2t(lang, "bundleNothing")}</p>
                    )}
                  </div>
                  <p className="text-muted">{r2t(lang, "bundleLimits")}</p>
                </div>
              )
            }
          />
        </li>
      </ul>
    </section>
  );
}

function Check({
  label,
  checked,
  onChange,
  describedBy,
}: {
  label: string;
  checked: boolean;
  onChange: () => void;
  describedBy?: string;
}) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-3 rounded-lg px-1 text-ink hover:bg-surface-2">
      <input
        type="checkbox"
        checked={checked}
        onChange={onChange}
        aria-describedby={describedBy}
        className="size-6 shrink-0 accent-[var(--color-brand,#0f5e57)]"
      />
      <span>{label}</span>
    </label>
  );
}

function DraftCard({
  lang,
  id,
  icon: Icon,
  title,
  body,
  preview,
  tag,
  controls,
  extra,
  onDownload,
}: {
  lang: Lang;
  id: string;
  icon: LucideIcon;
  title: string;
  body: string;
  preview: { data?: DraftPreview; mocked: boolean; failed: boolean; loading: boolean };
  tag?: boolean;
  controls?: ReactNode;
  extra?: ReactNode;
  onDownload: () => Promise<ApiResult<Blob>>;
}) {
  const uid = useId();
  const [open, setOpen] = useState(false);
  const [state, setState] = useState<"idle" | "building" | "done" | "error">("idle");
  const data = preview.data;

  async function download() {
    if (!data) return;
    setState("building");
    try {
      const r = await onDownload();
      saveBlob(r.data, data.filename);
      setState("done");
    } catch {
      setState("error");
    }
  }

  const headingId = `${uid}-h`;
  const regionId = `${uid}-preview`;
  return (
    <article
      aria-labelledby={headingId}
      className="flex flex-col gap-4 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)] sm:p-6"
    >
      <div className="flex flex-wrap items-center gap-3">
        <span className="flex size-11 items-center justify-center rounded-2xl bg-brand-soft">
          <Icon aria-hidden className="size-6 text-brand" />
        </span>
        <h3 id={headingId} className="font-display text-xl font-semibold text-ink">
          {title}
        </h3>
        {tag !== undefined && (
          <Tag tone={tag ? "brand" : "neutral"} icon={tag ? CircleCheck : undefined}>
            {r2t(lang, tag ? "suggested" : "optional")}
          </Tag>
        )}
      </div>
      <p className="max-w-2xl text-ink">{body}</p>
      {controls}
      {extra}
      <div className="flex flex-col gap-2 sm:flex-row">
        <Button
          variant="secondary"
          aria-expanded={open}
          aria-controls={regionId}
          onClick={() => setOpen((o) => !o)}
          id={`${id}-preview-btn`}
        >
          {open ? <EyeOff aria-hidden className="size-5" /> : <Eye aria-hidden className="size-5" />}
          {r2t(lang, open ? "hidePreview" : "preview")}
          <span className="sr-only">: {title}</span>
        </Button>
        <Button onClick={download} disabled={!data || state === "building"} aria-busy={state === "building"} id={`${id}-download-btn`}>
          {state === "building" ? <Spinner /> : <Download aria-hidden className="size-5" />}
          {state === "building" ? r2t(lang, "building") : r2t(lang, "download")}
          <span className="sr-only">: {title}</span>
        </Button>
      </div>
      <div aria-live="polite" className="flex flex-col gap-2">
        {state === "done" && (
          <p className="flex items-center gap-2 rounded-xl bg-ok-soft p-3 font-medium text-ok">
            <CircleCheck aria-hidden className="size-5" />
            {r2t(lang, "ready")}
          </p>
        )}
        {state === "error" && (
          <p role="alert" className="flex items-center gap-2 rounded-xl bg-danger-soft p-3 font-medium text-danger">
            <TriangleAlert aria-hidden className="size-5" />
            {r2t(lang, "error")}
          </p>
        )}
        {preview.loading && <p className="text-sm text-muted">{r2t(lang, "loading")}</p>}
        {preview.failed && <p className="text-sm text-danger">{r2t(lang, "loadError")}</p>}
      </div>
      <div id={regionId} hidden={!open}>
        {open && data && (
          <div className="flex flex-col gap-2">
            {data.size_bytes > 0 && (
              <p className="text-sm text-muted">
                {r2t(lang, "fileInfo", {
                  name: data.filename,
                  kb: Math.max(1, Math.round(data.size_bytes / 1024)),
                  pages: data.pages,
                  pageWord: r2t(lang, data.pages === 1 ? "page" : "pages"),
                })}
              </p>
            )}
            {preview.mocked && <p className="text-sm text-muted">{r2t(lang, "demoNote")}</p>}
            <div
              role="region"
              tabIndex={0}
              aria-label={r2t(lang, "previewOf", { name: title })}
              lang={lang}
              className="max-h-[28rem] overflow-auto rounded-2xl border border-line-strong bg-white p-5 text-ink"
            >
              <Blocks blocks={data.blocks} />
            </div>
          </div>
        )}
      </div>
    </article>
  );
}

function Blocks({ blocks }: { blocks: DraftBlock[] }) {
  const out: ReactNode[] = [];
  for (let i = 0; i < blocks.length; i++) {
    const [kind, text] = blocks[i];
    if (kind === "bullet" || kind === "check" || kind === "check_done") {
      const items: DraftBlock[] = [];
      const start = i;
      while (i < blocks.length && ["bullet", "check", "check_done"].includes(blocks[i][0])) items.push(blocks[i++]);
      i--;
      out.push(
        <ul key={start} className="my-1 flex flex-col gap-1 text-sm">
          {items.map(([k, t], j) => (
            <li key={j} className="flex gap-2">
              <span aria-hidden className="mt-0.5 shrink-0 font-mono text-xs">
                {k === "bullet" ? "-" : k === "check_done" ? "[x]" : "[ ]"}
              </span>
              <span>{t}</span>
            </li>
          ))}
        </ul>,
      );
      continue;
    }
    if (kind === "rule") out.push(<hr key={i} className="my-3 border-line-strong" />);
    else if (kind === "gap") out.push(<div key={i} className="h-2" />);
    else if (kind === "title") out.push(<p key={i} className="font-display text-xl font-semibold">{text}</p>);
    else if (kind === "h2") out.push(<p key={i} className="mt-3 border-b border-line-strong pb-1 text-base font-bold">{text}</p>);
    else if (kind === "h3" || kind === "bold") out.push(<p key={i} className="mt-2 text-sm font-semibold">{text}</p>);
    else if (kind === "box") out.push(<p key={i} className="my-2 rounded-lg bg-sand px-3 py-2 text-sm font-bold">{text}</p>);
    else if (kind === "small") out.push(<p key={i} className="mt-1 text-xs break-words text-muted">{text}</p>);
    else if (kind === "note") out.push(<p key={i} className="mt-1 text-sm italic">{text}</p>);
    else out.push(<p key={i} className="mt-1 text-sm break-words">{text}</p>);
  }
  return <>{out}</>;
}
