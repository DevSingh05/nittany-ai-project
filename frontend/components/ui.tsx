"use client";

import { CircleCheck, CircleHelp, LoaderCircle, ShieldCheck, TriangleAlert, type LucideIcon } from "lucide-react";
import { useSyncExternalStore, type ButtonHTMLAttributes, type ReactNode } from "react";
import type { Status } from "@/lib/types";

type Variant = "primary" | "secondary" | "ghost" | "quiet";
type Size = "md" | "sm";

const variants: Record<Variant, string> = {
  primary:
    "bg-brand text-white shadow-[0_1px_0_rgb(255_255_255/0.15)_inset,0_1px_2px_rgb(15_94_87/0.35)] hover:bg-brand-dark active:translate-y-px disabled:bg-brand/55 disabled:shadow-none",
  secondary:
    "border-2 border-brand/80 bg-surface text-brand hover:border-brand hover:bg-brand-tint active:translate-y-px disabled:opacity-60",
  ghost: "text-brand underline-offset-4 hover:underline disabled:opacity-60",
  quiet: "border border-line-strong bg-surface text-ink hover:bg-sand active:translate-y-px disabled:opacity-60",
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
      className={`inline-flex items-center justify-center gap-2 rounded-xl font-semibold transition-[background-color,border-color,transform,box-shadow] duration-150 disabled:cursor-not-allowed ${sizes[size]} ${variants[variant]} ${className}`}
      {...props}
    />
  );
}

export function Spinner({ className = "size-5" }: { className?: string }) {
  return <LoaderCircle aria-hidden className={`animate-spin motion-reduce:animate-none ${className}`} />;
}

/** Page title block shared by every step: small eyebrow, display heading, one-line intro. */
export function PageHeader({ eyebrow, title, intro }: { eyebrow?: string; title: string; intro?: ReactNode }) {
  return (
    <div className="flex animate-rise flex-col gap-2">
      {eyebrow && <p className="text-sm font-semibold tracking-wide text-clay uppercase">{eyebrow}</p>}
      <h1 id="step-heading" tabIndex={-1} className="font-display text-3xl leading-tight font-semibold text-ink sm:text-4xl">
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
    neutral: "bg-sand text-ink",
    ok: "bg-ok-soft text-ok",
    warn: "bg-warn-soft text-warn",
    danger: "bg-danger-soft text-danger",
    brand: "bg-brand-soft text-brand-dark",
  };
  return (
    <span
      className={`inline-flex max-w-full items-center gap-1 rounded-2xl px-2.5 py-1 text-xs leading-snug font-semibold ${tones[tone]} ${className}`}
    >
      {Icon && <Icon aria-hidden className="size-3.5 shrink-0" />}
      {children}
    </span>
  );
}

export const STATUS_STYLE: Record<
  Status,
  { icon: LucideIcon; card: string; band: string; chip: string; iconColor: string; ring: string }
> = {
  exempt: {
    icon: ShieldCheck,
    card: "border-indigo-200/90",
    band: "bg-gradient-to-br from-indigo-50/90 via-indigo-50/40 to-white text-indigo-950",
    chip: "bg-indigo-700 text-white shadow-sm",
    iconColor: "text-indigo-700",
    ring: "ring-indigo-200/70",
  },
  compliant: {
    icon: CircleCheck,
    card: "border-emerald-200/90",
    band: "bg-gradient-to-br from-emerald-50/90 via-emerald-50/40 to-white text-emerald-950",
    chip: "bg-emerald-700 text-white shadow-sm",
    iconColor: "text-emerald-700",
    ring: "ring-emerald-200/70",
  },
  at_risk: {
    icon: TriangleAlert,
    card: "border-rose-200/90",
    band: "bg-gradient-to-br from-rose-50/90 via-rose-50/40 to-white text-rose-950",
    chip: "bg-rose-700 text-white shadow-sm",
    iconColor: "text-rose-700",
    ring: "ring-rose-200/70",
  },
  needs_info: {
    icon: CircleHelp,
    card: "border-amber-200/90",
    band: "bg-gradient-to-br from-amber-50/90 via-amber-50/40 to-white text-amber-950",
    chip: "bg-amber-800 text-white shadow-sm",
    iconColor: "text-amber-800",
    ring: "ring-amber-200/70",
  },
};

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
