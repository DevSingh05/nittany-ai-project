// Gets a file ready for upload, in the browser, before anything is sent (issue #83).
//
// Photos: shrunk to about 2000 px on the long side and re-encoded as JPEG. That keeps every
// upload well under the host's 4.5 MB request limit (phone photos are 5 to 12 MB) and drops
// EXIF data such as GPS location, because only the pixels are copied to the new file.
// PDFs: sent as they are, or refused when over the limit.
// HEIC: converted when this browser can decode it (Safari can), otherwise a clear message.
//
// The decisions are pure functions so they can be tested in Node (tests/upload-prep.test.mjs).
// Only `browserCodec` touches the DOM. This file must stay free of imports and of TypeScript
// syntax that needs compiling (enums, parameter properties): Node runs it with types stripped.

/** Long side of an uploaded photo, in pixels. Enough to read small print on a letter. */
export const MAX_SIDE = 2000;
/** Hard cap for any upload. The backend refuses anything over 4.5 MB. */
export const MAX_UPLOAD_BYTES = 4 * 1024 * 1024;
/** What a re-encoded photo should come in under. Most land near 0.5 MB. */
export const TARGET_IMAGE_BYTES = 3 * 1024 * 1024;

export type FileKind = "jpeg" | "png" | "webp" | "gif" | "bmp" | "avif" | "heic" | "pdf" | "unknown";

export type PrepError =
  | "unsupported" // not a photo or a PDF
  | "pdfTooLarge"
  | "heic" // HEIC/HEIF and this browser cannot decode it
  | "unreadable" // a photo type we accept, but it would not decode
  | "tooLarge"; // still over the cap after shrinking

export type PrepStage = "preparing" | "sending";

export type PrepResult =
  | { ok: true; file: File; kind: FileKind; reencoded: boolean }
  | { ok: false; error: PrepError; kind: FileKind };

/** A decoded picture. `close` frees it. */
export interface DecodedImage {
  width: number;
  height: number;
  source: unknown;
  close?: () => void;
}

/** The two browser-only steps, injected so the rest can be tested without a browser. */
export interface ImageCodec {
  /** Decode with EXIF orientation applied. Rejects when the browser cannot read the file. */
  decode(file: Blob): Promise<DecodedImage>;
  /** Draw at the given size on white and return a JPEG, or null if encoding failed. */
  encodeJpeg(image: DecodedImage, width: number, height: number, quality: number): Promise<Blob | null>;
}

const ascii = (bytes: Uint8Array, start: number, end: number) =>
  String.fromCharCode(...Array.from(bytes.subarray(start, end)));

const HEIC_BRANDS = new Set(["heic", "heix", "heim", "heis", "hevc", "hevx", "hevm", "hevs", "mif1", "msf1", "heif"]);
const AVIF_BRANDS = new Set(["avif", "avis"]);

