import { FlaskConical } from "lucide-react";
import { USE_MOCKS } from "@/lib/api";
import { t } from "@/lib/i18n";
import type { Lang } from "@/lib/types";

/**
 * Full-width notice for an offline demo build (NEXT_PUBLIC_USE_MOCKS=true). It sits in the page header on
 * every step and cannot be dismissed. Renders nothing in a normal build.
 */
export function OfflineDemoBanner({ lang }: { lang: Lang }) {
  if (!USE_MOCKS) return null;
  return (
    <div role="note" data-testid="offline-demo-banner" className="border-b border-warn bg-warn-soft text-warn">
      <p className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-2 gap-y-0.5 px-4 py-2 text-base leading-snug sm:px-6">
        <FlaskConical aria-hidden className="size-5 shrink-0" />
        <strong className="font-semibold">{t(lang, "offlineDemoBanner")}</strong>
        <span className="text-sm">{t(lang, "offlineDemoBannerHelp")}</span>
      </p>
    </div>
  );
}
