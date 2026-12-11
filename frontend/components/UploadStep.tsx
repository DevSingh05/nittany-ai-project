"use client";

import {
  ArrowRight,
  Camera,
  CircleCheck,
  ExternalLink,
  Eye,
  FileText,
  Info,
  Pencil,
  Quote,
  RefreshCw,
  ShieldCheck,
  Trash2,
  TriangleAlert,
  Upload,
  X,
  ZoomIn,
} from "lucide-react";
import Image from "next/image";
import { useEffect, useId, useRef, useState, type DragEvent, type FormEvent } from "react";
import { fieldsToConfirm } from "@/lib/facts";
import { MODEL_CARD_URL, docTypeLabels, enrollmentLabels, formatDate, humanizeKey, t } from "@/lib/i18n";
import type { ExtractedDocument, FieldValue, Lang } from "@/lib/types";
import { Button, PageHeader, Spinner, Tag } from "./ui";

export interface DocItem {
  id: string;
  name: string;
  status: "loading" | "done" | "error";
  doc?: ExtractedDocument;
  error?: string;
  file?: File;
  previewUrl?: string;
  /** Fields the person has reviewed on the confirm step. */
  reviewed?: Record<string, "confirmed" | "edited">;
}

type EditFn = (id: string, key: string, value: FieldValue, display: string) => void;

const ACCEPT = "image/*,application/pdf";

/** Fields on this item still waiting for the person to confirm or fix. */
export function pendingFields(item: DocItem): string[] {
  if (!item.doc) return [];
  return fieldsToConfirm(item.doc).filter((k) => !item.reviewed?.[k]);
}

