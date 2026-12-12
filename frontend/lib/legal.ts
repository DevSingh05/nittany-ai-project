// Text of the Terms and Privacy pages. Every statement below was checked against the code on the date
// in LEGAL_UPDATED. If you change what the app stores or sends, change this text in the same pull request.
//
// Where each privacy claim comes from:
//  - No accounts, cookies, storage or tracking: no auth code in backend/app, and no cookie, localStorage,
//    sessionStorage or analytics calls anywhere in frontend/app, components or lib (checked with grep and in a
//    real browser run).
//  - Browser-only features: components/results/ActOnIt.tsx (speechSynthesis, clipboard), lib/ics.ts (calendar
//    file), components/steps/ResultsStep.tsx (the feedback form only sets local state).
//  - Requests to our server: lib/api.ts, lib/ring2.ts, lib/ring1-api.ts, lib/policyPack.ts (all through request()
//    in lib/api.ts). With NEXT_PUBLIC_USE_MOCKS=true none are made.
//  - Nothing saved on the server: no database or file writes in backend/app. The only logging is in
//    backend/app/ai (short failure messages and ai/guard.py log_rejection, which records the numbers it blocked).
//  - What reaches the AI provider: backend/app/ai/extract.py (the file), backend/app/ai/interview.py (messages and
//    the facts JSON), backend/app/ai/llm.py (the only place a provider is called). Demo mode returns before any
//    provider call in both files. Rules, explain, what-if, script, packet and drafts make no model calls.
//  - Free Gemini tier: docs/product/model-card.md section 7.
import type { Lang } from "./types";

export const LEGAL_UPDATED = "2026-12-11";

export interface Block {
  h: string;
  p?: string[];
  ul?: string[];
}

export interface LegalDoc {
  title: string;
  lead: string;
  updated: string;
  contactHeading: string;
  contactLine: string;
  operatedBy: string;
  sections: Block[];
}

const termsEn: LegalDoc = {
  title: "Terms of use",
  lead: "Plain-language terms for using CoverageKeeper. They were written by students and have not been reviewed by a lawyer.",
  updated: "Last updated {date}",
  contactHeading: "Contact",
  contactLine: "Questions about these terms: {email}",
  operatedBy: "Run by {name}.",
  sections: [
    {
      h: "What this is",
      p: [
        "CoverageKeeper is a prototype for learning. It is a student project. It is not a government website and is not part of Pennsylvania DHS.",
      ],
    },
    {
      h: "Not legal advice",
      p: [
        "CoverageKeeper gives general information. It is not legal advice and it does not create a lawyer and client relationship.",
        "Only Pennsylvania DHS decides who keeps Medicaid or SNAP. A result here is a check of your answers against written rules. It is not a decision about you.",
      ],
    },
    {
      h: "No guarantee",
      p: [
        "The rules we use are shown with their version and sources. They may be incomplete, out of date or read differently by DHS. A result may be wrong.",
        "An AI reads your documents when the server has a live key. It can misread a number or a date. We have not measured how accurate it is, so please check every field it shows you.",
        "We do not promise that you will keep, get or lose any benefit because of what you see here.",
      ],
    },
    {
      h: "What it does not do",
      ul: [
        "It does not send anything to DHS or to anyone else.",
        "It does not file appeals, renew benefits or contact your caseworker.",
        "It does not save your documents, answers or results. See the Privacy page.",
        "The PDF packets and letters are drafts for you to read, correct and decide whether to share.",
      ],
    },
    {
      h: "What we ask of you",
      ul: [
        "Only add documents that are yours or that you have permission to use.",
        "Check the packet and every number before you give it to anyone.",
        "Follow the dates on your letters from DHS. Do not rely on this site alone for a deadline.",
      ],
    },
    {
      h: "Limits",
      ul: [
        "It covers Medicaid and SNAP in Pennsylvania only.",
        "It is available in English and Spanish. Some rule text and proof names stay in English.",
        "Figures and rules come from public sources that we link. Those sources can change.",
      ],
    },
    {
      h: "Other websites",
      p: ["Links to other sites open in a new tab. We do not control those sites and their own terms apply."],
    },
    {
      h: "Responsibility",
      p: [
        "To the extent the law allows, the people who built this prototype are not responsible for losses that come from using it. Nothing here limits any right you have under the law.",
      ],
    },
    {
      h: "Changes",
      p: ["We may change these terms. Because there are no accounts, we cannot tell you directly. The date at the top shows the latest version."],
    },
  ],
};

