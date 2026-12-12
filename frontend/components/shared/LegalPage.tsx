"use client";

import { OfflineDemoBanner } from "@/components/shared/OfflineDemoBanner";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { LEGAL, LEGAL_UPDATED } from "@/lib/legal";
import { formatDate, t } from "@/lib/i18n";
import { useLang, withLang } from "@/lib/lang";
import { SITE } from "@/lib/site";
import { LetterDoodle } from "@/components/shared/Doodles";

/** Terms and Privacy. Same layout, content from lib/legal.ts. */
export function LegalPage({ kind }: { kind: "terms" | "privacy" }) {
  const [lang] = useLang();
  const doc = LEGAL[kind][lang];

  return (
    <>
      <header className="border-b border-line">
        <OfflineDemoBanner lang={lang} />
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <Link
            href={withLang("/", lang)}
            className="inline-flex min-h-11 items-center gap-2 font-display text-lg text-ink hover:text-brand"
          >
            <ArrowLeft aria-hidden className="size-4" />
            {t(lang, "legalBack")}
          </Link>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-3xl flex-1 px-4 py-10 sm:px-6 sm:py-14">
        <article className="flex flex-col gap-8">
          <div className="flex items-start justify-between gap-4">
            <div className="flex flex-col gap-3">
              <h1 id="step-heading" className="font-display text-4xl leading-tight text-ink">
                {doc.title}
              </h1>
              <p className="max-w-xl text-lg leading-relaxed text-muted">{doc.lead}</p>
              <p className="text-sm text-muted">{doc.updated.replace("{date}", formatDate(LEGAL_UPDATED, lang))}</p>
            </div>
            <LetterDoodle className="hidden size-20 text-brand sm:block" />
          </div>

          {doc.sections.map((s) => (
            <section key={s.h} className="flex flex-col gap-3 border-t border-line pt-6">
              <h2 className="font-display text-2xl text-ink">{s.h}</h2>
              {s.p?.map((para) => (
                <p key={para} className="leading-relaxed text-ink">
                  {para}
                </p>
              ))}
              {s.ul && (
                <ul className="flex list-disc flex-col gap-2 pl-5 leading-relaxed text-ink marker:text-muted">
                  {s.ul.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              )}
            </section>
          ))}

          {(SITE.contactEmail || SITE.organizationName) && (
            <section className="flex flex-col gap-3 border-t border-line pt-6">
              <h2 className="font-display text-2xl text-ink">{doc.contactHeading}</h2>
              {SITE.organizationName && <p className="text-ink">{doc.operatedBy.replace("{name}", SITE.organizationName)}</p>}
              {SITE.contactEmail && (
                <p className="text-ink">
                  {doc.contactLine.split("{email}")[0]}
                  <a href={`mailto:${SITE.contactEmail}`} className="font-medium text-brand underline underline-offset-4">
                    {SITE.contactEmail}
                  </a>
                </p>
              )}
            </section>
          )}
        </article>
      </main>
    </>
  );
}
