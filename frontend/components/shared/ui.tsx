"use client";

import {
  ChevronDown,
  CircleCheck,
  CircleHelp,
  LoaderCircle,
  RefreshCw,
  ShieldCheck,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react";
import { useState, useSyncExternalStore, type ButtonHTMLAttributes, type ReactNode } from "react";
import type { Status } from "@/lib/types";

type Variant = "primary" | "secondary" | "ghost" | "quiet";
type Size = "md" | "sm";

const variants: Record<Variant, string> = {
  primary: "border border-brand bg-brand text-white hover:bg-transparent hover:text-brand active:translate-y-px disabled:opacity-55 disabled:hover:bg-brand disabled:hover:text-white",
  secondary: "border border-brand bg-transparent text-brand hover:bg-brand-tint active:translate-y-px disabled:opacity-60",
  ghost: "text-brand underline-offset-4 hover:underline disabled:opacity-60",
  quiet: "border border-line-strong bg-transparent text-ink hover:bg-sand active:translate-y-px disabled:opacity-60",
};

const sizes: Record<Size, string> = {
  md: "min-h-12 px-5 py-3 text-base",
  sm: "min-h-11 px-4 py-2 text-sm",
};

export function Button({
  variant = "primary",
  size = "md",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: Size }) {
  return (
    <button
      type="button"
      className={`inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-[background-color,border-color,color,transform] duration-200 ease-out disabled:cursor-not-allowed ${sizes[size]} ${variants[variant]} ${className}`}
      {...props}
    />
  );
}

export function Spinner({ className = "size-5" }: { className?: string }) {
  return <LoaderCircle aria-hidden className={`animate-spin motion-reduce:animate-none ${className}`} />;
}

/**
 * A failed request: one plain sentence and a "Try again" button. Used wherever a request can fail,
 * so no screen fills the gap with made-up data.
 */
export function ErrorNotice({
  message,
  detail,
  retryLabel,
  onRetry,
  className = "",
}: {
  message: string;
  detail?: string | null;
  retryLabel: string;
  onRetry?: () => void;
  className?: string;
}) {
  return (
    <div
      role="alert"
      className={`flex flex-col items-start gap-3 rounded-xl border border-danger bg-danger-soft p-4 text-danger ${className}`}
    >
      <p className="flex items-start gap-2 font-semibold">
        <TriangleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
        {message}
      </p>
      {detail && <p className="text-sm">{detail}</p>}
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          <RefreshCw aria-hidden className="size-4" />
          {retryLabel}
        </Button>
      )}
    </div>
  );
}

/** Page title block shared by every step: small eyebrow, display heading, one-line intro. */
export function PageHeader({ eyebrow, title, intro }: { eyebrow?: string; title: string; intro?: ReactNode }) {
  return (
    <div className="flex animate-rise flex-col gap-2">
      {eyebrow && <p className="text-sm font-medium tracking-wide text-muted uppercase">{eyebrow}</p>}
      <h1 id="step-heading" tabIndex={-1} className="font-display text-3xl leading-tight font-normal text-ink sm:text-4xl">
        {title}
      </h1>
      {intro && <p className="max-w-2xl text-lg leading-relaxed text-muted">{intro}</p>}
    </div>
  );
}

/** Short tag with an icon and a word, so meaning never rests on color alone. */
export function Tag({
  icon: Icon,
  children,
  tone = "neutral",
  className = "",
}: {
  icon?: LucideIcon;
  children: ReactNode;
  tone?: "neutral" | "ok" | "warn" | "danger" | "brand";
  className?: string;
}) {
  const tones = {
    neutral: "bg-transparent text-ink",
    ok: "bg-transparent text-ok",
    warn: "bg-transparent text-warn",
    danger: "bg-transparent text-danger",
    brand: "bg-transparent text-brand-dark",
  };
  return (
    <span
      className={`inline-flex max-w-full items-center gap-1 rounded-md border border-current/25 px-2 py-0.5 text-xs leading-snug font-medium ${tones[tone]} ${className}`}
    >
      {Icon && <Icon aria-hidden className="size-3.5 shrink-0" />}
      {children}
    </span>
  );
}

