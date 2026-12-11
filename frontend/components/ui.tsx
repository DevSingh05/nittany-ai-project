"use client";

import { CircleCheck, CircleHelp, LoaderCircle, ShieldCheck, TriangleAlert, type LucideIcon } from "lucide-react";
import { useSyncExternalStore, type ButtonHTMLAttributes } from "react";
import type { Status } from "@/lib/types";

type Variant = "primary" | "secondary" | "ghost";

const variants: Record<Variant, string> = {
  primary: "bg-brand text-white hover:bg-brand-dark shadow-sm disabled:bg-brand/60",
  secondary: "border-2 border-brand bg-white text-brand hover:bg-brand-soft disabled:opacity-60",
  ghost: "text-brand underline-offset-4 hover:underline disabled:opacity-60",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      type="button"
      className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-xl px-5 py-3 text-base font-semibold transition-colors disabled:cursor-not-allowed ${variants[variant]} ${className}`}
      {...props}
    />
  );
}

export function Spinner({ className = "size-5" }: { className?: string }) {
  return <LoaderCircle aria-hidden className={`animate-spin ${className}`} />;
}

export const STATUS_STYLE: Record<
  Status,
  { icon: LucideIcon; card: string; band: string; chip: string; iconColor: string }
> = {
  exempt: {
    icon: ShieldCheck,
    card: "border-indigo-300",
    band: "bg-indigo-50 text-indigo-950",
    chip: "bg-indigo-700 text-white",
    iconColor: "text-indigo-700",
  },
  compliant: {
    icon: CircleCheck,
    card: "border-emerald-300",
    band: "bg-emerald-50 text-emerald-950",
    chip: "bg-emerald-700 text-white",
    iconColor: "text-emerald-700",
  },
  at_risk: {
    icon: TriangleAlert,
    card: "border-rose-300",
    band: "bg-rose-50 text-rose-950",
    chip: "bg-rose-700 text-white",
    iconColor: "text-rose-700",
  },
  needs_info: {
    icon: CircleHelp,
    card: "border-amber-300",
    band: "bg-amber-50 text-amber-950",
    chip: "bg-amber-800 text-white",
    iconColor: "text-amber-800",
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

export function daysBetween(fromIso: string, toIso: string): number {
  const [a, b] = [fromIso, toIso].map((s) => {
    const [y, m, d] = s.split("-").map(Number);
    return Date.UTC(y, m - 1, d);
  });
  return Math.round((b - a) / 86_400_000);
}
