// Strings for the "Next steps" section (appeal request, clinician letter, proof bundle).
import type { Lang } from "./types";

const en = {
  title: "Next steps",
  intro: "Three drafts you can use if you need them. You read them, change them, sign them and send them yourself.",
  privacy: "CoverageKeeper does not store these and does not send anything for you. None of them is an official DHS form.",
  suggested: "Fits your answers",
  optional: "Only if it applies",
  preview: "Show preview",
  hidePreview: "Hide preview",
  previewOf: "Preview of {name}",
  download: "Download PDF",
  building: "Making your PDF…",
  ready: "Your PDF is ready.",
  error: "We could not make this PDF. Please try again.",
  loading: "Loading the preview…",
  loadError: "We could not load the preview.",
  fileInfo: "File: {name}, about {kb} KB, {pages} {pageWord}",
  page: "page",
  pages: "pages",
  demoNote: "Sample preview from the offline demo, not from our server.",

  appealTitle: "Appeal request",
  appealBody:
    "A plain letter that asks for a fair hearing. It uses the facts you gave, the rule you may qualify under, and the deadline from the rules.",
  appealDeadline: "Ask by {d}",
  appealNoDeadline: "We did not work out a deadline. Check your notice.",

  clinicianTitle: "Clinician letter",
  clinicianBody:
    "One page you can hand to a clinician. It asks them to describe your condition and how it limits work. They mark the boxes and sign.",

  bundleTitle: "Proof bundle",
  bundleBody: "One PDF with the parts you choose, ready to upload or print.",
  bundleChoose: "Choose what to include",
  bundleDocs: "Your documents",
  bundleRedact: "Leave out details the rules did not need",
  bundleRedactHelp:
    "Removes things like full dates of birth, account numbers and addresses. The preview lists what was left out.",
  bundleLeftOut: "Left out of this bundle",
  bundleIncluded: "In this bundle",
  bundleLimits: "Check the file size and type limits where you upload, or ask your County Assistance Office.",
  bundleNothing: "Nothing left out.",
  noDocs: "No documents uploaded.",
  sectionSummary: "Summary of the check",
  sectionRules: "Rule by rule",
  sectionChecklist: "Proof checklist",
  sectionDocuments: "Your documents",
  sectionAppeal: "Appeal request",
  sectionClinician: "Clinician letter",
};

const es: Record<keyof typeof en, string> = {
  title: "Próximos pasos",
  intro:
    "Tres borradores que puede usar si los necesita. Usted los lee, los cambia, los firma y los envía.",
  privacy:
    "CoverageKeeper no guarda estos documentos y no envía nada por usted. Ninguno es un formulario oficial del DHS.",
  suggested: "Encaja con sus respuestas",
  optional: "Solo si le sirve",
  preview: "Ver vista previa",
  hidePreview: "Ocultar vista previa",
  previewOf: "Vista previa de {name}",
  download: "Descargar PDF",
  building: "Preparando su PDF…",
  ready: "Su PDF está listo.",
  error: "No pudimos preparar este PDF. Inténtelo de nuevo.",
  loading: "Cargando la vista previa…",
  loadError: "No pudimos cargar la vista previa.",
  fileInfo: "Archivo: {name}, unos {kb} KB, {pages} {pageWord}",
  page: "página",
  pages: "páginas",
  demoNote: "Vista previa de muestra de la demostración sin conexión, no de nuestro servidor.",

  appealTitle: "Solicitud de apelación",
  appealBody:
    "Una carta sencilla que pide una audiencia imparcial. Usa los datos que usted dio, la regla en la que puede calificar y la fecha límite de las reglas.",
  appealDeadline: "Pídala antes del {d}",
  appealNoDeadline: "No calculamos una fecha límite. Revise su aviso.",

  clinicianTitle: "Carta para su profesional de salud",
  clinicianBody:
    "Una página que puede entregar a un profesional de salud. Le pide que describa su condición y cómo limita el trabajo. Marca las casillas y firma.",

  bundleTitle: "Paquete de pruebas",
  bundleBody: "Un solo PDF con las partes que usted elija, listo para subir o imprimir.",
  bundleChoose: "Elija qué incluir",
  bundleDocs: "Sus documentos",
  bundleRedact: "Dejar fuera los detalles que las reglas no necesitaron",
  bundleRedactHelp:
    "Quita cosas como fechas de nacimiento completas, números de cuenta y direcciones. La vista previa muestra lo que se dejó fuera.",
  bundleLeftOut: "Lo que se dejó fuera de este paquete",
  bundleIncluded: "Lo que incluye este paquete",
  bundleLimits:
    "Revise los límites de tamaño y tipo de archivo donde lo suba, o pregunte a su Oficina de Asistencia del Condado.",
  bundleNothing: "No se dejó nada fuera.",
  noDocs: "No subió documentos.",
  sectionSummary: "Resumen de la revisión",
  sectionRules: "Regla por regla",
  sectionChecklist: "Lista de pruebas",
  sectionDocuments: "Sus documentos",
  sectionAppeal: "Solicitud de apelación",
  sectionClinician: "Carta para el profesional de salud",
};

export type Ring2Key = keyof typeof en;

export function r2t(lang: Lang, key: Ring2Key, vars?: Record<string, string | number>): string {
  const s = (lang === "es" ? es : en)[key];
  return vars ? s.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? `{${k}}`)) : s;
}
