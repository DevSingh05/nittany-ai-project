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
} from "lucide-react";
import Image from "next/image";
import { useEffect, useId, useRef, useState, type DragEvent, type FormEvent } from "react";
import { USE_MOCKS, getServerInfo } from "@/lib/api";
import { fieldsToConfirm } from "@/lib/facts";
import { docTypeLabels, enrollmentLabels, formatDate, humanizeKey, t } from "@/lib/i18n";
import { withLang } from "@/lib/lang";
import type { ExtractedDocument, FieldValue, Lang, ServerInfo } from "@/lib/types";
import { uploadNotice } from "@/lib/upload-notice";
import { Button, PageHeader, Spinner, Tag } from "@/components/shared/ui";

export interface DocItem {
  id: string;
  name: string;
  status: "loading" | "done" | "error";
  /** While loading an upload: shrinking the photo in the browser, then sending it to be read. */
  stage?: "preparing" | "reading";
  doc?: ExtractedDocument;
  error?: string;
  file?: File;
  previewUrl?: string;
  /** Fields the person has reviewed on the confirm step. */
  reviewed?: Record<string, "confirmed" | "edited">;
}

type EditFn = (id: string, key: string, value: FieldValue, display: string) => void;

// HEIC is listed by extension too: some browsers don't count it under image/*.
const ACCEPT = "image/*,.heic,.heif,application/pdf";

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
  const busy = items.some((i) => i.status === "loading");
  const doneCount = items.filter((i) => i.status === "done").length;
  const pending = items.reduce((n, i) => n + pendingFields(i).length, 0);
  const anyToReview = items.some((i) => i.doc && fieldsToConfirm(i.doc).length > 0);
  const compact = items.length > 0;
  // How the server is set up, so the notice can say where a document goes. Null until it answers or if it fails.
  const [serverInfo, setServerInfo] = useState<ServerInfo | null>(null);
  useEffect(() => {
    let live = true;
    getServerInfo()
      .then((info) => live && setServerInfo(info))
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);
  const notice = uploadNotice(lang, serverInfo, USE_MOCKS);

  function take(list: FileList | null) {
    // Every file goes on: one we can't use shows up in the list with the reason (lib/upload-prep.ts).
    const files = Array.from(list ?? []);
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

      {/* Consent: where a document goes and who keeps it, for the way this server is set up. */}
      <aside
        aria-labelledby="consent-heading"
        className="flex gap-3 rounded-2xl border border-brand/20 bg-brand-tint p-4 sm:p-5"
      >
        <ShieldCheck aria-hidden className="mt-0.5 size-5 shrink-0 text-brand" />
        <div className="flex flex-col gap-1.5 text-sm leading-relaxed text-ink">
          <h2 id="consent-heading" className="font-semibold">
            {t(lang, "consentTitle")}
          </h2>
          <div aria-live="polite" className="flex flex-col gap-1.5" data-notice={notice.kind}>
            {notice.paragraphs.map((para) => (
              <p key={para}>{para}</p>
            ))}
          </div>
          {notice.terms && (
            <a
              href={notice.terms.href}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 self-start font-semibold text-brand underline underline-offset-2"
            >
              {notice.terms.label}
              <ExternalLink aria-hidden className="size-3.5" />
              <span className="sr-only">{t(lang, "opensNewTab")}</span>
            </a>
          )}
          <a
            href={withLang("/privacy", lang)}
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
        className={`flex flex-col items-center gap-4 rounded-2xl border border-dashed text-center transition-colors ${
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
        <p className="flex items-start gap-2 rounded-xl bg-brand-tint p-3 text-sm text-ink">
          <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
          {t(lang, "englishOnlyNote")}
        </p>
      )}

      <section aria-labelledby="docs-heading" className="flex flex-col gap-4">
        {anyToReview ? (
          <div className="flex flex-col gap-1">
            <h2 id="docs-heading" className="font-display text-2xl font-semibold text-ink">
              {t(lang, "confirmTitle")}
            </h2>
            <p className="text-muted">{t(lang, "confirmIntro")}</p>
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
                />
              </li>
            ))}
          </ul>
        )}
      </section>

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

/** Two steps for an upload: 1 shrink the photo on this device, 2 send it and read it. */
function UploadProgress({ lang, step }: { lang: Lang; step: 1 | 2 }) {
  const label = t(lang, "uploadProgress", { n: step });
  return (
    <div className="flex items-center gap-2">
      <div
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={2}
        aria-valuenow={step}
        aria-valuetext={label}
        className="flex h-1.5 w-24 gap-1"
      >
        <span className="h-full flex-1 rounded-full bg-brand" />
        <span className={`h-full flex-1 rounded-full ${step === 2 ? "bg-brand" : "bg-sand"}`} />
      </div>
      <span className="text-sm text-muted">{label}</span>
    </div>
  );
}

function Thumb({ src, alt }: { src?: string; alt: string }) {
  const [broken, setBroken] = useState(false);
  if (!src || broken || src.toLowerCase().endsWith(".pdf")) {
    return (
      <span className="flex size-20 shrink-0 items-center justify-center rounded-xl bg-sand text-muted sm:size-28">
        <FileText aria-hidden className="size-7" />
      </span>
    );
  }
  return (
    <Image
      src={src}
      alt={alt}
      width={112}
      height={112}
      unoptimized
      onError={() => setBroken(true)}
      className="size-20 shrink-0 rounded-xl border border-line-strong bg-sand object-cover object-top sm:size-28"
    />
  );
}

function DocCard({
  lang,
  item,
  onRetry,
  onRemove,
  onConfirmField,
  onEditField,
}: {
  lang: Lang;
  item: DocItem;
  onRetry: (id: string) => void;
  onRemove: (id: string) => void;
  onConfirmField: (id: string, key: string) => void;
  onEditField: EditFn;
}) {
  const doc = item.doc;
  const toConfirm = doc ? fieldsToConfirm(doc) : [];
  // Fields to check come first, so they're the first thing a person sees.
  const fields = doc
    ? Object.entries(doc.fields ?? {}).sort(
        ([a], [b]) => Number(toConfirm.includes(b)) - Number(toConfirm.includes(a)),
      )
    : [];
  // A demo-mode "not read" result is not a blurry photo: the demo banner explains it instead.
  const notRead = !!doc?.demo && doc.doc_type === "other";
  const hardToRead =
    !!doc && !notRead && (doc.confidence < 0.7 || Object.values(doc.field_confidence ?? {}).some((c) => c < 0.6));
  const open = pendingFields(item).length;

  return (
    <article
      aria-busy={item.status === "loading"}
      className={`flex flex-col gap-4 rounded-2xl border bg-surface p-4 sm:p-5 ${
        open > 0 ? "border-amber-400 ring-2 ring-amber-200/70" : "border-line"
      }`}
    >
      <div className="flex gap-4">
        <Thumb src={item.previewUrl} alt={item.name} />
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          {item.status === "loading" && (
            <>
              <p className="flex items-center gap-2 font-semibold text-ink" role="status">
                <Spinner className="size-5 text-brand" />
                {t(lang, item.stage === "preparing" ? "preparing" : "reading", { file: item.name })}
              </p>
              {item.stage && <UploadProgress lang={lang} step={item.stage === "preparing" ? 1 : 2} />}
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
        open
          ? "border border-amber-400 bg-warn-soft sm:col-span-2"
          : needs
            ? "border border-ok/20 bg-ok-soft/50 sm:col-span-2"
            : "border border-line/70 bg-surface-2"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <span className="shrink-0 text-sm text-muted">{label}</span>
        <span className="min-w-0 text-right font-semibold break-words text-ink tabular-nums">{formatValue(fieldKey, value, lang)}</span>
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
                className="mt-1 rounded-lg border-l-2 border-brand/40 bg-surface px-3 py-2 font-mono text-[13px] break-words text-ink"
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
              className="min-h-11 rounded-xl border border-line-strong bg-surface px-3 text-base text-ink focus:border-brand"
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
              className="min-h-11 rounded-xl border border-line-strong bg-surface px-3 text-base text-ink focus:border-brand"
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
