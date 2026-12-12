# Data map

What CoverageKeeper handles, where each piece goes, who can see it and how long it lasts. Checked against the code on Dec 12, 2026 (issue #86). The Privacy and Terms pages (`frontend/lib/legal.ts`) say the same things in plain words. If you change what the app stores or sends, change this page and that file in the same pull request.

**In one line:** our server keeps no copy of a person's documents or answers. In live mode an AI company receives the documents and the chat and keeps them for a limited time. In demo mode nothing reaches an AI company. Nothing is ever sent to DHS.

## What each piece of data does

| Data | Where it goes | Who can see it | How long it lasts | Where in the code |
|---|---|---|---|---|
| **Photo or PDF of a document** | Browser memory, then our server (`POST /api/documents/extract`). In live mode the server sends the file to the AI company. In demo mode it only compares the file's SHA-256 with our sample files. | The person. Our server process, for one request. In live mode, the AI company. | Browser: until Start over, reload or closing the tab. Server: one request. An upload over 1 MB may sit in a temporary file while it is read (see below). AI company: a limited time under its terms (below). | `frontend/lib/api.ts` `extractDocument`, `frontend/lib/upload-prep.ts`, `backend/app/ai/extract.py` `extract_bytes`, `backend/app/demo/personas.py` `canned_extract` |
| **What was read from a document** (type, fields, summary, quotes, file name) | Returned to the browser. Sent back to the server with later requests (interview, packet, drafts, bundle). Not sent to the AI company again: the interview uses it only to check numbers. | The person. Our server process, per request. | Browser: until the tab closes. Server: one request. | `backend/app/schemas.py` `ExtractedDocument`, `backend/app/ai/interview.py` `claude_turn` (documents go to `grounding`, not to `llm.structured`) |
| **Chat messages and answers** | Browser memory, then our server (`POST /api/interview`). In live mode the server sends the messages and the facts so far to the AI company. In demo mode a script answers. | The person. Our server process, per request. In live mode, the AI company. | Same as a document. | `frontend/lib/api.ts` `interview`, `backend/app/ai/interview.py` `_draft`, `claude_turn` |
| **Facts** (age, county, hours, income, yes or no answers, dates) | Browser memory. Sent to the server for the rules check, the explanation, the what if tool, the script, the packet and the drafts. In live mode also to the AI company with each interview turn. | The person. Our server process, per request. In live mode, the AI company (interview only). | Browser: until the tab closes. Server: one request. | `backend/app/api/coverage.py` (`/evaluate`, `/explain`, `/whatif`, `/script`, `/packet`), `backend/app/api/ring2.py` |
| **Results** (status per program, rule results) | Made on the server by the rules engine, returned to the browser, sent back for the script, packet and drafts. Never sent to an AI company. | The person. Our server process, per request. | Browser: until the tab closes. Server: one request. | `backend/app/rules/engine.py` `evaluate` |
| **Name typed for the packet** | Sent with the packet and draft requests. Printed in the PDF. | The person. Our server process, per request. | Server: one request. In the PDF: until the person deletes the file. | `backend/app/schemas.py` `PacketRequest.name`, `backend/app/services/ring2.py` `Ring2Request.name` |
| **Hours and pay entered in Over time** | Sent to the server to be added up (`POST /api/rollup`). No model. | The person. Our server process, per request. | Browser: until the tab closes. Server: one request. | `frontend/lib/ring1-api.ts`, `backend/app/services/rollup.py` |
| **PDF packet, letters, bundle** | Built on the server from the request, returned to the browser, saved by the browser as a download. The packet shows only the document fields the rules can use. | The person, and whoever they give it to. | On the person's device until they delete it. Not kept on the server. | `backend/app/services/packet.py` (`KEEP_FIELDS`), `backend/app/services/ring2.py` |
| **Calendar files** | Built in the browser and saved as a download. Nothing is sent. | The person. | On the person's device until they delete it. | `frontend/lib/ics.ts`, `frontend/lib/ring1-ics.ts` |
| **"Was this right?" vote and note** | Stays in page state. Not sent anywhere. | The person. | Until the tab closes. | `frontend/components/steps/ResultsStep.tsx` `Feedback` |
| **Language choice** | Page memory. A link can carry `?lang=es`. | The person. The host sees the address of the page. | The visit. | `frontend/lib/lang.ts` |
| **Partner site name on an intake link** (`?site=`) | Read from the address and shown as text. Not sent to our API. | The person. The host sees the address of the page. | The visit. | `frontend/lib/intake.ts` |
| **Read aloud text** | The browser's own speech (`speechSynthesis`). Some browsers use an online voice service. | The browser maker, if it uses an online voice. | Not known to us. | `frontend/components/results/ActOnIt.tsx` |
| **IP address, for the rate limit** | Our server process memory, only when a live key is set (off in demo mode). | Our server process. | In memory until the server process restarts or the table is pruned. Never on disk. | `backend/app/api/limits.py` |
| **Server log lines** | The server's log output. Short messages: a model call failed, or the model's output could not be used (field names and error kinds only). When the number check blocks text: the numbers it blocked, and the file name for a document summary. When a proposed fact is held: the field name and reason, not the value. | Whoever can read the host's logs for the project (the team). | As long as the host keeps logs. | `backend/app/ai/llm.py` `safe_error`, `backend/app/ai/extract.py`, `backend/app/ai/interview.py`, `backend/app/ai/guard.py` `log_rejection`, `log_facts` |
| **Request logs at the host** | Vercel hosts the site and the API. It logs each request: time, address asked for, IP address. Documents and answers travel in the request body, not in the address. | Vercel, and the team through the Vercel dashboard. | Set by Vercel. Its privacy policy gives no number. | `.github/workflows/deploy.yml`, `frontend/lib/api.ts` (`postJson`, `FormData`) |
| **Public data** (rules, policy pack, sources, Census numbers) | Fetched with GET requests that carry nothing about the person. | Anyone. | Not personal data. | `/api/policy-pack`, `/api/insights`, `/api/personas` |

## What is not there

- **No accounts and no database.** There is no sign-in code and no database or file write anywhere in `backend/app`.
- **One temporary file, made by the web framework.** Starlette reads an upload into a `SpooledTemporaryFile`. Up to 1 MB it stays in memory. Past 1 MB it moves to a temporary file on disk, which is deleted when the request closes (`starlette/formparsers.py`, `spool_max_size`). Our code then holds the bytes in memory (`backend/app/ai/extract.py` `extract_document`).
- **No cookies, local storage, session storage or IndexedDB.** None is used in `frontend/app`, `frontend/components` or `frontend/lib`.
- **No analytics, ads or outside scripts.** Fonts are downloaded at build time and served from the same site (`next/font` in `frontend/app/layout.tsx`). A browser run on Dec 12, 2026 showed requests only to the site itself and to our API.
- **Nothing goes to DHS.** No code path sends anything to DHS or COMPASS. The person downloads the packet and decides what to do with it.

## What the AI companies say they keep

Read on Dec 12, 2026. The app does not print a number of days, because the companies can change it. It says "for a limited time under its terms" and links the page.

| Company | When it is used | What its terms say | Source |
|---|---|---|---|
| Anthropic (Claude) | `LLM_PROVIDER=anthropic`, or `auto` with `ANTHROPIC_API_KEY` set | Inputs and outputs are deleted within 30 days, with listed exceptions (for example policy enforcement and legal duties). "Anthropic may not train models on Customer Content from Services." | [How long do you store my organization's data?](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data), [Commercial Terms](https://www.anthropic.com/legal/commercial-terms) |
| Google (Gemini), paid plan | `LLM_PROVIDER=gemini` with a billed project | Prompts and responses are not used to improve products. They are logged "for a limited period of time" to detect abuse. No number is given. | [Gemini API Additional Terms](https://aistudio.google.com/docs/terms) |
| Google (Gemini), free plan | `LLM_PROVIDER=gemini` with a free key | Google uses what it receives to improve its products, and human reviewers may read it. Google says not to send personal information. **Synthetic demo documents only.** | Same page |

The server cannot tell a free Gemini key from a paid one. So the upload notice shows the free plan warning on every Gemini server (`frontend/lib/upload-notice.ts`).

## How the page knows what to say

`GET /health` (`backend/app/main.py`) returns `provider` and `demo_mode`. The upload step reads it and picks the notice (`frontend/lib/upload-notice.ts`, tested in `frontend/lib/upload-notice.test.ts`):

| Server setup | Notice |
|---|---|
| Demo mode | Files go to our server. They are not sent to any AI company. |
| Live, Anthropic | Names Anthropic, says it keeps files for a limited time under its terms, links its page. |
| Live, Gemini | Names Google, the same sentence, plus the free plan warning. |
| `/health` not answered yet, or failed | Says the server may send files to an AI company (Anthropic or Google). Names no single one. |
| Offline demo build | Files stay on the device. Nothing is sent. |

## How to delete

- **In the page:** press Start over, reload, or close the tab (`frontend/components/CoverageApp.tsx` `resetSession`).
- **On our server:** nothing to delete.
- **Downloads:** the person deletes the files from their device.
- **At an AI company:** we cannot delete what it holds. It is removed under the company's own terms.

## Known gaps

- We have not measured how long Vercel keeps request logs. Its privacy policy says only "the minimum necessary period".
- With a live key, the rate limit keeps IP addresses in process memory until the instance restarts. They are not removed after the one-minute window ends unless the table passes 10,000 addresses.
- A real pilot needs a paid model account, ideally with a zero-retention agreement, and a review of this page by someone who is not on the team.
