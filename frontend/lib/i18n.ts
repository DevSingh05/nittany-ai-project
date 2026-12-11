// All UI strings live here. Aim for a 6th-grade reading level in both languages.
import type { DocType, FactKey, Lang, Program, Status } from "./types";

const en = {
  appName: "CoverageKeeper",
  skipToContent: "Skip to main content",
  langToggleLabel: "Language",
  demoBadge: "Demo data",
  demoBadgeShort: "Demo",
  demoBadgeHelp: "Our server isn't connected right now, so you're seeing sample answers.",
  notGov: "CoverageKeeper is a student project. It is not a government website and is not part of PA DHS.",

  // Landing
  heroTitle: "Keep your Medicaid and SNAP.",
  heroValue: "Take photos of your letters and pay stubs. We'll tell you where you stand and help you build your proof.",
  startCta: "Start with my documents",
  tryDemoCta: "Or try a demo first",
  whatsChangingTitle: "What's changing",
  whatsChanging1:
    "New federal rules say many adults on Medicaid and SNAP must work, go to school, train or volunteer about 80 hours a month. Some people don't have to, because they qualify for an exemption.",
  whatsChanging2:
    "Pennsylvania plans to start checking for Medicaid on July 1, 2027. Many people who qualify could still lose coverage because of missing paperwork.",
  enforcementIn: "days until July 1, 2027",
  howTitle: "How it works",
  how1Title: "Take photos",
  how1Body: "Your DHS letter, pay stubs or school letter.",
  how2Title: "Answer a few questions",
  how2Body: "Simple questions about work, school, health and family.",
  how3Title: "Get your results",
  how3Body: "See where you stand and download a proof packet.",
  privacyNote: "We don't send anything to DHS. You decide what to share.",
  demoTitle: "Try a demo",
  demoIntro: "See how it works with a sample person. No uploads needed.",
  demoStart: "Try {name}'s case",
  personaMaria: "34, Altoona. Delivers food and cleans homes.",
  personaJames: "51, Lock Haven. Cares for his mother, who has dementia.",
  personaPriya: "22, Penn State Altoona student with a campus job.",
  personaJordan: "20, Penn State Altoona sophomore with Work-Study. Told students can't get SNAP.",
  loadingPersona: "Loading the demo…",

  // Steps
  stepLabel: "Step {n} of {total}",
  stepDocs: "Documents",
  stepQuestions: "Questions",
  stepResults: "Results",
  back: "Back",
  startOver: "Start over",

  // Upload
  uploadTitle: "Add your documents",
  uploadIntro:
    "Add your DHS letter, recent pay stubs, or a school enrollment letter. A clear photo from your phone is fine.",
  dropHere: "Drag files here",
  dropOr: "or",
  chooseFiles: "Choose files",
  takePhoto: "Take a photo",
  fileTypes: "Photos or PDF files",
  dropActive: "Drop to add",
  reading: "Reading {file}…",
  readingDone: "Finished reading {file}.",
  readFailed: "We couldn't read this file.",
  tryAgain: "Try again",
  remove: "Remove",
  removeDoc: "Remove {file}",
  confidence: "How sure we are",
  confHigh: "Very sure",
  confMed: "Fairly sure",
  confLow: "Not sure. Please check.",
  keyFields: "What we found",
  noDocsYet: "No documents yet. You can also skip this and just answer questions.",
  continueToQuestions: "Continue",
  skipDocs: "Skip, I'll answer questions",
  docsAdded: "{n} documents added",
  docAdded: "1 document added",

  // Interview
  interviewTitle: "A few questions",
  interviewIntro: "Answer in your own words. You can skip any question.",
  chatLog: "Conversation",
  you: "You",
  assistant: "CoverageKeeper",
  typeAnswer: "Type your answer",
  send: "Send",
  thinking: "Thinking…",
  quickYes: "Yes",
  quickNo: "No",
  quickNotSure: "Not sure",
  skipToResults: "Skip to my results",
  seeResults: "See my results",
  interviewDone: "Thanks. We have what we need.",
  interviewError: "Something went wrong. Your answers are saved. Please try again.",
  knownTitle: "What we know so far",
  knownEmpty: "Nothing yet. Add documents or answer questions.",
  yes: "Yes",
  no: "No",

  // Verdict
  resultsTitle: "Your results",
  resultsIntro: "Here is where you stand for each program, and why.",
  checking: "Checking the rules…",
  resultsReady: "Your results are ready.",
  resultsError: "We couldn't check the rules right now.",
  whyTitle: "Why",
  ruleMet: "Yes",
  ruleNotMet: "No",
  ruleUnknown: "Not sure yet",
  decidedThis: "What decided this",
  confirmedSoFar: "What we could confirm",
  holdingUp: "What's holding this up",
  otherRules: "{n} other rules we checked",
  otherNotApply: "No: {n}",
  otherUnknown: "Not sure yet: {n}",
  otherUnknownHint: "Answer more questions to check them.",
  readRule: "Read the rule",
  opensNewTab: "(opens in a new tab)",
  proofNeeded: "Proof to keep",
  missingTitle: "We still need to know",
  answerMore: "Answer more questions",
  englishOnlyNote: "",
  proofWouldHelp: "Proof that would help",
  deadline: "Deadline",
  daysLeft: "{n} days left",
  dayLeft: "1 day left",
  dueToday: "Due today",
  pastDue: "This date has passed",
  rulesVersion: "Rules version {v}",
  nextStepsTitle: "What to do next",
  packetTitle: "Your proof packet",
  packetIntro:
    "A PDF with your results, the proof you need, and your deadlines. Bring it to your caseworker or keep it for your records.",
  packetName: "Your name on the packet (optional)",
  packetDownload: "Download PDF packet",
  packetBuilding: "Building your packet…",
  packetReady: "Your packet has downloaded.",
  packetError: "We couldn't build your packet. Please try again.",
  disclaimerFallback:
    "CoverageKeeper gives information, not legal advice. Only Pennsylvania DHS can decide your benefits. Check your letters and talk to your caseworker.",

  // Errors
  networkError: "We couldn't reach the server.",
  genericError: "Something went wrong.",

  // Landing polish (#23)
  heroEyebrow: "For Pennsylvanians on Medicaid and SNAP",
  trustFree: "Free to use",
  trustLangs: "English and Spanish",
  trustNoSave: "We don't save your files",
  previewLabel: "Example of a result",
  previewName: "James, 51",
  previewReason: "Cares for his mother, who has dementia.",
  previewProof: "Proof to keep: a note from her doctor",
  previewDecided: "Checked against the written rules",
  personaDocs: "{n} sample documents",
  personaDoc: "1 sample document",

  // Consent before upload
  consentTitle: "Before you add documents",
  consentBody:
    "To read your documents, we send the pictures to an AI model. CoverageKeeper doesn't store your documents, photos or answers. When you close this page, they're gone.",
  consentLink: "What the AI can and can't do",

  // Field confirmation
  confirmTitle: "Check what we read",
  confirmIntro: "Look at the items marked \"Please check\". Tap \"Looks right\" or fix the number.",
  confirmNeeded: "Please check",
  confirmBtn: "Looks right",
  editBtn: "Fix it",
  saveBtn: "Save",
  cancelBtn: "Cancel",
  confirmedLabel: "You confirmed this",
  editedLabel: "You fixed this",
  sourceQuote: "Where we read this",
  fieldConfHigh: "Clear",
  fieldConfMed: "Probably right",
  fieldConfLow: "Hard to read",
  confirmRemaining: "Check {n} more items to continue.",
  confirmRemainingOne: "Check 1 more item to continue.",
  couldntRead: "Parts of this document were hard to read. Check the items below, or add a clearer photo.",
  editFieldLabel: "Correct value for {field}",
  fieldSaved: "Saved. {field} is now {value}.",
  fieldConfirmed: "{field} confirmed.",

  // Chat guard
  guardChecked: "{n} numbers checked against your documents",
  guardCheckedOne: "1 number checked against your documents",
  guardCaught: "Caught and removed, didn't match your documents: {list}",
  guardFallback: "We double-checked this answer",
  guardFallbackHelp:
    "A number in the first answer didn't match your documents, so we replaced it with an answer we could check.",
  chatStarting: "Starting the conversation…",

  // Results
  decidedBadge: "Decided by the rules engine, not AI",
  decidedWhat: "What does this mean?",
  decidedHelp:
    "This result comes from fixed rules written from the law. The same answers always give the same result. AI only helps read your documents and ask questions. It never decides your result.",
  decidedSource: "Source: {v}",

  // Feedback
  feedbackTitle: "Was this right?",
  feedbackPrototype: "Prototype",
  feedbackIntro: "Tell us if this matches your situation. It helps us make CoverageKeeper better.",
  feedbackYes: "Yes, this looks right",
  feedbackNo: "No, something is wrong",
  feedbackNoteLabel: "Anything we should know? (optional)",
  feedbackSend: "Send feedback",
  feedbackThanks: "Thank you. Your feedback helps us improve.",
  feedbackLocal: "In this prototype, feedback stays on your device. Nothing is sent.",
  footerLimits: "How it works and its limits",

  // Insights (PA student SNAP gap model)
  insightsEyebrow: "Measured with public data",
  insightsTitle: "Why this matters in Pennsylvania",
  insightsHeadline:
    "About {n} PA college students (±{moe}) look SNAP-eligible under student rules but live in households not getting SNAP.",
  insightsShareLabel: "of likely-eligible students live in a household not getting SNAP",
  insightsSharePts: "±{n} pts",
  insightsMapAlt:
    "Map of Pennsylvania shaded by region, showing the share of likely SNAP-eligible college students in households not getting SNAP. Allegheny County and Central PA are darkest, at 80% or more. Southeast suburbs and South Central are 75 to 80%. Northeast & Lehigh Valley and Northwest are 70 to 75%. Philadelphia and Southwest are the lightest, at 65 to 70%. The same numbers are in the chart above the map.",
  insightsMapCaption: "Darker means a bigger share of likely-eligible students are not getting SNAP. The numbers are the same as in the chart above.",
  insightsChartTitle: "Share of likely-eligible students in households not getting SNAP, by region",
  insightsChartNote: "Regions with fewer students surveyed have wider margins of error.",
  insightsChartState: "Statewide: about {pct}%.",
  insightsLegendBar: "Estimated share",
  insightsLegendMoe: "90% margin of error",
  insightsLegendState: "Statewide, about {pct}%",
  insightsMapToggle: "See these regions on a map",
  insightsRegionShare: "{pct}% ±{moe}",
  insightsRegionStudents: "≈{n} students",
  insightsRegionSample: "{n} surveyed",
  insightsHowTitle: "How we know",
  insightsSourceTitle: "Source",
  insightsSource:
    "U.S. Census American Community Survey 2023 public microdata (PUMS) for Pennsylvania. Every number is survey-weighted. The ± margins are 90% margins from the Census replicate weights.",
  insightsModelTitle: "Model",
  insightsModel:
    "An explainable logistic regression looks at which likely-eligible students live in households without SNAP. On held-out data it scores an AUC of {auc}, compared with {base} for guessing.",
  insightsAccuracy:
    "To be plain: its accuracy is {acc}%, which barely beats the {baseAcc}% you get by always guessing \"not getting SNAP\". It shows patterns across groups. It can't predict any one person.",
  insightsUseTitle: "How it's used",
  insightsUse:
    "Only to plan outreach by region and group. It is never used to score, rank or screen any person, and it plays no part in your result.",
  insightsFactorsTitle: "Factors linked to missing SNAP",
  insightsFactorsHelp:
    "Odds ratio above 1 means more likely to be missing SNAP. Below 1 means less likely. Compared with a public-college undergraduate who works 35+ hours and doesn't live with a parent.",
  insightsOddsRatio: "Odds ratio {n}",
  insightsMoreLikely: "More likely to miss SNAP",
  insightsLessLikely: "Less likely to miss SNAP",
  factorPrivate: "Goes to a private college",
  factorGrad: "Graduate student",
  factorLivesWithParent: "Lives with a parent",
  factorNoWork: "Works 0 hours",
  insightsDocLink: "Read the full method and limits",
  insightsCompactBody: "If you're a student, check the SNAP student rules. Many people who qualify never apply.",
  insightsLoading: "Loading Pennsylvania data…",

  // Act on it: script, calendar, read aloud
  actTitle: "What to do next",
  listen: "Listen",
  listenStop: "Stop",
  listenSummary: "Listen to my results",
  listenScript: "Listen to this script",
  summarySpoken: "{program}: {status}. {help}",
  summaryDeadlineSpoken: "Deadline: {date}.",
  calendarAdd: "Add {program} deadline to my calendar",
  calendarHelp: "Downloads a calendar file with a reminder 7 days before.",
  calendarEventTitle: "{program} deadline (CoverageKeeper)",
  calendarEventBody:
    "Last day to respond for {program}: {date}. Check your DHS letter for the exact date. This reminder comes from CoverageKeeper, a student project, not from PA DHS.",
  calendarAlarm: "{program} deadline in 7 days",
  calendarDone: "Calendar file downloaded.",
  scriptTitle: "What to tell DHS",
  scriptIntro: "Short lines you can say or select when DHS asks. Each one comes from a rule you meet.",
  scriptNoAi: "Written from fixed templates, not by AI",
  scriptRule: "Rule {id}",
  scriptCopy: "Copy",
  scriptCopyFor: "Copy the {program} script",
  scriptCopied: "Copied.",
  scriptCopyFailed: "Could not copy. Select the text and copy it yourself.",
  scriptSourceDhs: "Source: PA DHS Medicaid changes FAQ",
};

