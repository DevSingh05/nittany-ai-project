"use client";

import Link from "next/link";
import { BUILD, SITE } from "@/lib/site";
import { formatDate, t } from "@/lib/i18n";
import { useHtmlLang, useLang, withLang } from "@/lib/lang";
import { StampDoodle } from "@/components/shared/Doodles";

const linkClass =
  "inline-flex min-h-11 items-center text-ink underline decoration-line-strong underline-offset-4 hover:decoration-brand hover:text-brand";

/** Footer on every page. Elements whose value is empty in lib/site.ts are left out. */
export function SiteFooter() {
  const [lang, setLang] = useLang();
  useHtmlLang(lang);

  const stamp =
    BUILD.version && BUILD.date
      ? t(lang, "footerBuild", { v: BUILD.version, d: formatDate(BUILD.date, lang) })
      : "";

  return (
    <footer className="mt-12 border-t border-line print:hidden">
      <div className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8 sm:px-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-3">
            <StampDoodle className="size-12 text-brand" float={false} />
            <div className="flex flex-col gap-1">
              <p className="font-display text-lg text-ink">{t(lang, "appName")}</p>
              <p className="max-w-sm text-sm text-muted">{t(lang, "footerTagline")}</p>
              {SITE.organizationName && <p className="text-sm text-muted">{SITE.organizationName}</p>}
              {SITE.teamName && <p className="text-sm text-muted">{SITE.teamName}</p>}
            </div>
          </div>

          <div
            role="group"
            aria-label={t(lang, "langToggleLabel")}
            className="flex shrink-0 items-center self-start rounded-lg border border-line-strong p-0.5"
          >
            {(["en", "es"] as const).map((l) => (
              <button
                key={l}
                type="button"
                lang={l}
                aria-pressed={lang === l}
                onClick={() => setLang(l)}
                className={`min-h-11 min-w-12 rounded-md px-3 text-sm font-medium transition-colors ${
                  lang === l ? "bg-ink text-background" : "text-ink hover:bg-sand"
                }`}
              >
                {l === "en" ? "English" : "Español"}
              </button>
            ))}
          </div>
        </div>

        <nav aria-label={t(lang, "footerNav")}>
          <ul className="flex flex-wrap gap-x-6 gap-y-1 text-sm">
            <li>
              <Link href={withLang("/terms", lang)} className={linkClass}>
                {t(lang, "footerTerms")}
              </Link>
            </li>
            <li>
              <Link href={withLang("/privacy", lang)} className={linkClass}>
                {t(lang, "footerPrivacy")}
              </Link>
            </li>
            <li>
              <a href={withLang("/#how", lang)} className={linkClass}>
                {t(lang, "footerHow")}
              </a>
            </li>
            <li>
              <a href={withLang("/#policy-pack", lang)} className={linkClass}>
                {t(lang, "footerPolicy")}
              </a>
            </li>
            <li>
              <a href={withLang("/#sources", lang)} className={linkClass}>
                {t(lang, "footerSources")}
              </a>
            </li>
            {SITE.contactEmail && (
              <li>
                <a href={`mailto:${SITE.contactEmail}`} className={linkClass}>
                  {SITE.contactEmail}
                </a>
              </li>
            )}
            {SITE.sourceUrl && (
              <li>
                <a href={SITE.sourceUrl} target="_blank" rel="noopener noreferrer" className={linkClass}>
                  GitHub
                  <span className="sr-only">{t(lang, "opensNewTab")}</span>
                </a>
              </li>
            )}
          </ul>
        </nav>

        <div className="flex flex-col gap-1 border-t border-line pt-4 text-sm text-muted sm:flex-row sm:justify-between">
          <p>{t(lang, "footerProto")}</p>
          {stamp && <p>{stamp}</p>}
        </div>
      </div>
    </footer>
  );
}