export const STATUS_STYLE: Record<
  Status,
  { icon: LucideIcon; card: string; band: string; chip: string; iconColor: string }
> = {
  exempt: {
    icon: ShieldCheck,
    card: "border-teal-800",
    band: "text-teal-950",
    chip: "bg-teal-800 text-white",
    iconColor: "text-teal-800",
  },
  compliant: {
    icon: CircleCheck,
    card: "border-green-800",
    band: "text-green-950",
    chip: "bg-green-800 text-white",
    iconColor: "text-green-800",
  },
  at_risk: {
    icon: TriangleAlert,
    card: "border-rose-800",
    band: "text-rose-950",
    chip: "bg-rose-800 text-white",
    iconColor: "text-rose-800",
  },
  needs_info: {
    icon: CircleHelp,
    card: "border-amber-700",
    band: "text-amber-950",
    chip: "bg-amber-800 text-white",
    iconColor: "text-amber-800",
  },
};

/**
 * Closed-by-default disclosure with a clear control. Uses native details/summary so it works
 * with the keyboard and screen readers without extra script.
 */
export function Disclosure({
  title,
  hint,
  icon: Icon,
  children,
  defaultOpen = false,
}: {
  title: string;
  hint?: string;
  icon?: LucideIcon;
  children: ReactNode;
  defaultOpen?: boolean;
}) {
  return (
    <details open={defaultOpen || undefined} className="group border-t border-line first:border-t-0">
      <summary className="flex min-h-14 cursor-pointer items-center gap-3 rounded-lg py-3 hover:bg-sand/60">
        {Icon && <Icon aria-hidden className="size-5 shrink-0 text-brand" />}
        <span className="flex min-w-0 flex-1 flex-col sm:flex-row sm:items-baseline sm:gap-3">
          <span className="text-lg font-semibold text-ink">{title}</span>
          {hint && <span className="text-sm text-muted">{hint}</span>}
        </span>
        <ChevronDown aria-hidden className="size-5 shrink-0 text-muted transition-transform group-open:rotate-180" />
      </summary>
      <div className="flex flex-col gap-4 pt-1 pb-6">{children}</div>
    </details>
  );
}

/** Shows the first few items and hides the rest behind a "Show more" button. */
export function ShowMore<T>({
  items,
  limit = 3,
  render,
  moreLabel,
  lessLabel,
  className = "flex flex-col gap-2",
}: {
  items: T[];
  limit?: number;
  render: (item: T, index: number) => ReactNode;
  moreLabel: string;
  lessLabel: string;
  className?: string;
}) {
  const [all, setAll] = useState(false);
  const shown = all ? items : items.slice(0, limit);
  return (
    <div className="flex flex-col gap-2">
      <ul className={className}>{shown.map((it, i) => render(it, i))}</ul>
      {items.length > limit && (
        <Button variant="ghost" size="sm" className="self-start px-0" aria-expanded={all} onClick={() => setAll((v) => !v)}>
          {all ? lessLabel : moreLabel.replace("{n}", String(items.length - limit))}
        </Button>
      )}
    </div>
  );
}

const noopSubscribe = () => () => {};

/** Today's date as "YYYY-MM-DD", read only in the browser (null during server prerender). */
export function useToday(): string | null {
  return useSyncExternalStore(
    noopSubscribe,
    () => {
      const d = new Date();
      return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    },
    () => null,
  );
}

/** True when the page URL has ?tamper=1 (demo switch for the number guard). Browser only. */
export function useTamper(): boolean {
  return useSyncExternalStore(
    noopSubscribe,
    () => new URLSearchParams(window.location.search).get("tamper") === "1",
    () => false,
  );
}

export function daysBetween(fromIso: string, toIso: string): number {
  const [a, b] = [fromIso, toIso].map((s) => {
    const [y, m, d] = s.split("-").map(Number);
    return Date.UTC(y, m - 1, d);
  });
  return Math.round((b - a) / 86_400_000);
}