export type MessageKey = keyof typeof en;

const es: Record<MessageKey, string> = {
  appName: "CoverageKeeper",
  skipToContent: "Saltar al contenido principal",
  langToggleLabel: "Idioma",
  demoBadge: "Datos de muestra",
  demoBadgeShort: "Muestra",
  demoBadgeHelp: "Nuestro servidor no está conectado ahora, así que ve respuestas de muestra.",
  notGov:
    "CoverageKeeper es un proyecto de estudiantes. No es un sitio del gobierno y no es parte del DHS de Pensilvania.",

  heroTitle: "Conserve su Medicaid y SNAP.",
  heroValue:
    "Tome fotos de sus cartas y talones de pago. Le diremos cuál es su situación y le ayudaremos a reunir sus pruebas.",
  startCta: "Empezar con mis documentos",
  tryDemoCta: "O pruebe un ejemplo primero",
  whatsChangingTitle: "Qué está cambiando",
  whatsChanging1:
    "Nuevas reglas federales dicen que muchos adultos con Medicaid y SNAP deben trabajar, estudiar, capacitarse o hacer voluntariado unas 80 horas al mes. Algunas personas no tienen que hacerlo porque califican para una exención.",
  whatsChanging2:
    "Pensilvania planea empezar a revisar Medicaid el 1 de julio de 2027. Muchas personas que califican podrían perder su cobertura por falta de papeles.",
  enforcementIn: "días hasta el 1 de julio de 2027",
  howTitle: "Cómo funciona",
  how1Title: "Tome fotos",
  how1Body: "Su carta del DHS, talones de pago o carta de la escuela.",
  how2Title: "Conteste unas preguntas",
  how2Body: "Preguntas sencillas sobre trabajo, escuela, salud y familia.",
  how3Title: "Vea sus resultados",
  how3Body: "Vea cuál es su situación y descargue un paquete de pruebas.",
  privacyNote: "No enviamos nada al DHS. Usted decide qué compartir.",
  demoTitle: "Pruebe un ejemplo",
  demoIntro: "Vea cómo funciona con una persona de ejemplo. No necesita subir nada.",
  demoStart: "Ver el caso de {name}",
  personaMaria: "34 años, Altoona. Reparte comida y limpia casas.",
  personaJames: "51 años, Lock Haven. Cuida a su madre, que tiene demencia.",
  personaPriya: "22 años, estudiante de Penn State Altoona con trabajo en el campus.",
  personaJordan: "20 años, estudiante de segundo año en Penn State Altoona con Work-Study. Le dijeron que los estudiantes no reciben SNAP.",
  loadingPersona: "Cargando el ejemplo…",

  stepLabel: "Paso {n} de {total}",
  stepDocs: "Documentos",
  stepQuestions: "Preguntas",
  stepResults: "Resultados",
  back: "Atrás",
  startOver: "Empezar de nuevo",

  uploadTitle: "Agregue sus documentos",
  uploadIntro:
    "Agregue su carta del DHS, talones de pago recientes o una carta de inscripción escolar. Una foto clara con su teléfono está bien.",
  dropHere: "Arrastre los archivos aquí",
  dropOr: "o",
  chooseFiles: "Elegir archivos",
  takePhoto: "Tomar una foto",
  fileTypes: "Fotos o archivos PDF",
  dropActive: "Suelte para agregar",
  reading: "Leyendo {file}…",
  readingDone: "Terminamos de leer {file}.",
  readFailed: "No pudimos leer este archivo.",
  tryAgain: "Intentar de nuevo",
  remove: "Quitar",
  removeDoc: "Quitar {file}",
  confidence: "Qué tan seguros estamos",
  confHigh: "Muy seguros",
  confMed: "Bastante seguros",
  confLow: "No estamos seguros. Revíselo.",
  keyFields: "Lo que encontramos",
  noDocsYet: "Todavía no hay documentos. También puede saltar este paso y solo contestar preguntas.",
  continueToQuestions: "Continuar",
  skipDocs: "Saltar, prefiero contestar preguntas",
  docsAdded: "{n} documentos agregados",
  docAdded: "1 documento agregado",

  interviewTitle: "Unas preguntas",
  interviewIntro: "Conteste con sus propias palabras. Puede saltar cualquier pregunta.",
  chatLog: "Conversación",
  you: "Usted",
  assistant: "CoverageKeeper",
  typeAnswer: "Escriba su respuesta",
  send: "Enviar",
  thinking: "Pensando…",
  quickYes: "Sí",
  quickNo: "No",
  quickNotSure: "No estoy seguro/a",
  skipToResults: "Saltar a mis resultados",
  seeResults: "Ver mis resultados",
  interviewDone: "Gracias. Ya tenemos lo que necesitamos.",
  interviewError: "Algo salió mal. Sus respuestas están guardadas. Inténtelo de nuevo.",
  knownTitle: "Lo que sabemos hasta ahora",
  knownEmpty: "Nada todavía. Agregue documentos o conteste preguntas.",
  yes: "Sí",
  no: "No",

  resultsTitle: "Sus resultados",
  resultsIntro: "Esta es su situación en cada programa y por qué.",
  checking: "Revisando las reglas…",
  resultsReady: "Sus resultados están listos.",
  resultsError: "No pudimos revisar las reglas en este momento.",
  whyTitle: "Por qué",
  ruleMet: "Sí",
  ruleNotMet: "No",
  ruleUnknown: "Aún no sabemos",
  decidedThis: "Lo que decidió esto",
  confirmedSoFar: "Lo que pudimos confirmar",
  holdingUp: "Lo que falta para cumplir",
  otherRules: "Otras {n} reglas que revisamos",
  otherNotApply: "No: {n}",
  otherUnknown: "Aún no sabemos: {n}",
  otherUnknownHint: "Conteste más preguntas para revisarlas.",
  readRule: "Leer la regla",
  opensNewTab: "(se abre en una pestaña nueva)",
  proofNeeded: "Pruebas que debe guardar",
  missingTitle: "Todavía necesitamos saber",
  answerMore: "Contestar más preguntas",
  englishOnlyNote:
    "Nota: por ahora, los resúmenes de documentos y las explicaciones de las reglas solo están en inglés.",
  proofWouldHelp: "Pruebas que podrían ayudar",
  deadline: "Fecha límite",
  daysLeft: "Quedan {n} días",
  dayLeft: "Queda 1 día",
  dueToday: "Vence hoy",
  pastDue: "Esta fecha ya pasó",
  rulesVersion: "Versión de las reglas {v}",
  nextStepsTitle: "Qué hacer ahora",
  packetTitle: "Su paquete de pruebas",
  packetIntro:
    "Un PDF con sus resultados, las pruebas que necesita y sus fechas límite. Llévelo a su trabajador social o guárdelo para sus registros.",
  packetName: "Su nombre en el paquete (opcional)",
  packetDownload: "Descargar paquete PDF",
  packetBuilding: "Preparando su paquete…",
  packetReady: "Su paquete se descargó.",
  packetError: "No pudimos preparar su paquete. Inténtelo de nuevo.",
  disclaimerFallback:
    "CoverageKeeper da información, no asesoría legal. Solo el DHS de Pensilvania puede decidir sus beneficios. Revise sus cartas y hable con su trabajador social.",

  networkError: "No pudimos conectar con el servidor.",
  genericError: "Algo salió mal.",

  heroEyebrow: "Para personas en Pensilvania con Medicaid y SNAP",
  trustFree: "Gratis",
  trustLangs: "Inglés y español",
  trustNoSave: "No guardamos sus archivos",
  previewLabel: "Ejemplo de un resultado",
  previewName: "James, 51 años",
  previewReason: "Cuida a su madre, que tiene demencia.",
  previewProof: "Prueba que debe guardar: una nota de su médico",
  previewDecided: "Revisado con las reglas escritas",
  personaDocs: "{n} documentos de muestra",
  personaDoc: "1 documento de muestra",

  consentTitle: "Antes de agregar documentos",
  consentBody:
    "Para leer sus documentos, enviamos las fotos a un modelo de inteligencia artificial (IA). CoverageKeeper no guarda sus documentos, fotos ni respuestas. Cuando cierre esta página, se borran.",
  consentLink: "Lo que la IA puede y no puede hacer",

  confirmTitle: "Revise lo que leímos",
  confirmIntro: "Mire los datos marcados con \"Revíselo\". Toque \"Está bien\" o corrija el dato.",
  confirmNeeded: "Revíselo",
  confirmBtn: "Está bien",
  editBtn: "Corregir",
  saveBtn: "Guardar",
  cancelBtn: "Cancelar",
  confirmedLabel: "Usted lo confirmó",
  editedLabel: "Usted lo corrigió",
  sourceQuote: "Dónde lo leímos",
  fieldConfHigh: "Claro",
  fieldConfMed: "Probablemente bien",
  fieldConfLow: "Difícil de leer",
  confirmRemaining: "Revise {n} datos más para continuar.",
  confirmRemainingOne: "Revise 1 dato más para continuar.",
  couldntRead:
    "Partes de este documento fueron difíciles de leer. Revise los datos de abajo o agregue una foto más clara.",
  editFieldLabel: "Valor correcto de {field}",
  fieldSaved: "Guardado. {field} ahora es {value}.",
  fieldConfirmed: "{field} confirmado.",

  guardChecked: "{n} números revisados con sus documentos",
  guardCheckedOne: "1 número revisado con sus documentos",
  guardCaught: "Detectado y quitado, no coincidía con sus documentos: {list}",
  guardFallback: "Revisamos esta respuesta dos veces",
  guardFallbackHelp:
    "Un número de la primera respuesta no coincidía con sus documentos, así que la cambiamos por una respuesta que pudimos revisar.",
  chatStarting: "Empezando la conversación…",

  decidedBadge: "Lo decidieron las reglas, no la IA",
  decidedWhat: "¿Qué significa esto?",
  decidedHelp:
    "Este resultado viene de reglas fijas escritas a partir de la ley. Las mismas respuestas siempre dan el mismo resultado. La IA solo ayuda a leer sus documentos y hacer preguntas. Nunca decide su resultado.",
  decidedSource: "Fuente: {v}",

  feedbackTitle: "¿Fue correcto?",
  feedbackPrototype: "Prototipo",
  feedbackIntro: "Díganos si esto coincide con su situación. Nos ayuda a mejorar CoverageKeeper.",
  feedbackYes: "Sí, se ve bien",
  feedbackNo: "No, algo está mal",
  feedbackNoteLabel: "¿Algo que debamos saber? (opcional)",
  feedbackSend: "Enviar comentario",
  feedbackThanks: "Gracias. Sus comentarios nos ayudan a mejorar.",
  feedbackLocal: "En este prototipo, los comentarios se quedan en su dispositivo. No se envía nada.",
  footerLimits: "Cómo funciona y sus límites",

  insightsEyebrow: "Medido con datos públicos",
  insightsTitle: "Por qué esto importa en Pensilvania",
  insightsHeadline:
    "Unos {n} estudiantes universitarios de PA (±{moe}) parecen calificar para SNAP según las reglas para estudiantes, pero viven en hogares que no reciben SNAP.",
  insightsShareLabel: "de los estudiantes que probablemente califican viven en un hogar sin SNAP",
  insightsSharePts: "±{n} puntos",
  insightsMapAlt:
    "Mapa de Pensilvania sombreado por región. Muestra qué parte de los estudiantes universitarios que probablemente califican para SNAP viven en hogares sin SNAP. El condado de Allegheny y el centro de PA son los más oscuros, con 80% o más. Los suburbios del sureste y el centro-sur están entre 75 y 80%. El noreste y Lehigh Valley y el noroeste están entre 70 y 75%. Filadelfia y el suroeste son los más claros, entre 65 y 70%. Los mismos números están en la gráfica que aparece arriba del mapa.",
  insightsMapCaption: "Más oscuro significa que más estudiantes que probablemente califican no reciben SNAP. Los números son los mismos que en la gráfica de arriba.",
  insightsChartTitle: "Porcentaje de estudiantes que probablemente califican y viven en hogares sin SNAP, por región",
  insightsChartNote: "Las regiones con menos estudiantes encuestados tienen márgenes de error más amplios.",
  insightsChartState: "En todo el estado: cerca del {pct}%.",
  insightsLegendBar: "Porcentaje estimado",
  insightsLegendMoe: "Margen de error del 90%",
  insightsLegendState: "Todo el estado, cerca del {pct}%",
  insightsMapToggle: "Ver estas regiones en un mapa",
  insightsRegionShare: "{pct}% ±{moe}",
  insightsRegionStudents: "≈{n} estudiantes",
  insightsRegionSample: "{n} encuestados",
  insightsHowTitle: "Cómo lo sabemos",
  insightsSourceTitle: "Fuente",
  insightsSource:
    "Microdatos públicos (PUMS) de la Encuesta sobre la Comunidad Estadounidense 2023 del Censo de EE. UU., para Pensilvania. Cada número usa los pesos de la encuesta. Los márgenes ± son de 90% y salen de los pesos replicados del Censo.",
  insightsModelTitle: "Modelo",
  insightsModel:
    "Una regresión logística fácil de explicar estudia qué estudiantes que probablemente califican viven en hogares sin SNAP. Con datos de prueba aparte, logra un AUC de {auc}, comparado con {base} al adivinar.",
  insightsAccuracy:
    "Para ser claros: su exactitud es {acc}%, apenas mejor que el {baseAcc}% que se logra al adivinar siempre \"no recibe SNAP\". Muestra patrones entre grupos. No puede predecir a una persona.",
  insightsUseTitle: "Para qué se usa",
  insightsUse:
    "Solo para planear el alcance por región y grupo. Nunca se usa para calificar, ordenar o evaluar a una persona, y no influye en su resultado.",
  insightsFactorsTitle: "Factores ligados a no recibir SNAP",
  insightsFactorsHelp:
    "Una razón de probabilidades mayor que 1 significa más probable que no reciba SNAP. Menor que 1 significa menos probable. Se compara con un estudiante de licenciatura en una universidad pública que trabaja 35+ horas y no vive con sus padres.",
  insightsOddsRatio: "Razón de probabilidades {n}",
  insightsMoreLikely: "Más probable que no reciba SNAP",
  insightsLessLikely: "Menos probable que no reciba SNAP",
  factorPrivate: "Va a una universidad privada",
  factorGrad: "Estudiante de posgrado",
  factorLivesWithParent: "Vive con su madre o padre",
  factorNoWork: "Trabaja 0 horas",
  insightsDocLink: "Lea el método completo y sus límites",
  insightsCompactBody:
    "Si usted es estudiante, revise las reglas de SNAP para estudiantes. Muchas personas que califican nunca lo solicitan.",
  insightsLoading: "Cargando datos de Pensilvania…",

  actTitle: "Qué hacer ahora",
  listen: "Escuchar",
  listenStop: "Detener",
  listenSummary: "Escuchar mis resultados",
  listenScript: "Escuchar este guion",
  summarySpoken: "{program}: {status}. {help}",
  summaryDeadlineSpoken: "Fecha límite: {date}.",
  calendarAdd: "Agregar la fecha límite de {program} a mi calendario",
  calendarHelp: "Descarga un archivo de calendario con un recordatorio 7 días antes.",
  calendarEventTitle: "Fecha límite de {program} (CoverageKeeper)",
  calendarEventBody:
    "Último día para responder sobre {program}: {date}. Revise su carta del DHS para ver la fecha exacta. Este recordatorio viene de CoverageKeeper, un proyecto estudiantil, no del DHS de Pensilvania.",
  calendarAlarm: "Fecha límite de {program} en 7 días",
  calendarDone: "Se descargó el archivo de calendario.",
  scriptTitle: "Qué decirle al DHS",
  scriptIntro: "Frases cortas que puede decir o marcar cuando el DHS le pregunte. Cada una viene de una regla que usted cumple.",
  scriptNoAi: "Escrito con plantillas fijas, no por IA",
  scriptRule: "Regla {id}",
  scriptCopy: "Copiar",
  scriptCopyFor: "Copiar el guion de {program}",
  scriptCopied: "Copiado.",
  scriptCopyFailed: "No se pudo copiar. Seleccione el texto y cópielo usted mismo.",
  scriptSourceDhs: "Fuente: preguntas frecuentes del DHS de Pensilvania sobre los cambios de Medicaid",
};

