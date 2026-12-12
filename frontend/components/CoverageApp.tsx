"use client";

import { ArrowLeft, Check, RotateCcw, TriangleAlert } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import * as api from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { DEFAULT_FACTS, applyFieldEdit, confirmPending, mergeFacts, nextPending, pendingKey } from "@/lib/facts";
import { factLabels, humanizeKey, t, type MessageKey } from "@/lib/i18n";
import { useLang } from "@/lib/lang";
import type {
  ChatMessage,
  EvaluateResponse,
  FactKey,
  Facts,
  FieldValue,
  GuardReport,
  Lang,
  PendingFact,
} from "@/lib/types";
import { prepareUpload, type PrepError } from "@/lib/upload-prep";
import { formatFact } from "@/components/shared/FactsPanel";
import { OfflineDemoBanner } from "@/components/shared/OfflineDemoBanner";
import { Button, useTamper } from "@/components/shared/ui";
import { InterviewStep } from "@/components/steps/InterviewStep";
import { Landing } from "@/components/landing/Landing";
import { ResultsStep } from "@/components/steps/ResultsStep";
import { UploadStep, type DocItem } from "@/components/steps/UploadStep";
import { UnverifiedNotice } from "@/components/shared/PolicyPackPanel";

export type Step = "landing" | "upload" | "interview" | "results";
const FLOW: { step: Exclude<Step, "landing">; label: MessageKey }[] = [
  { step: "upload", label: "stepDocs" },
  { step: "interview", label: "stepQuestions" },
  { step: "results", label: "stepResults" },
];

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
const PREP_ERRORS: Record<PrepError, MessageKey> = {
  unsupported: "fileUnsupported",
  pdfTooLarge: "filePdfTooLarge",
  heic: "fileHeic",
  unreadable: "fileUnreadable",
  tooLarge: "fileTooLarge",
};
let idCounter = 0;
const newId = () => `doc-${++idCounter}`;

function demoDocPath(p: string): string {
  if (!p) return "";
  if (p.startsWith("/") || p.startsWith("http")) return p;
  return `/demo-docs/${p}`;
}

