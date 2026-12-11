"use client";

import { ArrowRight, Camera, FileText, Info, RefreshCw, Trash2, Upload } from "lucide-react";
import Image from "next/image";
import { useRef, useState, type DragEvent } from "react";
import { docTypeLabels, enrollmentLabels, formatDate, humanizeKey, t } from "@/lib/i18n";
import type { ExtractedDocument, FieldValue, Lang } from "@/lib/types";
import { Button, Spinner } from "./ui";

export interface DocItem {
  id: string;
  name: string;
  status: "loading" | "done" | "error";
  doc?: ExtractedDocument;
  error?: string;
  file?: File;
  previewUrl?: string;
}

const ACCEPT = "image/*,application/pdf";

export function UploadStep({
  lang,
  items,
  onFiles,
  onRetry,
  onRemove,
  onContinue,
}: {
  lang: Lang;
  items: DocItem[];
  onFiles: (files: File[]) => void;
  onRetry: (id: string) => void;
  onRemove: (id: string) => void;
  onContinue: () => void;
}) {
  const fileInput = useRef<HTMLInputElement>(null);
  const cameraInput = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const busy = items.some((i) => i.status === "loading");
  const doneCount = items.filter((i) => i.status === "done").length;
  const compact = items.length > 0;

  function take(list: FileList | null) {
    const files = Array.from(list ?? []).filter((f) => f.type.startsWith("image/") || f.type === "application/pdf");
    if (files.length) onFiles(files);
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
    take(e.dataTransfer.files);
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 id="step-heading" tabIndex={-1} className="text-3xl font-bold text-ink">
          {t(lang, "uploadTitle")}
        </h1>
        <p className="mt-2 text-lg text-muted">{t(lang, "uploadIntro")}</p>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`flex flex-col items-center gap-4 rounded-2xl border-2 border-dashed text-center transition-colors ${
          compact ? "p-4 sm:flex-row sm:justify-between sm:text-left" : "p-6 sm:p-10"
        } ${dragging ? "border-brand bg-brand-soft" : "border-line bg-white"}`}
      >
        {!compact && (
          <span className="flex size-14 items-center justify-center rounded-full bg-brand-soft text-brand">
            <Upload aria-hidden className="size-7" />
          </span>
        )}
        <p className={`hidden font-semibold text-ink sm:block ${compact ? "text-base" : "text-lg"}`}>
          {dragging ? t(lang, "dropActive") : t(lang, "dropHere")}
        </p>
        {!compact && <p className="hidden text-muted sm:block">{t(lang, "dropOr")}</p>}
        <div className="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
          <Button onClick={() => cameraInput.current?.click()}>
            <Camera aria-hidden className="size-5" />
            {t(lang, "takePhoto")}
          </Button>
          <Button variant="secondary" onClick={() => fileInput.current?.click()}>
            <FileText aria-hidden className="size-5" />
            {t(lang, "chooseFiles")}
          </Button>
        </div>
        {!compact && <p className="text-sm text-muted">{t(lang, "fileTypes")}</p>}
        <input
          ref={fileInput}
          type="file"
          accept={ACCEPT}
          multiple
          className="sr-only"
          tabIndex={-1}
          aria-hidden
          onChange={(e) => {
            take(e.target.files);
            e.target.value = "";
          }}
        />
        <input
          ref={cameraInput}
          type="file"
          accept="image/*"
          capture="environment"
          className="sr-only"
          tabIndex={-1}
          aria-hidden
          onChange={(e) => {
            take(e.target.files);
            e.target.value = "";
          }}
        />
      </div>

      {lang !== "en" && items.length > 0 && t(lang, "englishOnlyNote") && (
        <p className="flex items-start gap-2 rounded-xl bg-sky-50 p-3 text-sm text-sky-950">
          <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
          {t(lang, "englishOnlyNote")}
        </p>
      )}

      <section aria-labelledby="docs-heading" className="flex flex-col gap-3">
        <h2 id="docs-heading" className="sr-only">
          {doneCount === 1 ? t(lang, "docAdded") : t(lang, "docsAdded", { n: doneCount })}
        </h2>
        {items.length === 0 ? (
          <p className="rounded-xl bg-white/60 p-4 text-muted">{t(lang, "noDocsYet")}</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {items.map((item) => (
              <li key={item.id}>
                <DocCard lang={lang} item={item} onRetry={onRetry} onRemove={onRemove} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="flex flex-col-reverse gap-3 border-t border-line pt-5 sm:flex-row sm:justify-end">
        {doneCount === 0 && (
          <Button variant="ghost" onClick={onContinue} disabled={busy}>
            {t(lang, "skipDocs")}
          </Button>
        )}
        {doneCount > 0 && (
          <Button onClick={onContinue} disabled={busy}>
            {busy ? <Spinner /> : null}
            {t(lang, "continueToQuestions")}
            <ArrowRight aria-hidden className="size-5" />
          </Button>
        )}
      </div>
    </div>
  );
}

function formatValue(key: string, v: FieldValue, lang: Lang): string {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "boolean") return v ? t(lang, "yes") : t(lang, "no");
  if (typeof v === "number") {
    if (/(pay|income|amount|wage|earn)/i.test(key))
      return v.toLocaleString(lang === "es" ? "es-US" : "en-US", { style: "currency", currency: "USD" });
    return v.toLocaleString(lang === "es" ? "es-US" : "en-US");
  }
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return formatDate(v, lang);
  return enrollmentLabels[lang][v] ?? v;
}

function Confidence({ value, lang }: { value: number; lang: Lang }) {
  const pct = Math.round(value * 100);
  const level = value >= 0.85 ? "high" : value >= 0.65 ? "med" : "low";
  const label = t(lang, level === "high" ? "confHigh" : level === "med" ? "confMed" : "confLow");
  const bar = level === "high" ? "bg-emerald-600" : level === "med" ? "bg-amber-500" : "bg-rose-600";
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center justify-between gap-2 text-sm">
        <span className="text-muted">{t(lang, "confidence")}</span>
        <span className="font-semibold text-ink">
          {label} ({pct}%)
        </span>
      </div>
      <div
        role="meter"
        aria-label={t(lang, "confidence")}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={pct}
        aria-valuetext={`${label}, ${pct}%`}
        className="h-2 overflow-hidden rounded-full bg-stone-200"
      >
        <div className={`h-full rounded-full ${bar}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

function Thumb({ src, alt }: { src?: string; alt: string }) {
  const [broken, setBroken] = useState(false);
  if (!src || broken || src.toLowerCase().endsWith(".pdf")) {
    return (
      <span className="flex size-20 shrink-0 items-center justify-center rounded-lg bg-stone-100 text-muted">
        <FileText aria-hidden className="size-8" />
      </span>
    );
  }
  return (
    <Image
      src={src}
      alt={alt}
      width={80}
      height={80}
      unoptimized
      onError={() => setBroken(true)}
      className="size-20 shrink-0 rounded-lg border border-line bg-stone-100 object-cover"
    />
  );
}

function DocCard({
  lang,
  item,
  onRetry,
  onRemove,
}: {
  lang: Lang;
  item: DocItem;
  onRetry: (id: string) => void;
  onRemove: (id: string) => void;
}) {
  const doc = item.doc;
  const fields = doc ? Object.entries(doc.fields ?? {}) : [];
  return (
    <article
      aria-busy={item.status === "loading"}
      className="flex flex-col gap-4 rounded-2xl border border-line bg-white p-4 sm:p-5"
    >
      <div className="flex gap-4">
        <Thumb src={item.previewUrl} alt={item.name} />
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          {item.status === "loading" && (
            <p className="flex items-center gap-2 font-semibold text-ink" role="status">
              <Spinner className="size-5 text-brand" />
              {t(lang, "reading", { file: item.name })}
            </p>
          )}
          {item.status === "error" && (
            <div role="alert" className="flex flex-col gap-1">
              <p className="font-semibold text-rose-800">{t(lang, "readFailed")}</p>
              <p className="text-sm text-muted">{item.error}</p>
            </div>
          )}
          {doc && (
            <>
              <h3 className="text-lg font-bold text-ink">{docTypeLabels[lang][doc.doc_type] ?? doc.doc_type}</h3>
              <p className="text-ink">{doc.summary}</p>
            </>
          )}
          <p className="truncate text-sm text-muted">{item.name}</p>
        </div>
      </div>

      {doc && fields.length > 0 && (
        <div>
          <h4 className="mb-2 text-sm font-semibold tracking-wide text-muted uppercase">{t(lang, "keyFields")}</h4>
          <dl className="grid grid-cols-1 gap-x-6 gap-y-2 rounded-xl bg-stone-50 p-3 sm:grid-cols-2">
            {fields.map(([k, v]) => (
              <div key={k} className="flex justify-between gap-3 border-b border-stone-200 pb-1 last:border-0 sm:block sm:border-0">
                <dt className="text-sm text-muted">{humanizeKey(k)}</dt>
                <dd className="text-right font-medium text-ink sm:text-left">{formatValue(k, v, lang)}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}

      {doc && <Confidence value={doc.confidence} lang={lang} />}

      <div className="flex flex-wrap justify-end gap-2">
        {item.status === "error" && item.file && (
          <Button variant="secondary" onClick={() => onRetry(item.id)} className="min-h-10 py-2 text-sm">
            <RefreshCw aria-hidden className="size-4" />
            {t(lang, "tryAgain")}
          </Button>
        )}
        {item.status !== "loading" && (
          <Button
            variant="ghost"
            onClick={() => onRemove(item.id)}
            className="min-h-10 py-2 text-sm"
            aria-label={t(lang, "removeDoc", { file: item.name })}
          >
            <Trash2 aria-hidden className="size-4" />
            {t(lang, "remove")}
          </Button>
        )}
      </div>
    </article>
  );
}
