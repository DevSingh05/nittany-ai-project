// Flesch-Kincaid grade level of the English copy on the results screen.
// Usage: node scripts/readability.mjs [path to i18n.ts] [--all]   (fails above grade 6)
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const file = process.argv.slice(2).find((a) => !a.startsWith("--")) ?? fileURLToPath(new URL("../lib/i18n.ts", import.meta.url));
const src = readFileSync(file, "utf8");
const en = src.slice(src.indexOf("const en = {"), src.indexOf("const es"));

const KEYS = [
  "resultsTitle", "verdictReason", "verdictHolding", "packetDownload", "packetBuilding", "packetReady",
  "packetName", "proofNeeded", "goodToKnow", "goodToKnowBody", "calendarAddAll", "discWhy", "discTell",
  "discNext", "discTime", "discFacts", "discRules", "showMore", "showLess", "overTimeEnforce", "answerBtn",
  "ruleUnknown", "ruleNotMet", "whyNeedsFact", "scriptHeading", "scriptBring", "scriptAnswerBy",
  "scriptEmpty", "scriptGoQuestions", "scriptCopyAll", "decidedHelp", "knownTitle",
  "deadline", "daysLeft", "pastDue", "dueToday", "dayLeft",
];
const STATUS = ["You don't have to meet the work rule.", "You meet the rule now. Keep your proof.", "You may lose benefits unless something changes.", "We need a few more answers to be sure."];

function pick(key) {
  const m = en.match(new RegExp(`^  ${key}:\\s*"((?:[^"\\\\]|\\\\.)*)",`, "m"));
  return m ? JSON.parse(`"${m[1]}"`) : null;
}

function syllables(word) {
  const w = word.toLowerCase().replace(/[^a-z]/g, "");
  if (!w) return 0;
  if (w.length <= 3) return 1;
  const m = w.replace(/(?:[^laeiouy]es|ed|[^laeiouy]e)$/, "").replace(/^y/, "").match(/[aeiouy]{1,2}/g);
  return Math.max(1, m ? m.length : 1);
}

function grade(texts) {
  const text = texts.map((t) => t.replace(/\{[^}]+\}/g, "5").replace(/:\s*$/, ".")).map((t) => (/[.!?]$/.test(t) ? t : t + ".")).join(" ");
  const sentences = text.split(/[.!?]+/).filter((s) => s.trim()).length;
  const words = text.match(/[A-Za-z0-9'’]+/g) ?? [];
  const syl = words.reduce((n, w) => n + syllables(w), 0);
  return 0.39 * (words.length / sentences) + 11.8 * (syl / words.length) - 15.59;
}

const all = process.argv.includes("--all");
const every = [...en.matchAll(/^ {2}\w+:\s*"((?:[^"\\]|\\.)*)",/gm)].map((m) => JSON.parse(`"${m[1]}"`));
const texts = all ? every : [...KEYS.map(pick).filter(Boolean), ...STATUS];
const score = grade(texts);
console.log(`Flesch-Kincaid grade: ${score.toFixed(1)} over ${texts.length} strings`);
if (score > 6) {
  console.error("Above grade 6");
  process.exit(1);
}