const termsEs: LegalDoc = {
  title: "Términos de uso",
  lead: "Términos en lenguaje sencillo para usar CoverageKeeper. Los escribieron estudiantes y no los ha revisado un abogado.",
  updated: "Última actualización: {date}",
  contactHeading: "Contacto",
  contactLine: "Preguntas sobre estos términos: {email}",
  operatedBy: "Lo opera {name}.",
  sections: [
    {
      h: "Qué es esto",
      p: [
        "CoverageKeeper es un prototipo para aprender. Es un proyecto de estudiantes. No es un sitio del gobierno y no forma parte del DHS de Pensilvania.",
      ],
    },
    {
      h: "No es asesoría legal",
      p: [
        "CoverageKeeper da información general. No es asesoría legal y no crea una relación con un abogado.",
        "Solo el DHS de Pensilvania decide quién mantiene Medicaid o SNAP. Un resultado aquí compara sus respuestas con reglas escritas. No es una decisión sobre usted.",
      ],
    },
    {
      h: "Sin garantía",
      p: [
        "Las reglas que usamos se muestran con su versión y sus fuentes. Pueden estar incompletas, desactualizadas o ser interpretadas de otra forma por el DHS. Un resultado puede ser incorrecto.",
        "Una IA lee sus documentos cuando el servidor tiene una clave activa. Puede leer mal un número o una fecha. No hemos medido qué tan precisa es, así que revise cada dato que le mostramos.",
        "No prometemos que usted mantendrá, obtendrá o perderá algún beneficio por lo que vea aquí.",
      ],
    },
    {
      h: "Lo que no hace",
      ul: [
        "No envía nada al DHS ni a otra persona.",
        "No presenta apelaciones, no renueva beneficios y no contacta a su trabajador de caso.",
        "No guarda sus documentos, respuestas ni resultados. Vea la página de Privacidad.",
        "Los paquetes en PDF y las cartas son borradores para que usted los lea, los corrija y decida si los comparte.",
      ],
    },
    {
      h: "Lo que le pedimos",
      ul: [
        "Agregue solo documentos que sean suyos o que tenga permiso de usar.",
        "Revise el paquete y cada número antes de dárselo a alguien.",
        "Siga las fechas de sus cartas del DHS. No dependa solo de este sitio para una fecha límite.",
      ],
    },
    {
      h: "Límites",
      ul: [
        "Cubre solo Medicaid y SNAP en Pensilvania.",
        "Está en inglés y español. Parte del texto de las reglas y los nombres de las pruebas siguen en inglés.",
        "Las cifras y reglas vienen de fuentes públicas que enlazamos. Esas fuentes pueden cambiar.",
      ],
    },
    {
      h: "Otros sitios web",
      p: ["Los enlaces a otros sitios se abren en una pestaña nueva. No controlamos esos sitios y se aplican sus propios términos."],
    },
    {
      h: "Responsabilidad",
      p: [
        "En la medida que la ley lo permita, las personas que crearon este prototipo no son responsables de pérdidas por usarlo. Nada aquí limita los derechos que usted tiene según la ley.",
      ],
    },
    {
      h: "Cambios",
      p: ["Podemos cambiar estos términos. Como no hay cuentas, no podemos avisarle directamente. La fecha de arriba muestra la versión más reciente."],
    },
  ],
};

