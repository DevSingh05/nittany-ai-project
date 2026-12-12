// Text of the Terms and Privacy pages. Every statement below was checked against the code on the date
// in LEGAL_UPDATED. If you change what the app stores or sends, change this text in the same pull request,
// and update docs/product/data-map.md (the same facts as a table, with file references).
//
// Where each privacy claim comes from:
//  - No accounts, cookies, storage or tracking: no auth code in backend/app, and no cookie, localStorage,
//    sessionStorage, indexedDB or analytics calls anywhere in frontend/app, components or lib (checked with
//    grep and in a real browser run).
//  - Browser-only features: components/results/ActOnIt.tsx (speechSynthesis, clipboard), lib/ics.ts and
//    lib/ring1-ics.ts (calendar files), components/steps/ResultsStep.tsx (the feedback form only sets local
//    state), lib/lang.ts (language in memory, or ?lang=es in a link).
//  - Requests to our server: lib/api.ts, lib/ring2.ts, lib/ring1-api.ts, lib/policyPack.ts (all through request()
//    in lib/api.ts). Documents and answers travel in the request body (FormData or JSON), never in the address.
//    With NEXT_PUBLIC_USE_MOCKS=true none are made.
//  - Nothing saved on the server: no database or file writes in backend/app. One thing the framework does:
//    Starlette reads an upload into a SpooledTemporaryFile, which moves to a temporary file on disk once the
//    upload passes 1 MB (starlette/formparsers.py, spool_max_size) and is deleted when the request closes.
//    Logging is only in backend/app/ai:
//    short failure messages (ai/llm.py safe_error keeps model output out of them), ai/guard.py log_rejection
//    (the numbers it blocked, and the file name for a document summary) and log_facts (field names and reasons,
//    never values).
//  - Request counting by address: backend/app/api/limits.py. In memory only, and only when a live key is set.
//  - Hosting: .github/workflows/deploy.yml deploys the site and the API to Vercel. Vercel's privacy policy says it
//    collects end users' IP addresses and log files (https://vercel.com/legal/privacy-policy, read Dec 12, 2026).
//  - What reaches the AI provider: backend/app/ai/extract.py (the file), backend/app/ai/interview.py (messages and
//    the facts JSON), backend/app/ai/llm.py (the only place a provider is called). Demo mode returns before any
//    provider call in both files. Rules, explain, what-if, script, packet and drafts make no model calls.
//  - What the providers say they keep (read Dec 12, 2026; the page gives no number of days so it cannot go stale):
//    Anthropic: https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data and
//    https://www.anthropic.com/legal/commercial-terms ("may not train models on Customer Content from Services").
//    Google: https://aistudio.google.com/docs/terms (free: used to improve products, human reviewers may read;
//    paid: not used to improve products, logged "for a limited period of time").
//  - Free Gemini tier: docs/product/model-card.md section 7.
import type { Lang } from "./types";

export const LEGAL_UPDATED = "2026-12-12";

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
  lead: "Plain terms for using CoverageKeeper. Students wrote them. No lawyer has checked them.",
  updated: "Last updated {date}",
  contactHeading: "Contact",
  contactLine: "Questions about these terms: {email}",
  operatedBy: "Run by {name}.",
  sections: [
    {
      h: "What this is",
      p: [
        "CoverageKeeper is a student prototype for learning. It is not a government website. It is not part of Pennsylvania DHS.",
      ],
    },
    {
      h: "Not legal advice",
      p: [
        "This site gives general information. It is not legal advice. Using it does not make anyone your lawyer.",
        "The site gives you a definite answer under the written rules. The answer is based on what you tell us. If one of your answers is wrong, the result can be wrong too.",
        "Pennsylvania DHS makes the final decision on who keeps Medicaid or SNAP. Keep your proof.",
        "If DHS does not agree with you, you can appeal. Legal aid can help you. For Medicaid, call the PHLP Helpline at 1-800-274-3258.",
      ],
    },
    {
      h: "No guarantee",
      p: [
        "We show the rules we use, with their version and sources. They may be incomplete or out of date. DHS may read them another way. A result may be wrong.",
        "When the server uses a live AI model, the AI reads your documents and asks the questions. It can misread a number or a date. We have not measured how often it is right on real documents. Please check every item it shows you.",
        "A set of fixed rules makes the result. The AI does not.",
        "We do not promise that you will keep, get or lose any benefit because of what you see here.",
      ],
    },
    {
      h: "What it does not do",
      ul: [
        "It does not send anything to DHS.",
        "It does not file an appeal for you. It does not renew your benefits. It does not call your caseworker.",
        "Our server does not keep your documents, answers or results. An AI company may get your documents and chat. See the Privacy page.",
        "The PDF packets and letters are drafts. Read them, fix them and decide if you want to share them.",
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
        "It covers two programs in one state: Medicaid and SNAP in Pennsylvania.",
        "It is in English and Spanish. Some rule text and proof names are still in English. No native Spanish speaker has reviewed the Spanish yet.",
        "Numbers and rules come from public sources that we link. Those sources can change.",
      ],
    },
    {
      h: "Other websites",
      p: ["Links to other sites open in a new tab. We do not control those sites. Their own terms apply."],
    },
    {
      h: "Responsibility",
      p: [
        "As far as the law allows, the people who built this prototype are not responsible for losses that come from using it. Nothing here limits any right you have under the law.",
      ],
    },
    {
      h: "Changes",
      p: ["We may change these terms. There are no accounts, so we cannot tell you directly. The date at the top shows the latest version."],
    },
  ],
};