export function UploadStep({
  lang,
  items,
  onFiles,
  onRetry,
  onRemove,
  onConfirmField,
  onEditField,
  onContinue,
}: {
  lang: Lang;
  items: DocItem[];
  onFiles: (files: File[]) => void;
  onRetry: (id: string) => void;
  onRemove: (id: string) => void;
  onConfirmField: (id: string, key: string) => void;
  onEditField: EditFn;
  onContinue: () => void;
}) {
  const fileInput = useRef<HTMLInputElement>(null);
  const cameraInput = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [lightbox, setLightbox] = useState<DocItem | null>(null);
  const busy = items.some((i) => i.status === "loading");
  const doneCount = items.filter((i) => i.status === "done").length;
  const totalConfirm = items.reduce((n, i) => n + (i.doc ? fieldsToConfirm(i.doc).length : 0), 0);
  const pending = items.reduce((n, i) => n + pendingFields(i).length, 0);
  const checkedCount = totalConfirm - pending;
  const anyToReview = totalConfirm > 0;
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
      <PageHeader title={t(lang, "uploadTitle")} intro={t(lang, "uploadIntro")} />

      {/* Consent: what goes to the model, and that nothing is stored. */}
      <aside
        aria-labelledby="consent-heading"
        className="flex gap-3 rounded-2xl border border-brand/20 bg-brand-tint p-4 sm:p-5"
      >
        <ShieldCheck aria-hidden className="mt-0.5 size-5 shrink-0 text-brand" />
        <div className="flex flex-col gap-1.5 text-sm leading-relaxed text-ink">
          <h2 id="consent-heading" className="font-semibold">
            {t(lang, "consentTitle")}
          </h2>
          <p>{t(lang, "consentBody")}</p>
          <a
            href={MODEL_CARD_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 self-start font-semibold text-brand underline underline-offset-2"
          >
            {t(lang, "consentLink")}
            <ExternalLink aria-hidden className="size-3.5" />
            <span className="sr-only">{t(lang, "opensNewTab")}</span>
          </a>
        </div>
      </aside>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`flex flex-col items-center gap-4 rounded-3xl border-2 border-dashed text-center transition-colors ${
          compact ? "p-4 sm:flex-row sm:justify-between sm:p-5 sm:text-left" : "p-6 sm:p-10"
        } ${dragging ? "border-brand bg-brand-soft" : "border-line-strong bg-surface"}`}
      >
        {!compact && (
          <span className="flex size-16 items-center justify-center rounded-2xl bg-brand-soft text-brand">
            <Upload aria-hidden className="size-7" />
          </span>
        )}
        <p className={`hidden font-semibold text-ink sm:block ${compact ? "text-base" : "text-lg"}`}>
          {dragging ? t(lang, "dropActive") : t(lang, "dropHere")}
        </p>
        {!compact && <p className="-mt-2 hidden text-muted sm:block">{t(lang, "dropOr")}</p>}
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

      <section aria-labelledby="docs-heading" className="flex flex-col gap-4">
        {anyToReview ? (
          <div className="flex flex-col gap-2 rounded-2xl border border-line bg-surface p-4 shadow-[var(--shadow-card)] sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-col gap-0.5">
              <h2 id="docs-heading" className="font-display text-2xl font-semibold text-ink">
                {t(lang, "confirmTitle")}
              </h2>
              <p className="text-sm text-muted">{t(lang, "confirmIntro")}</p>
            </div>
            <div className="flex shrink-0 flex-col gap-1.5 sm:min-w-52 sm:items-end">
              <span
                className={`inline-flex items-center gap-1.5 text-xs font-bold ${
                  pending === 0 ? "text-ok" : "text-warn"
                }`}
              >
                {pending === 0 ? (
                  <>
                    <CircleCheck aria-hidden className="size-4" />
                    {t(lang, "allReviewed")}
                  </>
                ) : (
                  t(lang, "reviewProgress", { done: checkedCount, total: totalConfirm })
                )}
              </span>
              <div aria-hidden className="h-2 w-full overflow-hidden rounded-full bg-sand">
                <div
                  className={`h-full rounded-full transition-[width] duration-300 ${
                    pending === 0 ? "bg-ok" : "bg-amber-500"
                  }`}
                  style={{ width: `${Math.round((checkedCount / totalConfirm) * 100)}%` }}
                />
              </div>
            </div>
          </div>
        ) : (
          <h2 id="docs-heading" className="sr-only">
            {doneCount === 1 ? t(lang, "docAdded") : t(lang, "docsAdded", { n: doneCount })}
          </h2>
        )}
        {items.length === 0 ? (
          <p className="flex items-center gap-3 rounded-2xl border border-line bg-surface-2 p-4 text-muted">
            <FileText aria-hidden className="size-5 shrink-0" />
            {t(lang, "noDocsYet")}
          </p>
        ) : (
          <ul className="flex flex-col gap-4">
            {items.map((item) => (
              <li key={item.id} className="animate-rise">
                <DocCard
                  lang={lang}
                  item={item}
                  onRetry={onRetry}
                  onRemove={onRemove}
                  onConfirmField={onConfirmField}
                  onEditField={onEditField}
                  onPreview={() => setLightbox(item)}
                />
              </li>
            ))}
          </ul>
        )}
      </section>

      {lightbox && lightbox.previewUrl && (
        <DocLightbox item={lightbox} lang={lang} onClose={() => setLightbox(null)} />
      )}

      <div className="sticky bottom-0 -mx-4 flex flex-col gap-3 border-t border-line bg-background/95 px-4 py-4 backdrop-blur sm:static sm:mx-0 sm:flex-row sm:items-center sm:justify-end sm:bg-transparent sm:px-0 sm:pt-5 sm:pb-0 sm:backdrop-blur-none">
        <p aria-live="polite" className="text-center text-sm font-medium text-warn sm:mr-auto sm:text-left">
          {pending > 0 && !busy
            ? pending === 1
              ? t(lang, "confirmRemainingOne")
              : t(lang, "confirmRemaining", { n: pending })
            : ""}
        </p>
        {doneCount === 0 && (
          <Button variant="ghost" onClick={onContinue} disabled={busy}>
            {t(lang, "skipDocs")}
          </Button>
        )}
        {doneCount > 0 && (
          <Button onClick={onContinue} disabled={busy || pending > 0}>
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
  const bar = level === "high" ? "bg-ok" : level === "med" ? "bg-amber-500" : "bg-danger";
  return (
    <div className="flex flex-col gap-1.5">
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
        className="h-1.5 overflow-hidden rounded-full bg-sand"
      >
        <div className={`h-full rounded-full ${bar} transition-[width] duration-500`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

function Thumb({
  src,
  alt,
  lang,
  onClick,
}: {
  src?: string;
  alt: string;
  lang: Lang;
  onClick?: () => void;
}) {
  const [broken, setBroken] = useState(false);
  if (!src || broken || src.toLowerCase().endsWith(".pdf")) {
    return (
      <span className="flex size-16 shrink-0 items-center justify-center rounded-xl bg-sand text-muted sm:size-20">
        <FileText aria-hidden className="size-7" />
      </span>
    );
  }
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={`${t(lang, "viewFullDoc")}: ${alt}`}
      className="group relative size-16 shrink-0 overflow-hidden rounded-xl border border-line bg-sand sm:size-20"
    >
      <Image
        src={src}
        alt={alt}
        width={80}
        height={80}
        unoptimized
        onError={() => setBroken(true)}
        className="size-full object-cover object-top transition-transform duration-200 group-hover:scale-105"
      />
      <span
        aria-hidden
        className="absolute right-1 bottom-1 flex size-6 items-center justify-center rounded-md bg-ink/75 text-white opacity-90 shadow-xs transition-opacity group-hover:opacity-100"
      >
        <ZoomIn className="size-3.5" />
      </span>
    </button>
  );
}

function DocLightbox({ item, lang, onClose }: { item: DocItem; lang: Lang; onClose: () => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  if (!item.previewUrl) return null;
  const title = item.doc ? (docTypeLabels[lang][item.doc.doc_type] ?? item.doc.doc_type) : item.name;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="lightbox-title"
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink/70 p-4 backdrop-blur-xs"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="flex max-h-[90vh] w-full max-w-2xl animate-rise flex-col overflow-hidden rounded-3xl border border-line bg-surface shadow-[var(--shadow-lift)]"
      >
        <div className="flex items-center justify-between gap-3 border-b border-line px-5 py-3.5">
          <div className="min-w-0">
            <h3 id="lightbox-title" className="truncate font-display text-lg font-semibold text-ink">
              {title}
            </h3>
            <p className="truncate text-xs text-muted">{item.name}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={t(lang, "closeModal")}
            className="flex size-10 shrink-0 items-center justify-center rounded-xl border border-line bg-surface-2 text-ink hover:bg-sand"
          >
            <X aria-hidden className="size-5" />
          </button>
        </div>
        <div className="overflow-auto bg-sand/50 p-4">
          <Image
            src={item.previewUrl}
            alt={item.name}
            width={1000}
            height={1400}
            unoptimized
            className="mx-auto h-auto max-h-[65vh] w-auto rounded-xl border border-line bg-white object-contain shadow-sm"
          />
        </div>
        {item.doc?.summary && (
          <p className="border-t border-line bg-surface-2 px-5 py-3 text-sm leading-relaxed text-ink">
            {item.doc.summary}
          </p>
        )}
      </div>
    </div>
  );
}

function DocCard({
  lang,
  item,
  onRetry,
  onRemove,
  onConfirmField,
  onEditField,
  onPreview,
}: {
  lang: Lang;
  item: DocItem;
  onRetry: (id: string) => void;
  onRemove: (id: string) => void;
  onConfirmField: (id: string, key: string) => void;
  onEditField: EditFn;
  onPreview: () => void;
}) {
  const doc = item.doc;
  const toConfirm = doc ? fieldsToConfirm(doc) : [];
  // Fields to check come first, so they're the first thing a person sees.
  const fields = doc
    ? Object.entries(doc.fields ?? {}).sort(
        ([a], [b]) => Number(toConfirm.includes(b)) - Number(toConfirm.includes(a)),
      )
    : [];
  const hardToRead =
    !!doc && (doc.confidence < 0.7 || Object.values(doc.field_confidence ?? {}).some((c) => c < 0.6));
  const open = pendingFields(item).length;

  return (
    <article
      aria-busy={item.status === "loading"}
      className={`flex flex-col gap-4 rounded-2xl border bg-surface p-4 shadow-[var(--shadow-card)] sm:p-5 ${
        open > 0 ? "border-amber-300" : "border-line"
      }`}
    >
      <div className="flex gap-4">
        <Thumb src={item.previewUrl} alt={item.name} lang={lang} onClick={onPreview} />
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          {item.status === "loading" && (
            <>
              <p className="flex items-center gap-2 font-semibold text-ink" role="status">
                <Spinner className="size-5 text-brand" />
                {t(lang, "reading", { file: item.name })}
              </p>
              <div aria-hidden className="mt-1 flex flex-col gap-2">
                <span className="skeleton h-3 w-11/12" />
                <span className="skeleton h-3 w-2/3" />
              </div>
            </>
          )}
          {item.status === "error" && (
            <div role="alert" className="flex flex-col gap-1">
              <p className="flex items-center gap-2 font-semibold text-danger">
                <TriangleAlert aria-hidden className="size-5" />
                {t(lang, "readFailed")}
              </p>
              <p className="text-sm text-muted">{item.error}</p>
            </div>
          )}
          {doc && (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-lg font-semibold text-ink">{docTypeLabels[lang][doc.doc_type] ?? doc.doc_type}</h3>
                {toConfirm.length > 0 &&
                  (open > 0 ? (
                    <Tag icon={Eye} tone="warn">
                      {t(lang, "confirmNeeded")}
                    </Tag>
                  ) : (
                    <Tag icon={CircleCheck} tone="ok">
                      {t(lang, "confirmedLabel")}
                    </Tag>
                  ))}
              </div>
              <p className="leading-relaxed text-ink">{doc.summary}</p>
            </>
          )}
          <p className="truncate text-sm text-muted">{item.name}</p>
        </div>
      </div>

      {hardToRead && (
        <p className="flex items-start gap-2 rounded-xl bg-warn-soft p-3 text-sm text-warn">
          <TriangleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
          {t(lang, "couldntRead")}
        </p>
      )}

      {doc && fields.length > 0 && (
        <div className="flex flex-col gap-2">
          <h4 className="text-xs font-semibold tracking-wide text-muted uppercase">{t(lang, "keyFields")}</h4>
          <ul className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {fields.map(([k, v]) => (
              <FieldRow
                key={k}
                lang={lang}
                itemId={item.id}
                fieldKey={k}
                value={v}
                confidence={doc.field_confidence?.[k]}
                quote={doc.field_quotes?.[k]}
                needs={toConfirm.includes(k)}
                review={item.reviewed?.[k]}
                onConfirm={onConfirmField}
                onEdit={onEditField}
              />
            ))}
          </ul>
        </div>
      )}

      {doc && <Confidence value={doc.confidence} lang={lang} />}

      <div className="flex flex-wrap justify-end gap-2">
        {item.status === "error" && item.file && (
          <Button variant="secondary" size="sm" onClick={() => onRetry(item.id)}>
            <RefreshCw aria-hidden className="size-4" />
            {t(lang, "tryAgain")}
          </Button>
        )}
        {item.status !== "loading" && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onRemove(item.id)}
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

function FieldConfidenceTag({ value, lang }: { value: number; lang: Lang }) {
  if (value >= 0.9)
    return (
      <Tag icon={CircleCheck} tone="ok">
        {t(lang, "fieldConfHigh")} · {Math.round(value * 100)}%
      </Tag>
    );
  if (value >= 0.75) return <Tag>{`${t(lang, "fieldConfMed")} · ${Math.round(value * 100)}%`}</Tag>;
  return (
    <Tag icon={TriangleAlert} tone="warn">
      {t(lang, "fieldConfLow")} · {Math.round(value * 100)}%
    </Tag>
  );
}

function FieldRow({
  lang,
  itemId,
  fieldKey,
  value,
  confidence,
  quote,
  needs,
  review,
  onConfirm,
  onEdit,
}: {
  lang: Lang;
  itemId: string;
  fieldKey: string;
  value: FieldValue;
  confidence?: number;
  quote?: string;
  needs: boolean;
  review?: "confirmed" | "edited";
  onConfirm: (id: string, key: string) => void;
  onEdit: EditFn;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const inputId = useId();
  const label = humanizeKey(fieldKey);
  const open = needs && !review;
  const isDate = typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value);

  function startEdit() {
    setDraft(value === null || value === undefined ? "" : String(value));
    setEditing(true);
  }

  function save(e: FormEvent) {
    e.preventDefault();
    let next: FieldValue = draft.trim();
    if (typeof value === "number") {
      const n = Number(String(next).replace(/[$,\s]/g, ""));
      if (!Number.isFinite(n)) return;
      next = n;
    } else if (typeof value === "boolean") {
      next = draft === "true";
    }
    onEdit(itemId, fieldKey, next, formatValue(fieldKey, next, lang));
    setEditing(false);
  }

  return (
    <li
      className={`flex flex-col gap-2 rounded-xl p-3 ${
        open ? "border-2 border-amber-300 bg-warn-soft/60 sm:col-span-2" : needs ? "bg-ok-soft/50 sm:col-span-2" : "bg-surface-2"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <span className="text-sm text-muted">{label}</span>
        <span className="text-right font-semibold text-ink tabular-nums">{formatValue(fieldKey, value, lang)}</span>
      </div>

      {(confidence !== undefined || open || review || quote) && (
        <div className="flex flex-wrap items-center gap-1.5">
          {open && (
            <Tag icon={Eye} tone="warn">
              {t(lang, "confirmNeeded")}
            </Tag>
          )}
          {review && (
            <Tag icon={review === "edited" ? Pencil : CircleCheck} tone="ok">
              {t(lang, review === "edited" ? "editedLabel" : "confirmedLabel")}
            </Tag>
          )}
          {confidence !== undefined && !review && <FieldConfidenceTag value={confidence} lang={lang} />}
          {quote && (
            <details className="group text-sm open:basis-full">
              <summary className="ml-1 inline-flex min-h-8 cursor-pointer items-center gap-1 rounded font-medium text-brand hover:underline">
                <Quote aria-hidden className="size-3.5" />
                {t(lang, "sourceQuote")}
              </summary>
              <blockquote
                lang="en"
                className="mt-1 rounded-lg border-l-4 border-brand/40 bg-surface px-3 py-2 font-mono text-[13px] break-words text-ink"
              >
                “{quote}”
              </blockquote>
            </details>
          )}
        </div>
      )}

      {open && !editing && (
        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => onConfirm(itemId, fieldKey)}>
            <CircleCheck aria-hidden className="size-4" />
            {t(lang, "confirmBtn")}
            <span className="sr-only">: {label}</span>
          </Button>
          <Button size="sm" variant="quiet" onClick={startEdit}>
            <Pencil aria-hidden className="size-4" />
            {t(lang, "editBtn")}
            <span className="sr-only">: {label}</span>
          </Button>
        </div>
      )}

      {editing && (
        <form onSubmit={save} className="flex flex-col gap-2">
          <label htmlFor={inputId} className="text-sm font-medium text-ink">
            {t(lang, "editFieldLabel", { field: label })}
          </label>
          {typeof value === "boolean" ? (
            <select
              id={inputId}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              autoFocus
              className="min-h-11 rounded-xl border-2 border-line-strong bg-surface px-3 text-base text-ink focus:border-brand"
            >
              <option value="true">{t(lang, "yes")}</option>
              <option value="false">{t(lang, "no")}</option>
            </select>
          ) : (
            <input
              id={inputId}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              type={isDate ? "date" : "text"}
              inputMode={typeof value === "number" ? "decimal" : undefined}
              autoFocus
              autoComplete="off"
              className="min-h-11 rounded-xl border-2 border-line-strong bg-surface px-3 text-base text-ink focus:border-brand"
            />
          )}
          <div className="flex gap-2">
            <Button size="sm" type="submit">
              {t(lang, "saveBtn")}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setEditing(false)}>
              {t(lang, "cancelBtn")}
            </Button>
          </div>
        </form>
      )}
    </li>
  );
}