const privacyEn: LegalDoc = {
  title: "Privacy",
  lead: "What CoverageKeeper keeps, what it sends and where. Short answer: the app keeps nothing.",
  updated: "Last updated {date}",
  contactHeading: "Contact",
  contactLine: "Privacy questions: {email}",
  operatedBy: "Run by {name}.",
  sections: [
    {
      h: "The short version",
      ul: [
        "There are no accounts, no cookies, no analytics and no tracking.",
        "The app does not save your documents, answers or results. They stay in the open page and are gone when you reload or close it.",
        "To read documents and ask questions, the page sends them to the CoverageKeeper server. If that server has a live AI key, it passes them on to an AI provider.",
        "Nothing is sent to Pennsylvania DHS.",
      ],
    },
    {
      h: "What stays in your browser",
      ul: [
        "Your answers, the facts we found and your results are held in the page while you use it.",
        "The Was this right? form keeps your vote and note in the page only. It is not sent anywhere.",
        "The calendar file is made in your browser. The copy button uses your clipboard.",
        "Read aloud uses your browser's built-in speech. Some browsers use an online voice service for this. We do not control that.",
        "Your language choice is kept in memory for the visit only. No cookie or storage is used.",
      ],
    },
    {
      h: "What is sent to the CoverageKeeper server",
      ul: [
        "Each photo or PDF you add, so it can be read.",
        "Your chat answers and the facts known so far, so the next question can be chosen.",
        "Your facts, results and the fields read from your documents, to build your result, the explanation, the what if tool, the What to tell DHS script, your PDF packet and any draft letters. If you type a name for the packet, that is sent too.",
        "Questions about the rules, the sources and the public statistics send nothing about you.",
      ],
      p: [
        "The server code has no database and does not write your files, answers or packets to disk. It holds them in memory while it answers the request.",
        "The server logs short technical messages, for example that a model call failed. When our number check blocks a reply, the log records the numbers it blocked.",
      ],
    },
    {
      h: "What an AI provider receives",
      p: [
        "Only when the server has a live key and is not in demo mode. The provider is Anthropic (Claude) or Google (Gemini), whichever the person running the server chose. Their own terms and privacy policies apply to what they receive.",
      ],
      ul: [
        "Reading a document: the photo or PDF and our fixed reading instructions.",
        "The interview: your chat messages, the facts known so far and our fixed instructions.",
        "Not sent to any AI: the rules check, the explanation, the what if tool, the What to tell DHS script, the PDF packet and the letters. Our own code makes them without a model.",
      ],
    },
    {
      h: "Demo mode and sample data",
      p: [
        "In demo mode the server returns made-up sample answers and does not call an AI provider. When the page shows a Demo data badge it is using built-in sample answers because the server was not reachable or the site was built to use samples. The sample people on the home page are fictional.",
      ],
    },
    {
      h: "Warning about the free Gemini tier",
      p: [
        "Google's free Gemini tier may use what it receives to improve Google products, and human reviewers may read it. Our free option is meant for made-up demo documents only.",
        "If you are not sure what a site uses, do not add a real document. Use a sample person, or skip the upload and answer the questions by typing.",
      ],
    },
    {
      h: "Sensitive information",
      p: [
        "Letters, pay stubs and medical notes can show your name, address, income and health. Add only what you need. A cropped photo is fine.",
      ],
    },
    {
      h: "Outside requests",
      p: [
        "The page loads its fonts, images and code from the same site. It loads no ads, trackers or third-party scripts. Links to sources open other websites, and those sites have their own privacy rules.",
      ],
    },
    {
      h: "Your choices",
      p: [
        "Press Start over, or reload the page, to clear everything from the screen. Because the app keeps no copy, we have nothing to delete or send back to you. If an AI provider keeps a copy under its own terms, we cannot remove it.",
      ],
    },
    {
      h: "Changes",
      p: ["If what the app stores or sends changes, this page changes in the same update. The date at the top shows the latest version."],
    },
  ],
};