export function CoverageApp({
  initialLang = "en",
  initialStep = "landing",
  onStepChange,
}: {
  initialLang?: Lang;
  initialStep?: Step;
  onStepChange?: (step: Step) => void;
} = {}) {
  const [lang, setLang] = useLang();
  const [step, setStep] = useState<Step>(initialStep);
  const [announce, setAnnounce] = useState("");

  // Facts are derived: persona/base facts ← each document's facts_update ← interview updates.
  const [baseFacts, setBaseFacts] = useState<Facts>(DEFAULT_FACTS);
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [interviewFacts, setInterviewFacts] = useState<Facts | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  // Number-guard report for each assistant message, keyed by its index in `messages`.
  const [guards, setGuards] = useState<Record<number, GuardReport>>({});
  // Facts the live interviewer proposed but could not trace to the person. Not used until they say yes.
  const [pendingFacts, setPendingFacts] = useState<PendingFact[]>([]);
  const declinedFacts = useRef(new Set<string>());
  const tamper = useTamper();
  const [chatPending, setChatPending] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);
  const [chatDone, setChatDone] = useState(false);
  // Quick replies and the progress hint from the latest question.
  const [chatMeta, setChatMeta] = useState<{ choices: string[]; progress: { asked: number; total: number } | null }>({
    choices: [],
    progress: null,
  });
  // Facts the rules engine couldn't decide on; the interview asks about these first.
  const [askFirst, setAskFirst] = useState<string[]>([]);

  const [evalResult, setEvalResult] = useState<EvaluateResponse | null>(null);
  const [evalLoading, setEvalLoading] = useState(false);
  const [evalError, setEvalError] = useState<string | null>(null);

  const [packetName, setPacketName] = useState("");
  const [packetState, setPacketState] = useState<"idle" | "building" | "done" | "error">("idle");

  const [loadingPersona, setLoadingPersona] = useState<string | null>(null);
  // Which demo person failed to load, so "Try again" can ask for the same one.
  const [personaError, setPersonaError] = useState<{ id: string; message: string } | null>(null);

  // "Use my own documents" path, and whether the server answered it in demo mode (no model).
  const [ownPath, setOwnPath] = useState(false);
  const [demoSeen, setDemoSeen] = useState(false);

  const session = useRef(0); // bumps on "start over" so late responses are ignored

  const facts = useMemo(() => {
    let f = baseFacts;
    for (const d of docs) if (d.doc) f = mergeFacts(f, d.doc.facts_update);
    // Union, never replace: a stale or default `programs` list must not drop SNAP.
    return mergeFacts(f, interviewFacts);
  }, [baseFacts, docs, interviewFacts]);

  // A kiosk link (/intake) can ask for a language. The footer keeps <html lang> in sync.
  useEffect(() => {
    if (initialLang !== "en") setLang(initialLang);
  }, [initialLang, setLang]);

  // Intake mode (/intake) listens for the step so it can clear the screen after the results.
  useEffect(() => {
    onStepChange?.(step);
  }, [step, onStepChange]);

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

  // ---------- Documents ----------

  async function extractInto(id: string, file: File) {
    const s = session.current;
    try {
      const { data: doc } = await api.extractDocument(file);
      if (s !== session.current) return;
      if (doc.demo) setDemoSeen(true);
      setDocs((list) => list.map((d) => (d.id === id ? { ...d, status: "done", doc, error: undefined } : d)));
      setAnnounce(t(lang, "readingDone", { file: file.name }));
    } catch (e) {
      if (s !== session.current) return;
      setDocs((list) =>
        list.map((d) => (d.id === id ? { ...d, status: "error", error: errorMessage(lang, e, "upload") } : d)),
      );
      setAnnounce(t(lang, "readFailed"));
    }
  }

  function addFiles(files: File[]) {
    const s = session.current;
    const items: DocItem[] = files.map((file) => ({ id: newId(), name: file.name, status: "loading", stage: "preparing" }));
    setDocs((list) => [...list, ...items]);
    setAnnounce(t(lang, "preparing", { file: files.map((f) => f.name).join(", ") }));
    // One at a time keeps the API (and the rate limit) calm.
    (async () => {
      for (let i = 0; i < items.length; i++) {
        const id = items[i].id;
        // Photos are shrunk and re-encoded here, on the device, before anything is sent.
        const prep = await prepareUpload(files[i]);
        if (s !== session.current) return;
        if (!prep.ok) {
          const error = t(lang, PREP_ERRORS[prep.error]);
          setDocs((list) => list.map((d) => (d.id === id ? { ...d, status: "error", stage: undefined, error } : d)));
          setAnnounce(error);
          continue;
        }
        const previewUrl = prep.file.type.startsWith("image/") ? URL.createObjectURL(prep.file) : undefined;
        setDocs((list) => list.map((d) => (d.id === id ? { ...d, stage: "reading", file: prep.file, previewUrl } : d)));
        setAnnounce(t(lang, "reading", { file: files[i].name }));
        await extractInto(id, prep.file);
      }
    })();
  }

  function retryDoc(id: string) {
    const item = docs.find((d) => d.id === id);
    if (!item?.file) return;
    setDocs((list) => list.map((d) => (d.id === id ? { ...d, status: "loading", stage: "reading", error: undefined } : d)));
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
      const { data: personas } = await api.getPersonas();
      const p =
        personas.find((x) => x.id === id) ?? personas.find((x) => x.name.toLowerCase().startsWith(id.toLowerCase()));
      if (!p) throw new Error("persona not found");
      resetSession();
      const s = session.current;
      // Start from who the person is (age, county, programs). Documents and the interview fill in the rest,
      // so the demo shows the same path a real user takes.
      // A person with no documents has typed their letter dates in, so those come along too.
      const letterDates = p.documents.length === 0 ? { notice_date: p.facts.notice_date, renewal_date: p.facts.renewal_date } : {};
      setBaseFacts(
        mergeFacts(
          DEFAULT_FACTS,
          { age: p.facts.age, county: p.facts.county, programs: p.facts.programs, ...letterDates },
          true,
        ),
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
      setPersonaError({ id, message: errorMessage(lang, e) });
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
      const { data: res } = await api.interview({
        messages: history,
        facts: currentFacts,
        lang,
        missing_facts: missingFacts,
        // The guard accepts numbers that trace back to these documents.
        documents: docs.flatMap((d) => (d.doc ? [d.doc] : [])),
        ...(tamper ? { tamper: true } : {}),
      });
      if (s !== session.current) return;
      if (res.demo) setDemoSeen(true);
      setMessages([...history, { role: "assistant", content: res.reply }]);
      const guard = res.guard;
      if (guard) setGuards((g) => ({ ...g, [history.length]: guard }));
      setInterviewFacts(res.facts);
      setPendingFacts((waiting) => nextPending(waiting, res.pending_facts, res.facts, declinedFacts.current));
      setChatDone(res.done);
      setChatMeta({ choices: res.done ? [] : (res.choices ?? []), progress: res.done ? null : (res.progress ?? null) });
    } catch (e) {
      if (s !== session.current) return;
      setChatError(errorMessage(lang, e));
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

  // "Did we get this right?" Yes puts the value into the interview facts, like any other answer. No drops it.
  function answerPending(p: PendingFact, yes: boolean) {
    const fact = `${factLabels[lang][p.field as FactKey] ?? p.field}: ${formatFact(p.field as FactKey, { [p.field]: p.value } as Facts, lang)}`;
    if (yes) setInterviewFacts((f) => confirmPending(f, p));
    else declinedFacts.current.add(pendingKey(p));
    setPendingFacts((list) => list.filter((x) => x !== p));
    setAnnounce(t(lang, yes ? "pendingSaved" : "pendingRemoved", { fact }));
  }

  function moreQuestions(missingFacts: string[]) {
    // Start a fresh thread so questions skipped earlier can be asked again, now that results show what's missing.
    // The rules engine's missing_facts (union across programs) are asked first.
    session.current++;
    setChatDone(false);
    setChatMeta({ choices: [], progress: null });
    setMessages([]);
    setGuards({});
    setPendingFacts([]);
    setAskFirst(missingFacts);
    setStep("interview");
    void requestReply([], facts, missingFacts);
  }

  // ---------- Results ----------

  async function runEvaluate(currentFacts: Facts) {
    const s = session.current;
    setEvalLoading(true);
    setEvalError(null);
    // Drop the last result first. If this check fails, the screen must not keep showing a result for older answers.
    setEvalResult(null);
    setAnnounce(t(lang, "checking"));
    try {
      const { data: res } = await api.evaluate({ facts: currentFacts });
      if (s !== session.current) return;
      setEvalResult(res);
      setAnnounce(t(lang, "resultsReady"));
    } catch (e) {
      if (s !== session.current) return;
      setEvalError(errorMessage(lang, e));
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
      const { data: blob } = await api.buildPacket({
        facts,
        results: evalResult.results,
        documents: docs.flatMap((d) => (d.doc ? [d.doc] : [])),
        lang,
        name: packetName.trim() || null,
      });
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
    declinedFacts.current.clear();
    for (const d of docs) if (d.previewUrl?.startsWith("blob:")) URL.revokeObjectURL(d.previewUrl);
    setBaseFacts(DEFAULT_FACTS);
    setDocs([]);
    setInterviewFacts(null);
    setMessages([]);
    setGuards({});
    setPendingFacts([]);
    setChatPending(false);
    setChatError(null);
    setChatDone(false);
    setChatMeta({ choices: [], progress: null });
    setAskFirst([]);
    setEvalResult(null);
    setEvalLoading(false);
    setEvalError(null);
    setPacketName("");
    setPacketState("idle");
    setOwnPath(false);
    setDemoSeen(false);
  }

  function startOver() {
    resetSession();
    setStep("landing");
  }

  function startOwn() {
    resetSession();
    setOwnPath(true);
    setStep("upload");
  }

  function back() {
    if (step === "upload") setStep("landing");
    else if (step === "interview") setStep("upload");
    else if (step === "results") setStep("interview");
  }

  const stepIndex = FLOW.findIndex((f) => f.step === step);
  // A file this person added that the server did not read. Sample-person documents have no `file`.
  const fileNotRead = docs.some((d) => d.file && d.doc?.demo);
  const showDemoBanner = step !== "landing" && (fileNotRead || (ownPath && demoSeen));

  return (
    <>
      <a
        href="#main"
        className="sr-only z-50 rounded-lg bg-surface px-4 py-2 font-semibold text-brand focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        {t(lang, "skipToContent")}
      </a>

      <header className="sticky top-0 z-40 border-b border-line bg-background/95">
        <OfflineDemoBanner lang={lang} />
        <div className="mx-auto flex max-w-5xl items-center gap-3 px-4 py-2 sm:px-6">
          <button
            type="button"
            onClick={startOver}
            className="flex min-h-12 items-center gap-3 rounded-lg text-ink"
            aria-label={`${t(lang, "appName")}: ${t(lang, "startOver")}`}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/brand/logo-128.png" alt="" aria-hidden width={48} height={48} className="size-11 rounded-xl sm:size-12" />
            <span className="font-display text-2xl tracking-tight">{t(lang, "appName")}</span>
          </button>

          <div
            role="group"
            aria-label={t(lang, "langToggleLabel")}
            className="ml-auto flex shrink-0 items-center rounded-lg border border-line-strong p-0.5"
          >
            {(["en", "es"] as const).map((l) => (
              <button
                key={l}
                type="button"
                lang={l}
                aria-pressed={lang === l}
                onClick={() => setLang(l)}
                className={`min-h-10 min-w-11 rounded-md px-3 text-sm font-medium transition-colors ${
                  lang === l ? "bg-ink text-background" : "text-ink hover:bg-sand"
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
            <div className="flex items-center justify-between gap-3">
              <button
                type="button"
                onClick={back}
                className="-ml-1 inline-flex min-h-11 items-center gap-1.5 rounded-lg px-1 font-semibold text-brand hover:underline"
              >
                <ArrowLeft aria-hidden className="size-4" />
                {t(lang, "back")}
              </button>
              <button
                type="button"
                onClick={startOver}
                className="inline-flex min-h-11 items-center gap-1.5 rounded-lg px-1 text-sm font-medium text-muted hover:text-ink hover:underline"
              >
                <RotateCcw aria-hidden className="size-4" />
                {t(lang, "startOver")}
              </button>
            </div>
            <ol className="flex items-center">
              {FLOW.map((f, i) => {
                const state = i < stepIndex ? "done" : i === stepIndex ? "current" : "todo";
                return (
                  <li
                    key={f.step}
                    className="flex flex-1 items-center last:flex-none"
                    aria-current={state === "current" ? "step" : undefined}
                  >
                    <span className="flex items-center gap-2">
                      <span
                        aria-hidden
                        className={`flex size-8 shrink-0 items-center justify-center rounded-full text-sm font-semibold transition-colors ${
                          state === "done"
                            ? "border border-brand bg-brand text-white"
                            : state === "current"
                              ? "border border-brand text-brand-dark"
                              : "border border-line-strong text-muted"
                        }`}
                      >
                        {state === "done" ? <Check className="size-4" strokeWidth={3} /> : i + 1}
                      </span>
                      <span
                        className={`text-sm whitespace-nowrap ${
                          state === "current" ? "font-bold text-ink" : "hidden font-medium text-muted sm:inline"
                        }`}
                      >
                        <span className="sr-only">{t(lang, "stepLabel", { n: i + 1, total: FLOW.length })}: </span>
                        {t(lang, f.label)}
                      </span>
                    </span>
                    {i < FLOW.length - 1 && (
                      <span
                        aria-hidden
                        className={`mx-3 h-px flex-1 transition-colors ${i < stepIndex ? "bg-brand" : "bg-line-strong"}`}
                      />
                    )}
                  </li>
                );
              })}
            </ol>
          </nav>
        )}

        {showDemoBanner && (
          <section
            role="alert"
            aria-labelledby="demo-mode-heading"
            className="mb-6 flex gap-3 rounded-2xl border-2 border-warn bg-warn-soft p-4 sm:p-5"
          >
            <TriangleAlert aria-hidden className="mt-0.5 size-6 shrink-0 text-warn" />
            <div className="flex flex-col gap-2 text-ink">
              <h2 id="demo-mode-heading" className="text-lg font-semibold">
                {t(lang, "demoModeTitle")}
              </h2>
              <p className="leading-relaxed">
                {fileNotRead && <strong>{t(lang, "demoModeFile")} </strong>}
                {t(lang, "demoModeBody")}
              </p>
              <div>
                <Button variant="secondary" size="sm" onClick={startOver}>
                  {t(lang, "demoModeCta")}
                </Button>
              </div>
            </div>
          </section>
        )}

        {step === "landing" && (
          <Landing
            lang={lang}
            onStart={startOwn}
            onPersona={startPersona}
            loadingPersona={loadingPersona}
            personaError={personaError?.message ?? null}
            onRetryPersona={() => personaError && void startPersona(personaError.id)}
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
            pendingFacts={pendingFacts}
            onAnswerPending={answerPending}
            pending={chatPending}
            error={chatError}
            done={chatDone}
            choices={chatMeta.choices}
            progress={chatMeta.progress}
            onSend={sendChat}
            onRetry={retryChat}
            onFinish={goToResults}
          />
        )}
        {step === "results" && evalResult && <UnverifiedNotice lang={lang} fields={evalResult.unverified_fields} />}
        {step === "results" && (
          <ResultsStep
            lang={lang}
            facts={facts}
            result={evalResult}
            loading={evalLoading}
            error={evalError}
            onRetry={() => void runEvaluate(facts)}
            onMoreQuestions={moreQuestions}
            documents={docs.flatMap((d) => (d.doc ? [d.doc] : []))}
            packet={{ name: packetName, setName: setPacketName, onDownload: downloadPacket, state: packetState }}
          />
        )}
      </main>

      <div aria-live="polite" role="status" className="sr-only">
        {announce}
      </div>
    </>
  );
}
