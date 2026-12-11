"use client";

import Link from "next/link";
import { BUILD, SITE } from "@/lib/site";
import { formatDate, t, type MessageKey } from "@/lib/i18n";
import { useHtmlLang, useLang, withLang } from "@/lib/lang";
import type { Lang } from "@/lib/types";

const linkClass =
  "inline-flex min-h-11 items-center text-sm text-ink underline-offset-4 hover:text-brand hover:underline";

function Column({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <h2 className="text-sm font-semibold text-ink">{title}</h2>
      <ul className="flex flex-col">{children}</ul>
    </div>
  );
}

function Item({ href, lang, label }: { href: string; lang: Lang; label: MessageKey }) {
  // Plain anchors for hash links so the browser scrolls to the section.
  const internal = href.startsWith("/") && !href.includes("#");
  return (
    <li>
      {internal ? (
        <Link href={withLang(href, lang)} className={linkClass}>
          {t(lang, label)}
        </Link>
      ) : (
        <a href={withLang(href, lang)} className={linkClass}>
          {t(lang, label)}
        </a>
      )}
    </li>
  );
}

/** Footer on every page. Elements whose value is empty in lib/site.ts are left out. */
export function SiteFooter() {
  const [lang, setLang] = useLang();
  useHtmlLang(lang);

  const stamp =
    BUILD.version && BUILD.date ? t(lang, "footerBuild", { v: BUILD.version, d: formatDate(BUILD.date, lang) }) : "";

  return (
    <footer className="mt-16 border-t border-line print:hidden">
      <div className="mx-auto flex max-w-5xl flex-col gap-8 px-4 pt-10 pb-6 sm:px-6">
        <div className="flex items-start gap-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/brand/logo-128.png" alt="" aria-hidden width={40} height={40} className="size-10 shrink-0 rounded-lg" />
          <div className="flex flex-col gap-1">
            <p className="font-display text-xl text-ink">{t(lang, "appName")}</p>
            <p className="max-w-md text-sm text-muted">{t(lang, "footerTagline")}</p>
            {SITE.organizationName && <p className="text-sm text-muted">{SITE.organizationName}</p>}
            {SITE.teamName && <p className="text-sm text-muted">{SITE.teamName}</p>}
          </div>
        </div>

        <nav aria-label={t(lang, "footerNav")} className="grid grid-cols-2 gap-x-6 gap-y-6 sm:grid-cols-4">
          <Column title={t(lang, "footerProduct")}>
            <Item href="/" lang={lang} label="footerStart" />
            <Item href="/#how" lang={lang} label="footerHow" />
            <Item href="/#demo" lang={lang} label="footerDemo" />
          </Column>
          <Column title={t(lang, "footerLegal")}>
            <Item href="/terms" lang={lang} label="footerTerms" />
            <Item href="/privacy" lang={lang} label="footerPrivacy" />
          </Column>
          <Column title={t(lang, "footerAbout")}>
            <Item href="/about" lang={lang} label="footerAboutProject" />
            <Item href="/about#sources" lang={lang} label="footerSources" />
          </Column>
          <Column title={t(lang, "footerHelp")}>
            {SITE.contactEmail && (
              <li>
                <a href={`mailto:${SITE.contactEmail}`} className={linkClass}>
                  {t(lang, "footerContact")}
                </a>
              </li>
            )}
            <li>
              <div role="group" aria-label={t(lang, "langToggleLabel")} className="flex items-center py-1">
                {(["en", "es"] as const).map((l) => (
                  <button
                    key={l}
                    type="button"
                    lang={l}
                    aria-pressed={lang === l}
                    onClick={() => setLang(l)}
                    className={`min-h-11 min-w-11 px-3 text-sm underline-offset-4 ${
                      lang === l ? "font-semibold text-ink underline" : "text-muted hover:text-brand hover:underline"
                    }`}
                  >
                    {l === "en" ? "English" : "Español"}
                  </button>
                ))}
              </div>
            </li>
          </Column>
        </nav>

        <div className="flex flex-col gap-1 border-t border-line pt-4 text-xs text-muted sm:flex-row sm:justify-between">
          <p>{t(lang, "footerProto")}</p>
          {stamp && <p>{stamp}</p>}
        </div>
      </div>
    </footer>
  );
}