const privacyEs: LegalDoc = {
  title: "Privacidad",
  lead: "Qué guarda CoverageKeeper, qué envía y adónde. En corto: la aplicación no guarda nada.",
  updated: "Última actualización: {date}",
  contactHeading: "Contacto",
  contactLine: "Preguntas de privacidad: {email}",
  operatedBy: "Lo opera {name}.",
  sections: [
    {
      h: "En resumen",
      ul: [
        "No hay cuentas, ni cookies, ni analítica, ni rastreo.",
        "La aplicación no guarda sus documentos, respuestas ni resultados. Se quedan en la página abierta y desaparecen al recargarla o cerrarla.",
        "Para leer documentos y hacer preguntas, la página los envía al servidor de CoverageKeeper. Si ese servidor tiene una clave de IA activa, los pasa a un proveedor de IA.",
        "No se envía nada al DHS de Pensilvania.",
      ],
    },
    {
      h: "Lo que se queda en su navegador",
      ul: [
        "Sus respuestas, los datos que encontramos y sus resultados se guardan en la página mientras la usa.",
        "El formulario ¿Fue correcto? guarda su voto y su nota solo en la página. No se envía a ningún lado.",
        "El archivo de calendario se crea en su navegador. El botón de copiar usa su portapapeles.",
        "La lectura en voz alta usa la voz integrada de su navegador. Algunos navegadores usan un servicio de voz en línea para esto. No lo controlamos.",
        "Su idioma se guarda en la memoria solo durante la visita. No se usa ninguna cookie ni almacenamiento.",
      ],
    },
    {
      h: "Lo que se envía al servidor de CoverageKeeper",
      ul: [
        "Cada foto o PDF que agrega, para poder leerlo.",
        "Sus respuestas del chat y los datos conocidos hasta ahora, para elegir la siguiente pregunta.",
        "Sus datos, resultados y los campos leídos de sus documentos, para crear su resultado, la explicación, la herramienta de qué pasaría si, el guion Qué decirle al DHS, su paquete en PDF y las cartas borrador. Si escribe un nombre para el paquete, también se envía.",
        "Las consultas sobre las reglas, las fuentes y las estadísticas públicas no envían nada sobre usted.",
      ],
      p: [
        "El código del servidor no tiene base de datos y no escribe sus archivos, respuestas ni paquetes en disco. Los mantiene en memoria mientras responde la solicitud.",
        "El servidor registra mensajes técnicos cortos, por ejemplo que falló una llamada al modelo. Cuando nuestra revisión de números bloquea una respuesta, el registro anota los números que bloqueó.",
      ],
    },
    {
      h: "Lo que recibe un proveedor de IA",
      p: [
        "Solo cuando el servidor tiene una clave activa y no está en modo demo. El proveedor es Anthropic (Claude) o Google (Gemini), el que haya elegido quien opera el servidor. Se aplican sus propios términos y políticas de privacidad a lo que reciben.",
      ],
      ul: [
        "Leer un documento: la foto o el PDF y nuestras instrucciones fijas de lectura.",
        "La entrevista: sus mensajes del chat, los datos conocidos hasta ahora y nuestras instrucciones fijas.",
        "No se envía a ninguna IA: la revisión de reglas, la explicación, la herramienta de qué pasaría si, el guion para el DHS, el paquete en PDF y las cartas. Nuestro propio código los crea sin un modelo.",
      ],
    },
    {
      h: "Modo demo y datos de ejemplo",
      p: [
        "En modo demo el servidor devuelve respuestas de ejemplo inventadas y no llama a un proveedor de IA. Cuando la página muestra la etiqueta Datos de muestra, usa respuestas de ejemplo incluidas porque no pudo conectarse al servidor o el sitio se creó para usar ejemplos. Las personas de ejemplo de la página de inicio son ficticias.",
      ],
    },
    {
      h: "Aviso sobre el nivel gratuito de Gemini",
      p: [
        "El nivel gratuito de Gemini de Google puede usar lo que recibe para mejorar productos de Google, y personas revisoras pueden leerlo. Nuestra opción gratuita es solo para documentos de demostración inventados.",
        "Si no está seguro de lo que usa un sitio, no agregue un documento real. Use una persona de ejemplo, o salte la carga y conteste las preguntas escribiendo.",
      ],
    },
    {
      h: "Información sensible",
      p: [
        "Las cartas, los talones de pago y las notas médicas pueden mostrar su nombre, dirección, ingresos y salud. Agregue solo lo necesario. Una foto recortada está bien.",
      ],
    },
    {
      h: "Solicitudes externas",
      p: [
        "La página carga sus letras, imágenes y código desde el mismo sitio. No carga anuncios, rastreadores ni scripts de terceros. Los enlaces a fuentes abren otros sitios web, que tienen sus propias reglas de privacidad.",
      ],
    },
    {
      h: "Sus opciones",
      p: [
        "Oprima Empezar de nuevo, o recargue la página, para borrar todo de la pantalla. Como la aplicación no guarda copia, no tenemos nada que borrar ni devolverle. Si un proveedor de IA guarda una copia según sus propios términos, no podemos quitarla.",
      ],
    },
    {
      h: "Cambios",
      p: ["Si cambia lo que la aplicación guarda o envía, esta página cambia en la misma actualización. La fecha de arriba muestra la versión más reciente."],
    },
  ],
};

export const LEGAL: Record<"terms" | "privacy", Record<Lang, LegalDoc>> = {
  terms: { en: termsEn, es: termsEs },
  privacy: { en: privacyEn, es: privacyEs },
};