export const INSIGHTS_DOC_URL =
  "https://github.com/DevSingh05/nittany-ai-project/blob/coveragekeeper/prototype/docs/student-snap-gap.md";

/** Region names as they appear in GET /api/insights `regions`. */
export const regionLabels: Record<Lang, Record<string, string>> = {
  en: {},
  es: {
    "Allegheny County": "Condado de Allegheny",
    Central: "Centro",
    "Northeast & Lehigh Valley": "Noreste y Lehigh Valley",
    Northwest: "Noroeste",
    Philadelphia: "Filadelfia",
    "South Central": "Centro-sur",
    "Southeast suburbs": "Suburbios del sureste",
    Southwest: "Suroeste",
  },
};

export const MODEL_CARD_URL =
  "https://github.com/DevSingh05/nittany-ai-project/blob/coveragekeeper/prototype/docs/model-card.md";

const dictionaries: Record<Lang, Record<MessageKey, string>> = { en, es };

export function t(lang: Lang, key: MessageKey, vars?: Record<string, string | number>): string {
  let s = dictionaries[lang][key] ?? en[key];
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}

export const programLabels: Record<Lang, Record<Program, string>> = {
  en: { medicaid: "Medicaid", snap: "SNAP (food help)" },
  es: { medicaid: "Medicaid", snap: "SNAP (ayuda para comida)" },
};

