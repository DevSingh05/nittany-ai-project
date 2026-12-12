// Tests for lib/upload-prep.ts (issue #83). Run with `pnpm test`.
// Node runs the TypeScript file directly (type stripping), so there is no test framework to install.

import assert from "node:assert/strict";
import { test } from "node:test";
import {
  ENCODE_STEPS,
  MAX_SIDE,
  MAX_UPLOAD_BYTES,
  TARGET_IMAGE_BYTES,
  fitWithin,
  jpegName,
  kindFromLabel,
  prepareUpload,
  sniffKind,
} from "../lib/upload-prep.ts";

const bytes = (...parts) =>
  Uint8Array.from(parts.flatMap((p) => (typeof p === "string" ? [...p].map((c) => c.charCodeAt(0)) : p)));

const HEAD = {
  pdf: bytes("%PDF-1.7\n", [0, 0, 0, 0, 0, 0, 0]),
  png: bytes([0x89], "PNG\r\n", [0x1a, 0x0a, 0, 0, 0, 13], "IHDR"),
  jpeg: bytes([0xff, 0xd8, 0xff, 0xe1, 0, 0x10], "Exif", [0, 0, 0, 0, 0, 0]),
  webp: bytes("RIFF", [1, 2, 3, 4], "WEBPVP8 "),
  gif: bytes("GIF89a", [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
  bmp: bytes("BM", [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
  heic: bytes([0, 0, 0, 0x18], "ftypheic", [0, 0, 0, 0]),
  heif: bytes([0, 0, 0, 0x18], "ftypmif1", [0, 0, 0, 0]),
  avif: bytes([0, 0, 0, 0x1c], "ftypavif", [0, 0, 0, 0]),
  text: bytes("hello, this is text"),
  mp4: bytes([0, 0, 0, 0x18], "ftypisom", [0, 0, 0, 0]),
};

function fileOf(head, name, type, size = head.length) {
  const body = new Uint8Array(Math.max(size, head.length));
  body.set(head);
  return new File([body], name, { type });
}

/** A fake codec: records calls, "encodes" to a blob whose size the test picks. */
function fakeCodec({ width = 4032, height = 3024, decodeFails = false, sizeFor = () => 500_000, type = "image/jpeg" } = {}) {
  const calls = { decode: 0, encode: [], closed: 0 };
  return {
    calls,
    async decode() {
      calls.decode++;
      if (decodeFails) throw new Error("cannot decode");
      return { width, height, source: {}, close: () => calls.closed++ };
    },
    async encodeJpeg(_image, w, h, quality) {
      calls.encode.push({ w, h, quality });
      const size = sizeFor({ w, h, quality });
      return size === null ? null : new Blob([new Uint8Array(size)], { type });
    },
  };
}

// ---------- pure helpers ----------

test("sniffKind reads the type from the first bytes", () => {
  for (const kind of ["pdf", "png", "jpeg", "webp", "gif", "bmp", "avif"]) assert.equal(sniffKind(HEAD[kind]), kind);
  assert.equal(sniffKind(HEAD.heic), "heic");
  assert.equal(sniffKind(HEAD.heif), "heic");
  assert.equal(sniffKind(HEAD.text), "unknown");
  assert.equal(sniffKind(HEAD.mp4), "unknown");
  assert.equal(sniffKind(new Uint8Array(0)), "unknown");
  assert.equal(sniffKind(bytes([0xff])), "unknown");
});

test("kindFromLabel only rescues HEIC, by MIME type or extension", () => {
  assert.equal(kindFromLabel("IMG_1.HEIC", ""), "heic");
  assert.equal(kindFromLabel("IMG_1.heif", "application/octet-stream"), "heic");
  assert.equal(kindFromLabel("photo", "image/heic"), "heic");
  assert.equal(kindFromLabel("photo.png", "image/png"), "unknown");
  assert.equal(kindFromLabel("notes.txt", "text/plain"), "unknown");
});

test("fitWithin shrinks the long side to the limit and keeps the shape", () => {
  assert.deepEqual(fitWithin(4032, 3024), { width: 2000, height: 1500 });
  assert.deepEqual(fitWithin(3024, 4032), { width: 1500, height: 2000 });
  assert.deepEqual(fitWithin(8000, 10), { width: 2000, height: 3 });
  assert.deepEqual(fitWithin(8000, 1), { width: 2000, height: 1 }); // never 0
  assert.deepEqual(fitWithin(4032, 3024, 1200), { width: 1200, height: 900 });
});

test("fitWithin never enlarges a small picture", () => {
  assert.deepEqual(fitWithin(800, 600), { width: 800, height: 600 });
  assert.deepEqual(fitWithin(2000, 2000), { width: 2000, height: 2000 });
  assert.deepEqual(fitWithin(1, 1), { width: 1, height: 1 });
});

test("jpegName swaps the extension", () => {
  assert.equal(jpegName("IMG_0042.HEIC"), "IMG_0042.jpg");
  assert.equal(jpegName("my.pay.stub.png"), "my.pay.stub.jpg");
  assert.equal(jpegName("scan"), "scan.jpg");
  assert.equal(jpegName(".png"), "photo.jpg");
});

test("limits: photos aim well under the cap, and the cap is under the host's 4.5 MB", () => {
  assert.equal(MAX_SIDE, 2000);
  assert.ok(TARGET_IMAGE_BYTES < MAX_UPLOAD_BYTES);
  assert.ok(MAX_UPLOAD_BYTES <= 4 * 1024 * 1024);
  assert.ok(ENCODE_STEPS.every((s) => s.maxSide <= MAX_SIDE && s.quality > 0 && s.quality <= 1));
});

// ---------- prepareUpload ----------

test("a big phone photo is shrunk to 2000 px and re-encoded as JPEG", async () => {
  const codec = fakeCodec();
  const stages = [];
  const res = await prepareUpload(fileOf(HEAD.jpeg, "IMG_1.jpeg", "image/jpeg", 9_000_000), codec, (s) => stages.push(s));
  assert.equal(res.ok, true);
  assert.equal(res.reencoded, true);
  assert.equal(res.file.type, "image/jpeg");
  assert.equal(res.file.name, "IMG_1.jpg");
  assert.equal(res.file.size, 500_000);
  assert.deepEqual(codec.calls.encode, [{ w: 2000, h: 1500, quality: 0.85 }]);
  assert.equal(codec.calls.closed, 1);
  assert.deepEqual(stages, ["preparing", "sending"]);
});

test("every photo is re-encoded, even a small one, so EXIF never leaves the device", async () => {
  const codec = fakeCodec({ width: 640, height: 480, sizeFor: () => 40_000 });
  const original = fileOf(HEAD.jpeg, "small.jpg", "image/jpeg", 60_000);
  const res = await prepareUpload(original, codec);
  assert.equal(res.ok, true);
  assert.notEqual(res.file, original);
  assert.deepEqual(codec.calls.encode, [{ w: 640, h: 480, quality: 0.85 }]);
  // the bytes sent are the codec's output, not the original (which starts with an Exif header)
  const sent = new Uint8Array(await res.file.arrayBuffer());
  assert.ok(sent.every((b) => b === 0));
});

test("PNG, WEBP, GIF, BMP and AVIF all go out as JPEG", async () => {
  for (const kind of ["png", "webp", "gif", "bmp", "avif"]) {
    const res = await prepareUpload(fileOf(HEAD[kind], `pic.${kind}`, `image/${kind}`), fakeCodec());
    assert.equal(res.ok, true, kind);
    assert.equal(res.kind, kind);
    assert.equal(res.file.name, "pic.jpg");
    assert.equal(res.file.type, "image/jpeg");
  }
});

test("a photo that stays too big is retried smaller, then refused if nothing fits", async () => {
  const shrinking = fakeCodec({ sizeFor: ({ w }) => (w >= 2000 ? 3_500_000 : 900_000) });
  const res = await prepareUpload(fileOf(HEAD.jpeg, "a.jpg", "image/jpeg"), shrinking);
  assert.equal(res.ok, true);
  assert.equal(res.file.size, 900_000);
  assert.deepEqual(
    shrinking.calls.encode.map((c) => c.w),
    [2000, 2000, 1600],
  );

  const hopeless = fakeCodec({ sizeFor: () => MAX_UPLOAD_BYTES + 1 });
  const bad = await prepareUpload(fileOf(HEAD.jpeg, "a.jpg", "image/jpeg"), hopeless);
  assert.deepEqual(bad, { ok: false, error: "tooLarge", kind: "jpeg" });
  assert.equal(hopeless.calls.encode.length, ENCODE_STEPS.length);
  assert.equal(hopeless.calls.closed, 1);
});

test("between the target and the cap, the smallest attempt is still sent", async () => {
  const sizes = [3_900_000, 3_700_000, 3_600_000, 3_800_000];
  let i = 0;
  const res = await prepareUpload(fileOf(HEAD.jpeg, "a.jpg", "image/jpeg"), fakeCodec({ sizeFor: () => sizes[i++] }));
  assert.equal(res.ok, true);
  assert.equal(res.file.size, 3_600_000);
});

test("a PDF under the limit is sent untouched and never decoded", async () => {
  const codec = fakeCodec();
  const pdf = fileOf(HEAD.pdf, "letter.pdf", "application/pdf", 1_000_000);
  const res = await prepareUpload(pdf, codec);
  assert.equal(res.ok, true);
  assert.equal(res.file, pdf);
  assert.equal(res.reencoded, false);
  assert.equal(codec.calls.decode, 0);
});

test("a PDF at the limit passes; one byte over is refused", async () => {
  const at = await prepareUpload(fileOf(HEAD.pdf, "a.pdf", "application/pdf", MAX_UPLOAD_BYTES), fakeCodec());
  assert.equal(at.ok, true);
  const over = await prepareUpload(fileOf(HEAD.pdf, "a.pdf", "application/pdf", MAX_UPLOAD_BYTES + 1), fakeCodec());
  assert.deepEqual(over, { ok: false, error: "pdfTooLarge", kind: "pdf" });
});

test("a PDF is recognized by its bytes even with a wrong name and type", async () => {
  const res = await prepareUpload(fileOf(HEAD.pdf, "scan.png", "image/png"), fakeCodec({ decodeFails: true }));
  assert.equal(res.ok, true);
  assert.equal(res.kind, "pdf");
});

test("HEIC is converted when the browser can decode it", async () => {
  const codec = fakeCodec();
  const res = await prepareUpload(fileOf(HEAD.heic, "IMG_7.HEIC", "image/heic", 3_000_000), codec);
  assert.equal(res.ok, true);
  assert.equal(res.kind, "heic");
  assert.equal(res.file.name, "IMG_7.jpg");
  assert.equal(res.file.type, "image/jpeg");
});

test("HEIC the browser cannot decode gets the HEIC message, however it is labeled", async () => {
  const cases = [
    fileOf(HEAD.heic, "IMG_7.HEIC", "image/heic"),
    fileOf(HEAD.heif, "IMG_7.heif", ""), // no MIME type: some browsers leave it empty
    fileOf(HEAD.heic, "renamed.jpg", "image/jpeg"), // HEIC bytes under a JPEG name
    fileOf(HEAD.text, "IMG_8.heic", ""), // unknown bytes, HEIC by extension only
  ];
  for (const f of cases) {
    const res = await prepareUpload(f, fakeCodec({ decodeFails: true }));
    assert.deepEqual(res, { ok: false, error: "heic", kind: "heic" }, f.name);
  }
});

test("files that are not photos or PDFs are refused without trying to decode them", async () => {
  for (const [head, name, type] of [
    [HEAD.text, "notes.txt", "text/plain"],
    [HEAD.text, "letter.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"],
    [HEAD.mp4, "clip.mp4", "video/mp4"],
    [new Uint8Array(0), "empty", ""],
  ]) {
    const codec = fakeCodec();
    const res = await prepareUpload(fileOf(head, name, type), codec);
    assert.deepEqual(res, { ok: false, error: "unsupported", kind: "unknown" }, name);
    assert.equal(codec.calls.decode, 0);
  }
});

test("an image type we don't know is tried, and refused as unsupported if it won't decode", async () => {
  const tiff = fileOf(bytes("II*", [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]), "scan.tiff", "image/tiff");
  assert.deepEqual(await prepareUpload(tiff, fakeCodec({ decodeFails: true })), {
    ok: false,
    error: "unsupported",
    kind: "unknown",
  });
  const ok = await prepareUpload(tiff, fakeCodec());
  assert.equal(ok.ok, true);
  assert.equal(ok.file.name, "scan.jpg");
});

test("a damaged photo is reported as unreadable, not sent", async () => {
  const jpg = fileOf(HEAD.jpeg, "broken.jpg", "image/jpeg");
  assert.deepEqual(await prepareUpload(jpg, fakeCodec({ decodeFails: true })), {
    ok: false,
    error: "unreadable",
    kind: "jpeg",
  });
  assert.equal((await prepareUpload(jpg, fakeCodec({ sizeFor: () => null }))).error, "unreadable");
  assert.equal((await prepareUpload(jpg, fakeCodec({ sizeFor: () => 0 }))).error, "unreadable");
  assert.equal((await prepareUpload(jpg, fakeCodec({ width: 0, height: 0 }))).error, "unreadable");
});

test("prepareUpload never throws, even when the codec does", async () => {
  const codec = fakeCodec();
  codec.encodeJpeg = async () => {
    throw new Error("canvas exploded");
  };
  const res = await prepareUpload(fileOf(HEAD.png, "a.png", "image/png"), codec);
  assert.deepEqual(res, { ok: false, error: "unreadable", kind: "png" });
  assert.equal(codec.calls.closed, 1);
});