const termsEs: LegalDoc = {
  title: "Términos de uso",
  lead: "Estos son los términos, en palabras simples. Los escribieron estudiantes. Ningún abogado los ha leído.",
  updated: "Última actualización: {date}",
  contactHeading: "Contacto",
  contactLine: "Preguntas sobre estos términos: {email}",
  operatedBy: "Lo opera {name}.",
  sections: [
    {
      h: "Qué es esto",
      p: [
        "CoverageKeeper es un prototipo de estudiantes para aprender. No es un sitio del gobierno. No es parte del DHS de Pensilvania.",
      ],
    },
    {
      h: "No es asesoría legal",
      p: [
        "Este sitio da información general. No es asesoría legal. Usarlo no hace que nadie sea su abogado.",
        "El sitio le da una respuesta clara según las reglas escritas. La respuesta se basa en lo que usted nos dice. Si una de sus respuestas está mal, el resultado también puede estar mal.",
        "El DHS de Pensilvania toma la decisión final sobre quién mantiene Medicaid o SNAP. Guarde sus pruebas.",
        "Si el DHS no está de acuerdo con usted, puede apelar. La ayuda legal puede ayudarle. Para Medicaid, llame a la línea de ayuda de PHLP al 1-800-274-3258.",
      ],
    },
    {
      h: "Sin garantía",
      p: [
        "Mostramos las reglas que usamos, con su versión y sus fuentes. Pueden estar incompletas o no estar al día. El DHS puede leerlas de otra forma. Un resultado puede estar mal.",
        "Cuando el servidor usa un modelo de IA en vivo, la IA lee sus documentos y hace las preguntas. Puede leer mal un número o una fecha. No hemos medido qué tan seguido acierta con documentos reales. Revise cada dato que le muestra.",
        "Un grupo de reglas fijas da el resultado. La IA no lo da.",
        "No prometemos que usted mantendrá, obtendrá o perderá algún beneficio por lo que vea aquí.",
      ],
    },
    {
      h: "Lo que no hace",
      ul: [
        "No envía nada al DHS.",
        "No presenta una apelación por usted. No renueva sus beneficios. No llama a su trabajador social.",
        "Nuestro servidor no guarda sus documentos, respuestas ni resultados. Una empresa de IA puede recibir sus documentos y su chat. Vea la página de Privacidad.",
        "Los paquetes en PDF y las cartas son borradores. Léalos, corríjalos y decida si quiere compartirlos.",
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
        "Cubre dos programas en un estado: Medicaid y SNAP en Pensilvania.",
        "Está en inglés y español. Parte del texto de las reglas y los nombres de las pruebas siguen en inglés. Ningún hablante nativo ha revisado el español todavía.",
        "Las cifras y reglas vienen de fuentes públicas que enlazamos. Esas fuentes pueden cambiar.",
      ],
    },
    {
      h: "Otros sitios web",
      p: ["Los enlaces a otros sitios se abren en una pestaña nueva. No controlamos esos sitios. Se aplican sus propios términos."],
    },
    {
      h: "Responsabilidad",
      p: [
        "Hasta donde la ley lo permita, las personas que crearon este prototipo no son responsables de pérdidas por usarlo. Nada aquí limita los derechos que usted tiene según la ley.",
      ],
    },
    {
      h: "Cambios",
      p: ["Podemos cambiar estos términos. No hay cuentas, así que no podemos avisarle directamente. La fecha de arriba muestra la versión más reciente."],
    },
  ],
};

