"use client";

import { ArrowLeft, Check, ExternalLink, FileText, FlaskConical, Languages, ListChecks, RotateCcw, ShieldCheck } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import * as api from "@/lib/api";
import { DEFAULT_FACTS, applyFieldEdit, knownFactKeys, mergeFacts } from "@/lib/facts";
import { MODEL_CARD_URL, humanizeKey, t, type MessageKey } from "@/lib/i18n";
import type { ChatMessage, EvaluateResponse, Facts, FieldValue, GuardReport, Lang } from "@/lib/types";
import { useTamper } from "./ui";
import { InterviewStep } from "./InterviewStep";
import { Landing } from "./Landing";
import { ResultsStep } from "./ResultsStep";
import { UploadStep, type DocItem } from "./UploadStep";

type Step = "landing" | "upload" | "interview" | "results";
const FLOW: { step: Exclude<Step, "landing">; label: MessageKey }[] = [
  { step: "upload", label: "stepDocs" },
  { step: "interview", label: "stepQuestions" },
  { step: "results", label: "stepResults" },
];

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
let idCounter = 0;
const newId = () => `doc-${++idCounter}`;

function demoDocPath(p: string): string {
  if (!p) return "";
  if (p.startsWith("/") || p.startsWith("http")) return p;
  return `/demo-docs/${p}`;
}