export const statusLabels: Record<Lang, Record<Status, { label: string; help: string }>> = {
  en: {
    exempt: { label: "Exempt", help: "You don't have to meet the work rule." },
    compliant: { label: "Meets the rule", help: "You meet the rule now. Keep your proof." },
    at_risk: { label: "At risk", help: "You may lose benefits unless something changes." },
    needs_info: { label: "Needs more info", help: "We need a few more answers to be sure." },
  },
  es: {
    exempt: { label: "Exento/a", help: "No tiene que cumplir la regla de trabajo." },
    compliant: { label: "Cumple la regla", help: "Ahora cumple la regla. Guarde sus pruebas." },
    at_risk: { label: "En riesgo", help: "Podría perder beneficios si nada cambia." },
    needs_info: { label: "Falta información", help: "Necesitamos unas respuestas más para estar seguros." },
  },
};

export const docTypeLabels: Record<Lang, Record<DocType, string>> = {
  en: {
    dhs_notice: "DHS letter",
    paystub: "Pay stub",
    school_enrollment: "School enrollment letter",
    medical_note: "Doctor's note",
    financial_aid_offer: "Financial aid offer",
    snap_notice: "SNAP notice",
    other: "Other document",
  },
  es: {
    dhs_notice: "Carta del DHS",
    paystub: "Talón de pago",
    school_enrollment: "Carta de inscripción escolar",
    medical_note: "Nota del médico",
    financial_aid_offer: "Oferta de ayuda financiera",
    snap_notice: "Aviso de SNAP",
    other: "Otro documento",
  },
};