const privacyEn: LegalDoc = {
  title: "Privacy",
  lead: "What CoverageKeeper collects, where it goes and how long it lasts. Short answer: our server keeps no copy of your documents or answers. When the site uses a live AI model, an AI company gets them and keeps them for a limited time.",
  updated: "Last updated {date}",
  contactHeading: "Contact",
  contactLine: "Privacy questions: {email}",
  operatedBy: "Run by {name}.",
  sections: [
    {
      h: "The short version",
      ul: [
        "There are no accounts, no cookies, no ads and no tracking.",
        "Your documents, answers and results live in the open page. Our server does not save them.",
        "To read a document or ask a question, the page sends it to our server. When the server uses a live AI model, it passes it on to an AI company. That company keeps it for a limited time under its own terms.",
        "In demo mode nothing is sent to any AI company.",
        "Nothing is sent to Pennsylvania DHS. You choose what to share.",
        "This is a student prototype. It is not legal advice.",
        "To delete what is in the page, close the tab. There is nothing on our server to delete.",
      ],
    },
    {
      h: "What we collect",
      p: [
        "Only what you put in the page. That is the photos or PDFs you add, what you type in the chat, your answers, the hours and pay you enter, and a name if you type one for the packet.",
        "We do not ask you to make an account. We do not ask for your email or phone number.",
      ],
    },
    {
      h: "What stays in your browser",
      ul: [
        "Your answers, the facts we found and your results are held in the page while it is open.",
        "The page does not use cookies, local storage or session storage.",
        "The Was this right? form keeps your vote and note in the page only. It is not sent anywhere.",
        "The calendar files are made in your browser. The copy button uses your clipboard.",
        "Read aloud uses the speech built into your browser. Some browsers use an online voice service for this. We do not control that.",
        "Your language choice is kept in memory for the visit. A link can also carry it.",
        "Files you download are saved on your device. That means the PDF packet, the letters and the calendar files. They stay there until you delete them.",
      ],
    },
    {
      h: "What is sent to our server",
      ul: [
        "Each photo or PDF you add, so it can be read.",
        "Your chat answers and the facts known so far, so the next question can be chosen.",
        "Your facts, your results and the items read from your documents. The server uses them to build your result, the explanation, the what if tool, the What to tell DHS script, your PDF packet and any draft letters. If you type a name for the packet, that is sent too.",
        "The hours and pay you enter in the Over time tool, so the server can add them up.",
        "When you look at the rules, the sources or the public numbers, nothing about you is sent.",
      ],
    },
    {
      h: "What our server keeps",
      p: [
        "The server has no database. It does not save your files, answers or packets. It holds them only while it answers the request.",
        "One detail: when an upload is over 1 MB, the server software may put it in a temporary file while it reads it. That file is deleted when the request ends.",
        "The server writes short technical log lines. One example is a note that a model call failed. When our number check blocks some text, the log notes the numbers it blocked. For a document summary it also notes the file name. When the AI suggests a fact and we hold it back, the log notes which kind of fact it was, not its value. The log lines do not hold your documents or your chat.",
        "When a live AI model is on, the server counts requests by internet address (IP address) to stop misuse. It keeps that count in memory, not on disk. The count is lost when the server restarts.",
        "The public site runs on Vercel, a hosting company. Vercel keeps its own log of each request. That log has the time, the address that was asked for and your IP address. We send your documents and answers in the body of a request, not in its address. Vercel's own privacy policy applies to its logs.",
      ],
    },
    {
      h: "What an AI company receives",
      p: [
        "Only when the server uses a live model. The company is Anthropic (Claude) or Google (Gemini). The person who runs the server picks one. The notice on the upload step names the one in use.",
        "Both companies say they keep what they receive for a limited time. Their own terms and privacy policies apply. Anthropic's terms say it may not train its models on this content. Google's terms say the same about its paid plan, but not about its free plan. We cannot delete what an AI company holds.",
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
        "In demo mode the server returns made-up sample answers. It does not call any AI company. A file you add in demo mode still goes to our server. The server checks if it is one of our sample files, and then drops it.",
        "The sample people on the home page are made up. An offline demo build shows a banner on every page. It makes no requests to our server.",
      ],
    },
    {
      h: "Warning about the free Gemini plan",
      p: [
        "Google's free Gemini plan may use what it receives to improve Google products. Human reviewers at Google may read it. A server on the free plan is for made-up demo documents only.",
        "The upload step shows a warning when the server uses Gemini. If you see it, do not add a real document. Use a sample person, or skip the upload and type your answers.",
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
        "The page loads its fonts, images and code from the same site. It loads no ads, trackers or outside scripts. Links to sources open other websites. Those sites have their own privacy rules.",
      ],
    },
    {
      h: "How to delete your information",
      p: [
        "Press Start over, or reload or close the page. That clears everything from the page. Our server keeps no copy, so we have nothing to delete or send back to you.",
        "Delete downloaded files from your device yourself. If an AI company holds a copy for a limited time under its terms, we cannot remove it.",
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
  lead: "Qué recoge CoverageKeeper, adónde va y cuánto dura. En corto: nuestro servidor no guarda copia de sus documentos ni de sus respuestas. Cuando el sitio usa un modelo de IA en vivo, una empresa de IA los recibe y los guarda por un tiempo limitado.",
  updated: "Última actualización: {date}",
  contactHeading: "Contacto",
  contactLine: "Preguntas de privacidad: {email}",
  operatedBy: "Lo opera {name}.",
  sections: [
    {
      h: "En resumen",
      ul: [
        "No hay cuentas, ni cookies, ni anuncios, ni rastreo.",
        "Sus documentos, respuestas y resultados viven en la página abierta. Nuestro servidor no los guarda.",
        "Para leer un documento o hacer una pregunta, la página lo envía a nuestro servidor. Cuando el servidor usa un modelo de IA en vivo, lo pasa a una empresa de IA. Esa empresa lo guarda por un tiempo limitado según sus propios términos.",
        "En modo de demostración no se envía nada a ninguna empresa de IA.",
        "No se envía nada al DHS de Pensilvania. Usted elige qué compartir.",
        "Este es un prototipo de estudiantes. No es asesoría legal.",
        "Para borrar lo que hay en la página, cierre la pestaña. No hay nada que borrar en nuestro servidor.",
      ],
    },
    {
      h: "Qué recogemos",
      p: [
        "Solo lo que usted pone en la página. Son las fotos o los PDF que agrega, lo que escribe en el chat, sus respuestas, las horas y el pago que anota, y un nombre si lo escribe para el paquete.",
        "No le pedimos crear una cuenta. No le pedimos su correo ni su teléfono.",
      ],
    },
    {
      h: "Lo que se queda en su navegador",
      ul: [
        "Sus respuestas, los datos que encontramos y sus resultados se quedan en la página mientras está abierta.",
        "La página no usa cookies ni guarda datos en su navegador.",
        "El formulario ¿Fue correcto? guarda su voto y su nota solo en la página. No se envía a ningún lado.",
        "Los archivos de calendario se crean en su navegador. El botón de copiar usa su portapapeles.",
        "La lectura en voz alta usa la voz que trae su navegador. Algunos navegadores usan un servicio de voz en línea para esto. No lo controlamos.",
        "Su idioma se guarda en la memoria durante la visita. Un enlace también puede llevarlo.",
        "Los archivos que usted baja se guardan en su dispositivo. Son el paquete en PDF, las cartas y los archivos de calendario. Se quedan ahí hasta que usted los borre.",
      ],
    },
    {
      h: "Lo que se envía a nuestro servidor",
      ul: [
        "Cada foto o PDF que agrega, para poder leerlo.",
        "Sus respuestas del chat y los datos conocidos hasta ahora, para elegir la siguiente pregunta.",
        "Sus datos, sus resultados y lo que leímos de sus documentos. El servidor los usa para crear su resultado, la explicación, la herramienta de qué pasaría si, el guion Qué decirle al DHS, su paquete en PDF y las cartas borrador. Si escribe un nombre para el paquete, también se envía.",
        "Las horas y el pago que anota en la herramienta Con el tiempo, para que el servidor los sume.",
        "Cuando usted mira las reglas, las fuentes o las cifras públicas, no se envía nada sobre usted.",
      ],
    },
    {
      h: "Lo que guarda nuestro servidor",
      p: [
        "El servidor no tiene base de datos. No guarda sus archivos, respuestas ni paquetes. Los tiene solo mientras responde.",
        "Un detalle: si un archivo pesa más de 1 MB, el programa del servidor puede ponerlo en un archivo temporal mientras lo lee. Ese archivo se borra cuando termina la solicitud.",
        "El servidor escribe notas técnicas cortas. Un ejemplo es una nota de que falló una llamada al modelo. Cuando nuestra revisión de números bloquea un texto, la nota dice qué números bloqueó. Si es el resumen de un documento, también dice el nombre del archivo. Cuando la IA propone un dato y no lo usamos, la nota dice qué tipo de dato era, no su valor. Las notas no tienen sus documentos ni su chat.",
        "Cuando hay un modelo de IA en vivo, el servidor cuenta las solicitudes por dirección de internet (dirección IP) para frenar el mal uso. Guarda esa cuenta en memoria, no en disco. La cuenta se pierde cuando el servidor se reinicia.",
        "El sitio público está en Vercel, una empresa de alojamiento web. Vercel lleva su propio registro de cada solicitud. Ese registro tiene la hora, la dirección que se pidió y su dirección IP. Enviamos sus documentos y respuestas dentro de la solicitud, no en la dirección. La política de privacidad de Vercel se aplica a sus registros.",
      ],
    },
    {
      h: "Lo que recibe una empresa de IA",
      p: [
        "Solo cuando el servidor usa un modelo en vivo. La empresa es Anthropic (Claude) o Google (Gemini). La elige quien opera el servidor. El aviso del paso de subir documentos dice cuál se usa.",
        "Las dos empresas dicen que guardan lo que reciben por un tiempo limitado. Se aplican sus propios términos y políticas de privacidad. Los términos de Anthropic dicen que no puede entrenar sus modelos con este contenido. Los términos de Google dicen lo mismo de su plan de pago, pero no de su plan gratis. No podemos borrar lo que guarda una empresa de IA.",
      ],
      ul: [
        "Leer un documento: la foto o el PDF y nuestras instrucciones fijas de lectura.",
        "La entrevista: sus mensajes del chat, los datos conocidos hasta ahora y nuestras instrucciones fijas.",
        "No se envía a ninguna IA: la revisión de reglas, la explicación, la herramienta de qué pasaría si, el guion para el DHS, el paquete en PDF y las cartas. Nuestro propio código los crea sin un modelo.",
      ],
    },
    {
      h: "Modo de demostración y datos de ejemplo",
      p: [
        "En modo de demostración el servidor devuelve respuestas de ejemplo inventadas. No llama a ninguna empresa de IA. Un archivo que usted agrega en este modo igual va a nuestro servidor. El servidor mira si es uno de nuestros archivos de ejemplo y luego lo descarta.",
        "Las personas de ejemplo de la página de inicio son inventadas. Una versión de demostración sin conexión muestra un aviso en cada página. No hace solicitudes a nuestro servidor.",
      ],
    },
    {
      h: "Aviso sobre el plan gratis de Gemini",
      p: [
        "El plan gratis de Gemini de Google puede usar lo que recibe para mejorar productos de Google. Personas de Google pueden leerlo. Un servidor en el plan gratis es solo para documentos de ejemplo inventados.",
        "El paso de subir documentos muestra un aviso cuando el servidor usa Gemini. Si lo ve, no agregue un documento real. Use una persona de ejemplo, o salte la carga y escriba sus respuestas.",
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
        "La página carga sus letras, imágenes y código desde el mismo sitio. No carga anuncios, rastreadores ni programas de otros sitios. Los enlaces a fuentes abren otros sitios web. Esos sitios tienen sus propias reglas de privacidad.",
      ],
    },
    {
      h: "Cómo borrar su información",
      p: [
        "Oprima Empezar de nuevo, o recargue o cierre la página. Eso borra todo de la página. Nuestro servidor no guarda copia, así que no tenemos nada que borrar ni devolverle.",
        "Borre usted los archivos que bajó a su dispositivo. Si una empresa de IA guarda una copia por un tiempo limitado según sus términos, no podemos quitarla.",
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