export function CoverageApp() {
  const [lang, setLang] = useState<Lang>("en");
  const [step, setStep] = useState<Step>("landing");
  const [usedMocks, setUsedMocks] = useState(api.MOCKS_FORCED);
  const [announce, setAnnounce] = useState("");

  // Facts are derived: persona/base facts ← each document's facts_update ← interview updates.
  const [baseFacts, setBaseFacts] = useState<Facts>(DEFAULT_FACTS);
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [interviewFacts, setInterviewFacts] = useState<Facts | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  // Number-guard report for each assistant message, keyed by its index in `messages`.
  const [guards, setGuards] = useState<Record<number, GuardReport>>({});
  const tamper = useTamper();
  const [chatPending, setChatPending] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);
  const [chatDone, setChatDone] = useState(false);
  // Facts the rules engine couldn't decide on; the interview asks about these first.
  const [askFirst, setAskFirst] = useState<string[]>([]);

  const [evalResult, setEvalResult] = useState<EvaluateResponse | null>(null);
  const [evalLoading, setEvalLoading] = useState(false);
  const [evalError, setEvalError] = useState<string | null>(null);

  const [packetName, setPacketName] = useState("");
  const [packetState, setPacketState] = useState<"idle" | "building" | "done" | "error">("idle");

  const [loadingPersona, setLoadingPersona] = useState<string | null>(null);
  const [personaError, setPersonaError] = useState<string | null>(null);

  const session = useRef(0); // bumps on "start over" so late responses are ignored

  const facts = useMemo(() => {
    let f = baseFacts;
    for (const d of docs) if (d.doc) f = mergeFacts(f, d.doc.facts_update);
    // Union, never replace: a stale or default `programs` list must not drop SNAP.
    return mergeFacts(f, interviewFacts);
  }, [baseFacts, docs, interviewFacts]);

  // Keep <html lang> in sync for screen readers.
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  // Move focus to the new step's heading so keyboard and screen reader users land in the right place.
  const firstRender = useRef(true);
  useEffect(() => {
    if (firstRender.current) {
      firstRender.current = false;
      return;
    }
    window.scrollTo({ top: 0 });
    document.getElementById("step-heading")?.focus();
  }, [step]);

  function track<T>(r: api.ApiResult<T>): T {
    if (r.mocked) setUsedMocks(true);
    return r.data;
  }

  function errorText(e: unknown): string {
    if (e instanceof api.ApiError) return `${t(lang, "genericError")} (${e.message})`;
    return t(lang, "networkError");
  }

  // ---------- Documents ----------

  async function extractInto(id: string, file: File) {
    const s = session.current;
    try {
      const doc = track(await api.extractDocument(file));
      if (s !== session.current) return;
      setDocs((list) => list.map((d) => (d.id === id ? { ...d, status: "done", doc, error: undefined } : d)));
      setAnnounce(t(lang, "readingDone", { file: file.name }));
    } catch (e) {
      if (s !== session.current) return;
      setDocs((list) => list.map((d) => (d.id === id ? { ...d, status: "error", error: errorText(e) } : d)));
      setAnnounce(t(lang, "readFailed"));
    }
  }

  function addFiles(files: File[]) {
    const items: DocItem[] = files.map((file) => ({
      id: newId(),
      name: file.name,
      status: "loading",
      file,
      previewUrl: file.type.startsWith("image/") ? URL.createObjectURL(file) : undefined,
    }));
    setDocs((list) => [...list, ...items]);
    setAnnounce(t(lang, "reading", { file: files.map((f) => f.name).join(", ") }));
    // One at a time keeps the API (and the rate limit) calm.
    (async () => {
      for (const item of items) await extractInto(item.id, item.file!);
    })();
  }

  function retryDoc(id: string) {
    const item = docs.find((d) => d.id === id);
    if (!item?.file) return;
    setDocs((list) => list.map((d) => (d.id === id ? { ...d, status: "loading", error: undefined } : d)));
    void extractInto(id, item.file);
  }

  function removeDoc(id: string) {
    const item = docs.find((d) => d.id === id);
    if (item?.previewUrl?.startsWith("blob:")) URL.revokeObjectURL(item.previewUrl);
    setDocs((list) => list.filter((d) => d.id !== id));
  }

  // ---------- Field confirmation ----------

  function confirmField(id: string, key: string) {
    setDocs((list) =>
      list.map((d) => (d.id === id ? { ...d, reviewed: { ...d.reviewed, [key]: "confirmed" } } : d)),
    );
    setAnnounce(t(lang, "fieldConfirmed", { field: humanizeKey(key) }));
  }

  function editField(id: string, key: string, value: FieldValue, display: string) {
    // Edits flow into the document's facts_update, so the derived facts (and the rules engine) see them.
    setDocs((list) =>
      list.map((d) =>
        d.id === id && d.doc
          ? { ...d, doc: applyFieldEdit(d.doc, key, value), reviewed: { ...d.reviewed, [key]: "edited" } }
          : d,
      ),
    );
    setAnnounce(t(lang, "fieldSaved", { field: humanizeKey(key), value: display }));
  }

  // ---------- Personas ----------

  async function startPersona(id: string) {
    setLoadingPersona(id);
    setPersonaError(null);
    try {
      const personas = track(await api.getPersonas());
      const p =
        personas.find((x) => x.id === id) ?? personas.find((x) => x.name.toLowerCase().startsWith(id.toLowerCase()));
      if (!p) throw new Error("persona not found");
      resetSession();
      const s = session.current;
      // Start from who the person is (age, county, programs). Documents and the interview fill in the rest,
      // so the demo shows the same path a real user takes.
      setBaseFacts(
        mergeFacts(DEFAULT_FACTS, { age: p.facts.age, county: p.facts.county, programs: p.facts.programs }, true),
      );
      setPacketName(p.name);
      const items: DocItem[] = p.documents.map((doc, i) => {
        const sample =
          p.sample_files.find((f) => doc.filename && f.endsWith(doc.filename)) ??
          (p.sample_files.length === p.documents.length ? p.sample_files[i] : undefined);
        return {
          id: newId(),
          name: doc.filename ?? sample?.split("/").pop() ?? `${p.name} ${i + 1}`,
          status: "loading",
          previewUrl: sample ? demoDocPath(sample) : undefined,
        };
      });
      setDocs(items);
      setStep("upload");
      // Reveal the pre-extracted results one by one, the way a real upload would feel.
      for (let i = 0; i < items.length; i++) {
        await wait(650);
        if (s !== session.current) return;
        const doc = p.documents[i];
        setDocs((list) => list.map((d) => (d.id === items[i].id ? { ...d, status: "done", doc } : d)));
        setAnnounce(t(lang, "readingDone", { file: items[i].name }));
      }
    } catch (e) {
      setPersonaError(e instanceof api.ApiError || e instanceof TypeError ? errorText(e) : t(lang, "genericError"));
    } finally {
      setLoadingPersona(null);
    }
  }

  // ---------- Interview ----------

  async function requestReply(history: ChatMessage[], currentFacts: Facts, missingFacts: string[] = askFirst) {
    const s = session.current;
    setChatPending(true);
    setChatError(null);
    setAnnounce(t(lang, "thinking"));
    try {
      const res = track(
        await api.interview({
          messages: history,
          facts: currentFacts,
          lang,
          missing_facts: missingFacts,
          // The guard accepts numbers that trace back to these documents.
          documents: docs.flatMap((d) => (d.doc ? [d.doc] : [])),
          ...(tamper ? { tamper: true } : {}),
        }),
      );
      if (s !== session.current) return;
      setMessages([...history, { role: "assistant", content: res.reply }]);
      const guard = res.guard;
      if (guard) setGuards((g) => ({ ...g, [history.length]: guard }));
      setInterviewFacts(res.facts);
      setChatDone(res.done);
    } catch (e) {
      if (s !== session.current) return;
      setChatError(errorText(e));
    } finally {
      if (s === session.current) setChatPending(false);
    }
  }

  function goToInterview() {
    setStep("interview");
    if (messages.length === 0 && !chatPending) void requestReply([], facts);
  }

  function sendChat(text: string) {
    const history: ChatMessage[] = [...messages, { role: "user", content: text }];
    setMessages(history);
    void requestReply(history, facts);
  }

  function retryChat() {
    void requestReply(messages, facts);
  }

  function moreQuestions(missingFacts: string[]) {
    // Start a fresh thread so questions skipped earlier can be asked again, now that results show what's missing.
    // The rules engine's missing_facts (union across programs) are asked first.
    session.current++;
    setChatDone(false);
    setMessages([]);
    setGuards({});
    setAskFirst(missingFacts);
    setStep("interview");
    void requestReply([], facts, missingFacts);
  }

  // ---------- Results ----------

  async function runEvaluate(currentFacts: Facts) {
    const s = session.current;
    setEvalLoading(true);
    setEvalError(null);
    setAnnounce(t(lang, "checking"));
    try {
      const res = track(await api.evaluate({ facts: currentFacts }));
      if (s !== session.current) return;
      setEvalResult(res);
      setAnnounce(t(lang, "resultsReady"));
    } catch (e) {
      if (s !== session.current) return;
      setEvalError(errorText(e));
      setAnnounce(t(lang, "resultsError"));
    } finally {
      if (s === session.current) setEvalLoading(false);
    }
  }

  function goToResults() {
    setStep("results");
    setPacketState("idle");
    void runEvaluate(facts);
  }

  async function downloadPacket() {
    if (!evalResult) return;
    setPacketState("building");
    setAnnounce(t(lang, "packetBuilding"));
    try {
      const blob = track(
        await api.buildPacket({
          facts,
          results: evalResult.results,
          documents: docs.flatMap((d) => (d.doc ? [d.doc] : [])),
          lang,
          name: packetName.trim() || null,
        }),
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const slug = packetName.trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
      a.download = `coveragekeeper-packet${slug ? `-${slug}` : ""}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
      setPacketState("done");
      setAnnounce(t(lang, "packetReady"));
    } catch {
      setPacketState("error");
      setAnnounce(t(lang, "packetError"));
    }
  }

  // ---------- Navigation ----------

  function resetSession() {
    session.current++;
    for (const d of docs) if (d.previewUrl?.startsWith("blob:")) URL.revokeObjectURL(d.previewUrl);
    setBaseFacts(DEFAULT_FACTS);
    setDocs([]);
    setInterviewFacts(null);
    setMessages([]);
    setGuards({});
    setChatPending(false);
    setChatError(null);
    setChatDone(false);
    setAskFirst([]);
    setEvalResult(null);
    setEvalLoading(false);
    setEvalError(null);
    setPacketName("");
    setPacketState("idle");
  }

  function startOver() {
    resetSession();
    setStep("landing");
  }

  function startOwn() {
    resetSession();
    setStep("upload");
  }

  function back() {
    if (step === "upload") setStep("landing");
    else if (step === "interview") setStep("upload");
    else if (step === "results") setStep("interview");
  }

  const stepIndex = FLOW.findIndex((f) => f.step === step);
  const doneDocs = docs.filter((d) => d.status === "done").length;
  const knownCount = knownFactKeys(facts).length;

  function jumpTo(target: Exclude<Step, "landing">) {
    if (target === "upload") setStep("upload");
    else if (target === "interview") goToInterview();
    else if (target === "results") goToResults();
  }

  return (
    <>
      <a
        href="#main"
        className="sr-only z-50 rounded-lg bg-white px-4 py-2 font-semibold text-brand focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        {t(lang, "skipToContent")}
      </a>

      <header className="sticky top-0 z-40 border-b border-line/80 bg-background/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-5xl items-center gap-3 px-4 py-2.5 sm:px-6">
          <button
            type="button"
            onClick={startOver}
            className="flex min-h-11 items-center gap-2.5 rounded-lg font-semibold text-ink"
            aria-label={`${t(lang, "appName")}: ${t(lang, "startOver")}`}
          >
            <span className="flex size-9 items-center justify-center rounded-[10px] bg-brand text-white shadow-sm">
              <ShieldCheck aria-hidden className="size-5" />
            </span>
            <span className="font-display text-lg font-semibold tracking-tight">{t(lang, "appName")}</span>
          </button>

          {usedMocks && (
            <span
              title={t(lang, "demoBadgeHelp")}
              className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-warn-soft px-2.5 py-1 text-xs font-semibold text-warn"
            >
              <FlaskConical aria-hidden className="size-3.5" />
              <span className="sm:hidden">{t(lang, "demoBadgeShort")}</span>
              <span className="hidden whitespace-nowrap sm:inline">{t(lang, "demoBadge")}</span>
              <span className="sr-only">: {t(lang, "demoBadgeHelp")}</span>
            </span>
          )}

          <div
            role="group"
            aria-label={t(lang, "langToggleLabel")}
            className="ml-auto flex shrink-0 items-center gap-0.5 rounded-xl border border-line bg-surface p-1"
          >
            <Languages aria-hidden className="mx-1.5 hidden size-4 text-muted sm:block" />
            {(["en", "es"] as const).map((l) => (
              <button
                key={l}
                type="button"
                lang={l}
                aria-pressed={lang === l}
                onClick={() => setLang(l)}
                className={`min-h-9 min-w-11 rounded-lg px-3 text-sm font-semibold transition-colors ${
                  lang === l ? "bg-ink text-white" : "text-ink hover:bg-sand"
                }`}
              >
                <span aria-hidden className="sm:hidden">{l.toUpperCase()}</span>
                <span className="sr-only sm:not-sr-only">{l === "en" ? "English" : "Español"}</span>
              </button>
            ))}
          </div>
        </div>
      </header>

      <main id="main" className="mx-auto w-full max-w-5xl flex-1 px-4 py-6 sm:px-6 sm:py-10">
        {step !== "landing" && (
          <nav
            aria-label={t(lang, "stepLabel", { n: stepIndex + 1, total: FLOW.length })}
            className="mb-8 flex flex-col gap-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <button
                type="button"
                onClick={back}
                className="-ml-1 inline-flex min-h-11 items-center gap-1.5 rounded-lg px-1 font-semibold text-brand hover:underline"
              >
                <ArrowLeft aria-hidden className="size-4" />
                {t(lang, "back")}
              </button>

              {(packetName || doneDocs > 0 || knownCount > 1) && (
                <div className="hidden items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-muted shadow-xs sm:inline-flex">
                  {packetName && <span className="font-semibold text-ink">{packetName}</span>}
                  {packetName && (doneDocs > 0 || knownCount > 0) && <span aria-hidden>·</span>}
                  {doneDocs > 0 && (
                    <span className="inline-flex items-center gap-1">
                      <FileText aria-hidden className="size-3.5 text-brand" />
                      {doneDocs === 1 ? t(lang, "caseContextDoc") : t(lang, "caseContextDocs", { n: doneDocs })}
                    </span>
                  )}
                  {doneDocs > 0 && knownCount > 0 && <span aria-hidden>·</span>}
                  {knownCount > 0 && (
                    <span className="inline-flex items-center gap-1">
                      <ListChecks aria-hidden className="size-3.5 text-brand" />
                      {knownCount === 1 ? t(lang, "caseContextFact") : t(lang, "caseContextFacts", { n: knownCount })}
                    </span>
                  )}
                </div>
              )}

              <button
                type="button"
                onClick={startOver}
                className="inline-flex min-h-11 items-center gap-1.5 rounded-lg px-1 text-sm font-medium text-muted hover:text-ink hover:underline"
              >
                <RotateCcw aria-hidden className="size-4" />
                {t(lang, "startOver")}
              </button>
            </div>
            <ol className="flex items-center rounded-2xl border border-line bg-surface p-2.5 shadow-[var(--shadow-card)] sm:px-4">
              {FLOW.map((f, i) => {
                const state = i < stepIndex ? "done" : i === stepIndex ? "current" : "todo";
                const canJump = i < stepIndex;
                const inner = (
                  <>
                    <span
                      aria-hidden
                      className={`flex size-8 shrink-0 items-center justify-center rounded-full text-sm font-bold transition-all ${
                        state === "done"
                          ? "bg-brand text-white"
                          : state === "current"
                            ? "bg-brand-soft text-brand-dark ring-2 ring-brand ring-offset-2 ring-offset-surface"
                            : "border-2 border-line-strong bg-surface text-muted"
                      }`}
                    >
                      {state === "done" ? <Check className="size-4" strokeWidth={3} /> : i + 1}
                    </span>
                    <span
                      className={`text-sm whitespace-nowrap ${
                        state === "current"
                          ? "font-bold text-ink"
                          : state === "done"
                            ? "hidden font-semibold text-brand-dark sm:inline"
                            : "hidden font-medium text-muted sm:inline"
                      }`}
                    >
                      <span className="sr-only">{t(lang, "stepLabel", { n: i + 1, total: FLOW.length })}: </span>
                      {t(lang, f.label)}
                    </span>
                  </>
                );
                return (
                  <li
                    key={f.step}
                    className="flex flex-1 items-center last:flex-none"
                    aria-current={state === "current" ? "step" : undefined}
                  >
                    {canJump ? (
                      <button
                        type="button"
                        onClick={() => jumpTo(f.step)}
                        aria-label={t(lang, "jumpToStep", { step: t(lang, f.label) })}
                        className="flex min-h-10 items-center gap-2 rounded-xl px-1.5 py-1 transition-colors hover:bg-brand-tint"
                      >
                        {inner}
                      </button>
                    ) : (
                      <span className="flex min-h-10 items-center gap-2 px-1.5 py-1">{inner}</span>
                    )}
                    {i < FLOW.length - 1 && (
                      <span
                        aria-hidden
                        className={`mx-2 h-0.5 flex-1 rounded-full transition-colors sm:mx-3 ${
                          i < stepIndex ? "bg-brand" : "bg-line-strong/70"
                        }`}
                      />
                    )}
                  </li>
                );
              })}
            </ol>
          </nav>
        )}

        {step === "landing" && (
          <Landing
            lang={lang}
            onStart={startOwn}
            onPersona={startPersona}
            loadingPersona={loadingPersona}
            personaError={personaError}
          />
        )}
        {step === "upload" && (
          <UploadStep
            lang={lang}
            items={docs}
            onFiles={addFiles}
            onRetry={retryDoc}
            onRemove={removeDoc}
            onConfirmField={confirmField}
            onEditField={editField}
            onContinue={goToInterview}
          />
        )}
        {step === "interview" && (
          <InterviewStep
            lang={lang}
            facts={facts}
            messages={messages}
            guards={guards}
            pending={chatPending}
            error={chatError}
            done={chatDone}
            onSend={sendChat}
            onRetry={retryChat}
            onFinish={goToResults}
          />
        )}
        {step === "results" && (
          <ResultsStep
            lang={lang}
            facts={facts}
            result={evalResult}
            loading={evalLoading}
            error={evalError}
            onRetry={() => void runEvaluate(facts)}
            onMoreQuestions={moreQuestions}
            packet={{ name: packetName, setName: setPacketName, onDownload: downloadPacket, state: packetState }}
          />
        )}
      </main>

      <footer className="mt-8 border-t border-line bg-surface-2">
        <div className="mx-auto flex max-w-5xl flex-col gap-3 px-4 py-8 text-sm text-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p className="flex items-start gap-2">
            <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-brand" />
            {t(lang, "notGov")}
          </p>
          <a
            href={MODEL_CARD_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex min-h-11 shrink-0 items-center gap-1 font-semibold text-brand underline-offset-4 hover:underline"
          >
            {t(lang, "footerLimits")}
            <ExternalLink aria-hidden className="size-3.5" />
            <span className="sr-only">{t(lang, "opensNewTab")}</span>
          </a>
        </div>
      </footer>

      <div aria-live="polite" role="status" className="sr-only">
        {announce}
      </div>
    </>
  );
}