/** File type from its first bytes (16 are enough). The name and the browser's label can lie. */
export function sniffKind(head: Uint8Array): FileKind {
  const b = head;
  if (b.length >= 4 && ascii(b, 0, 4) === "%PDF") return "pdf";
  if (b.length >= 8 && b[0] === 0x89 && ascii(b, 1, 4) === "PNG") return "png";
  if (b.length >= 3 && b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "jpeg";
  if (b.length >= 12 && ascii(b, 0, 4) === "RIFF" && ascii(b, 8, 12) === "WEBP") return "webp";
  if (b.length >= 6 && (ascii(b, 0, 6) === "GIF87a" || ascii(b, 0, 6) === "GIF89a")) return "gif";
  if (b.length >= 2 && ascii(b, 0, 2) === "BM") return "bmp";
  if (b.length >= 12 && ascii(b, 4, 8) === "ftyp") {
    const brand = ascii(b, 8, 12).toLowerCase();
    if (AVIF_BRANDS.has(brand)) return "avif";
    if (HEIC_BRANDS.has(brand)) return "heic";
  }
  return "unknown";
}

/** Fallback when the bytes are not recognized: the browser's MIME type, then the extension. */
export function kindFromLabel(name: string, type: string): FileKind {
  const mime = type.toLowerCase();
  const ext = (name.toLowerCase().match(/\.([a-z0-9]+)$/)?.[1] ?? "") as string;
  if (mime === "image/heic" || mime === "image/heif" || mime === "image/heic-sequence" || mime === "image/heif-sequence")
    return "heic";
  // Some browsers give HEIC an empty or generic type, so the extension counts too.
  if (ext === "heic" || ext === "heif") return "heic";
  return "unknown";
}

/** Width and height that fit inside maxSide, keeping the shape. Never enlarges. */
export function fitWithin(width: number, height: number, maxSide: number = MAX_SIDE): { width: number; height: number } {
  const long = Math.max(width, height);
  if (!(long > 0) || long <= maxSide) return { width: Math.round(width), height: Math.round(height) };
  const scale = maxSide / long;
  return { width: Math.max(1, Math.round(width * scale)), height: Math.max(1, Math.round(height * scale)) };
}

/** The upload name for a re-encoded photo: same base name, .jpg extension. */
export function jpegName(name: string): string {
  const base = name.replace(/\.[^./\\]*$/, "") || "photo";
  return `${base}.jpg`;
}

/** Tried in order until the JPEG is under TARGET_IMAGE_BYTES. */
export const ENCODE_STEPS: readonly { maxSide: number; quality: number }[] = [
  { maxSide: 2000, quality: 0.85 },
  { maxSide: 2000, quality: 0.7 },
  { maxSide: 1600, quality: 0.7 },
  { maxSide: 1200, quality: 0.6 },
];

async function readHead(file: Blob, n = 16): Promise<Uint8Array> {
  return new Uint8Array(await file.slice(0, n).arrayBuffer());
}

/**
 * Check one file and, for a photo, shrink and re-encode it.
 * Never throws: every failure comes back as `{ ok: false, error }` for the UI to show.
 */
export async function prepareUpload(
  file: File,
  codec: ImageCodec = browserCodec,
  onStage?: (stage: PrepStage) => void,
): Promise<PrepResult> {
  onStage?.("preparing");
  let kind: FileKind = "unknown";
  try {
    kind = sniffKind(await readHead(file));
  } catch {
    return { ok: false, error: "unreadable", kind };
  }
  if (kind === "unknown") kind = kindFromLabel(file.name, file.type);

  if (kind === "pdf") {
    if (file.size > MAX_UPLOAD_BYTES) return { ok: false, error: "pdfTooLarge", kind };
    onStage?.("sending");
    return { ok: true, file, kind, reencoded: false };
  }
  // Bytes we don't recognize are only tried as a picture when the browser calls them one.
  if (kind === "unknown" && !file.type.toLowerCase().startsWith("image/")) {
    return { ok: false, error: "unsupported", kind };
  }

  let image: DecodedImage;
  try {
    image = await codec.decode(file);
  } catch {
    return { ok: false, error: kind === "heic" ? "heic" : kind === "unknown" ? "unsupported" : "unreadable", kind };
  }
  try {
    if (!(image.width > 0 && image.height > 0)) return { ok: false, error: "unreadable", kind };
    let best: Blob | null = null;
    for (const step of ENCODE_STEPS) {
      const size = fitWithin(image.width, image.height, step.maxSide);
      const blob = await codec.encodeJpeg(image, size.width, size.height, step.quality);
      if (!blob || blob.size === 0) continue;
      if (!best || blob.size < best.size) best = blob;
      if (blob.size <= TARGET_IMAGE_BYTES) break;
    }
    if (!best) return { ok: false, error: "unreadable", kind };
    if (best.size > MAX_UPLOAD_BYTES) return { ok: false, error: "tooLarge", kind };
    const out = new File([best], jpegName(file.name), { type: "image/jpeg", lastModified: file.lastModified });
    onStage?.("sending");
    return { ok: true, file: out, kind, reencoded: true };
  } catch {
    return { ok: false, error: "unreadable", kind };
  } finally {
    image.close?.();
  }
}

// ---------- browser only ----------

function decodeWithImg(file: Blob): Promise<DecodedImage> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () =>
      resolve({
        width: img.naturalWidth,
        height: img.naturalHeight,
        source: img,
        close: () => URL.revokeObjectURL(url),
      });
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("image did not decode"));
    };
    img.src = url;
  });
}

export const browserCodec: ImageCodec = {
  async decode(file) {
    if (typeof createImageBitmap === "function") {
      try {
        // "from-image" turns the pixels the way the camera's EXIF orientation says, so the
        // photo stays upright after the EXIF data is gone.
        const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
        return { width: bmp.width, height: bmp.height, source: bmp, close: () => bmp.close() };
      } catch {
        // Some browsers decode a format in <img> but not in createImageBitmap. Try that next.
      }
    }
    return decodeWithImg(file);
  },
  encodeJpeg(image, width, height, quality) {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) return Promise.resolve(null);
    // JPEG has no transparency. Without this a see-through PNG would turn black.
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, width, height);
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(image.source as CanvasImageSource, 0, 0, width, height);
    // A browser that cannot write JPEG hands back a PNG instead. Treat that as a failure.
    return new Promise((resolve) =>
      canvas.toBlob((blob) => resolve(blob && blob.type === "image/jpeg" ? blob : null), "image/jpeg", quality),
    );
  },
};