export const factLabels: Record<Lang, Record<FactKey, string>> = {
  en: {
    age: "Age",
    programs: "Programs",
    county: "County",
    monthly_work_hours: "Work hours per month",
    monthly_earned_income: "Earnings per month",
    monthly_volunteer_hours: "Volunteer hours per month",
    monthly_job_training_hours: "Job training hours per month",
    enrolled_in_school: "In school",
    school_enrollment_level: "School enrollment",
    higher_education_student: "In college at least half-time",
    work_study: "Has a Work-Study job",
    parent_of_child_under_14: "Parent of a child 13 or younger",
    parent_of_child_under_18: "Parent of a child under 18",
    caregiver_of_disabled_person: "Cares for someone with a disability",
    pregnant_or_postpartum: "Pregnant or recently gave birth",
    pregnant: "Pregnant now",
    medically_frail: "Serious health condition",
    has_disability: "Has a disability",
    in_sud_treatment: "In drug or alcohol treatment",
    recent_hospital_or_inpatient: "Recent hospital stay",
    veteran: "Veteran",
    va_total_disability: "100% VA disability rating",
    tribal_member: "Tribal member",
    recently_incarcerated: "Recently released from jail or prison",
    receiving_unemployment: "Getting unemployment",
    homeless: "Without stable housing",
    former_foster_youth_under_26: "Former foster youth under 26",
    renewal_date: "Renewal date",
    notice_date: "Letter date",
    receiving_tanf: "Gets TANF cash assistance",
    in_approved_ce_program: "In a DHS-approved college program (Act 101, TRIO, Chafee…)",
    child_under_6: "Cares for a child under 6",
    child_6_to_11_without_care: "Child 6–11 without child care",
    single_parent_child_under_12: "Single parent of a child under 12",
    meal_plan_meals_per_week: "Meal plan meals per week",
    snap_denied: "SNAP was denied",
    snap_denial_date: "SNAP denial date",
  },
  es: {
    age: "Edad",
    programs: "Programas",
    county: "Condado",
    monthly_work_hours: "Horas de trabajo al mes",
    monthly_earned_income: "Ingresos al mes",
    monthly_volunteer_hours: "Horas de voluntariado al mes",
    monthly_job_training_hours: "Horas de capacitación al mes",
    enrolled_in_school: "Estudia",
    school_enrollment_level: "Inscripción escolar",
    higher_education_student: "En la universidad por lo menos medio tiempo",
    work_study: "Tiene un trabajo de Work-Study (estudio y trabajo)",
    parent_of_child_under_14: "Padre/madre de un niño de 13 años o menos",
    parent_of_child_under_18: "Padre/madre de un menor de 18 años",
    caregiver_of_disabled_person: "Cuida a alguien con discapacidad",
    pregnant_or_postpartum: "Embarazada o dio a luz hace poco",
    pregnant: "Embarazada ahora",
    medically_frail: "Problema de salud grave",
    has_disability: "Tiene una discapacidad",
    in_sud_treatment: "En tratamiento por drogas o alcohol",
    recent_hospital_or_inpatient: "Estuvo en el hospital hace poco",
    veteran: "Veterano/a",
    va_total_disability: "Discapacidad del VA de 100%",
    tribal_member: "Miembro de una tribu",
    recently_incarcerated: "Salió de la cárcel hace poco",
    receiving_unemployment: "Recibe desempleo",
    homeless: "Sin vivienda estable",
    former_foster_youth_under_26: "Joven de crianza temporal menor de 26",
    renewal_date: "Fecha de renovación",
    notice_date: "Fecha de la carta",
    receiving_tanf: "Recibe asistencia en efectivo TANF",
    in_approved_ce_program: "En un programa universitario aprobado por el DHS (Act 101, TRIO, Chafee…)",
    child_under_6: "Cuida a un niño menor de 6 años",
    child_6_to_11_without_care: "Niño de 6 a 11 años sin cuidado infantil",
    single_parent_child_under_12: "Padre/madre soltero/a de un niño menor de 12",
    meal_plan_meals_per_week: "Comidas por semana del plan de comidas",
    snap_denied: "Le negaron SNAP",
    snap_denial_date: "Fecha de la negación de SNAP",
  },
};

export const enrollmentLabels: Record<Lang, Record<string, string>> = {
  en: { full_time: "Full-time", half_time: "Half-time", less_than_half_time: "Less than half-time" },
  es: { full_time: "Tiempo completo", half_time: "Medio tiempo", less_than_half_time: "Menos de medio tiempo" },
};

/** Turn a snake_case field name from a document into readable text. */
export function humanizeKey(key: string): string {
  const s = key.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function formatDate(iso: string, lang: Lang): string {
  const [y, m, d] = iso.split("-").map(Number);
  if (!y || !m || !d) return iso;
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString(lang === "es" ? "es-US" : "en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
    timeZone: "UTC",
  });
}

export function formatMoney(n: number, lang: Lang): string {
  return n.toLocaleString(lang === "es" ? "es-US" : "en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
}
