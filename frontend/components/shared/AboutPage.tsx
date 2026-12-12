"use client";

import { OfflineDemoBanner } from "@/components/shared/OfflineDemoBanner";
import Link from "next/link";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { FIGURES } from "@/lib/figures";
import { t } from "@/lib/i18n";
import { useLang, withLang } from "@/lib/lang";
import { InsightsPanel } from "@/components/landing/InsightsPanel";
import { PolicyPackDetails, PolicyPackSources } from "@/components/shared/PolicyPackPanel";
import { StampDoodle } from "@/components/shared/Doodles";
import { Disclosure } from "@/components/shared/ui";

/** About the project: what it is, the rules and sources behind it, and the detail of the SNAP estimate. */
export function AboutPage() {
  const [lang] = useLang();
  return (
    <>
      <header className="border-b border-line">
        <OfflineDemoBanner lang={lang} />
        <div className="mx-auto flex max-w-3xl items-center px-4 py-3 sm:px-6">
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
        <div className="flex flex-col gap-8">
          <div className="flex items-start justify-between gap-4">
            <div className="flex flex-col gap-3">
              <h1 id="step-heading" className="font-display text-4xl leading-tight text-ink">
                {t(lang, "aboutTitle")}
              </h1>
              <p className="max-w-xl text-lg leading-relaxed text-muted">{t(lang, "aboutLead")}</p>
              <p className="text-sm text-muted">{t(lang, "footerProto")}</p>
            </div>
            <StampDoodle className="hidden size-20 text-brand sm:block" />
          </div>

          <section id="sources" aria-labelledby="sources-heading" className="scroll-mt-20 border-t border-line pt-6">
            <h2 id="sources-heading" className="mb-3 font-display text-2xl text-ink">
              {t(lang, "footerSources")}
            </h2>
            <ul className="mb-3 grid gap-x-6 gap-y-0.5 sm:grid-cols-2">
              {FIGURES.map((f) => (
                <li key={f.id}>
                  <a
                    href={f.source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex min-h-8 items-center gap-1 font-medium text-brand underline-offset-4 hover:underline"
                  >
                    {f.source.title}
                    <ExternalLink aria-hidden className="size-3.5" />
                    <span className="sr-only">{t(lang, "opensNewTab")}</span>
                  </a>
                </li>
              ))}
            </ul>
            <PolicyPackSources lang={lang} />
          </section>

          <div className="border-y border-line">
            <Disclosure title={t(lang, "aboutRulesTitle")}>
              <PolicyPackDetails lang={lang} />
            </Disclosure>
            <Disclosure title={t(lang, "aboutEstimate")}>
              <InsightsPanel lang={lang} />
            </Disclosure>
          </div>
        </div>
      </main>
    </>
  );
}
