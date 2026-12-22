// Reads a tube label from a photo, on the device. The photo never leaves the browser.
// Tesseract finds the text; our Python (label_photo.py) then tidies it. The person has
// the last word: the photo stays on screen beside a label box they can edit.
import { worker } from "./app.js";

const CDN = "https://cdn.jsdelivr.net/npm/";
const MAX_SIDE = 1800; // phone photos are far bigger than text reading needs
// Tesseract scores each read from 0 to 100. In our test photos printed labels scored
// over 80, and handwriting it got wrong scored under 60. Below this we leave the label box alone.
const MIN_CONFIDENCE = 60;
const HOW_TO_FIX = "Turn it so the text is upright, then drag a box around just the label. Handwriting often has to be typed in.";

const $ = (id) => document.getElementById(id);
const canvas = $("canvas"), ctx = canvas.getContext("2d");
let photo = null;   // the picture itself, on its own canvas, the right way up
let box = null;     // the part to read, in photo pixels; null means all of it
let current = 0;    // goes up with each read, so a slow old answer can't replace a new one
let filled = "";    // the last label we typed in, so we never overwrite the person's own text
let reader = null;

function say(text) { $("photoStatus").textContent = text; }

function newCanvas(width, height) {
  return Object.assign(document.createElement("canvas"), { width, height });
}

// Load Tesseract the first time it's needed. If that fails, the next try starts over.
function getReader() {
  reader ??= (async () => {
    const { default: Tesseract } = await import(`${CDN}tesseract.js@7.0.0/dist/tesseract.esm.min.js`);
    const r = await Tesseract.createWorker("eng", 1, {
      workerPath: `${CDN}tesseract.js@7.0.0/dist/worker.min.js`,
      corePath: `${CDN}tesseract.js-core@7.0.0`,
      langPath: `${CDN}@tesseract.js-data/eng@1.0.0/4.0.0_best_int`,
    });
    // Mode 3 finds the text blocks itself. It beat modes 6 and 11 on tilted test labels.
    await r.setParameters({ tessedit_pageseg_mode: "3" });
    return r;
  })();
  reader.catch(() => { reader = null; });
  return reader;
}

function draw() {
  canvas.width = photo.width;
  canvas.height = photo.height;
  ctx.drawImage(photo, 0, 0);
  if (!box) return;
  ctx.fillStyle = "rgb(20 8 45 / .55)"; // dim everything outside the box
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(photo, box.x, box.y, box.w, box.h, box.x, box.y, box.w, box.h);
  ctx.strokeStyle = "#ff7eb0";
  ctx.lineWidth = Math.max(3, canvas.width / 200);
  ctx.strokeRect(box.x, box.y, box.w, box.h);
}

// Cut out the chosen part, and enlarge it if the letters would be tiny.
function cutOut() {
  const b = box ?? { x: 0, y: 0, w: photo.width, h: photo.height };
  const scale = Math.min(3, Math.max(1, 1400 / Math.max(b.w, b.h)));
  const cut = newCanvas(Math.round(b.w * scale), Math.round(b.h * scale));
  cut.getContext("2d").drawImage(photo, b.x, b.y, b.w, b.h, 0, 0, cut.width, cut.height);
  return cut;
}

async function readLabel() {
  const mine = ++current;
  say("Reading the label…");
  try {
    const r = await getReader();
    if (mine !== current) return;
    const { data } = await r.recognize(cutOut(), { rotateAuto: true }); // straightens a tilted label
    if (mine !== current) return;
    if (!data.text.trim() || data.confidence < MIN_CONFIDENCE) {
      forget();
      say(`Couldn't read this clearly. ${HOW_TO_FIX}`);
      return;
    }
    worker.postMessage({ photo: mine, photoText: data.text });
  } catch {
    if (mine === current) say("Couldn't load the text reader. Check your connection, or type the label in.");
  }
}

worker.addEventListener("message", ({ data }) => {
  if (data.photo === undefined || data.photo !== current) return;
  const input = $("label");
  if (!data.label) {
    forget();
    say(`Couldn't read this clearly. ${HOW_TO_FIX}`);
    return;
  }
  if (input.value.trim() && input.value !== filled) {
    say(`The photo seems to say: ${data.label}. Your typed label was kept.`);
    return;
  }
  input.value = filled = data.label;
  input.dispatchEvent(new Event("input")); // hides any result from the old label
  const fixed = data.fixes.length ? ` Fixed: ${data.fixes.join(", ")}.` : "";
  const crop = box ? "" : " Extra words? Drag a box around just the label.";
  say(`Check the label above against your photo, and correct any mistakes.${fixed}${crop}`);
});

// Take back a label we filled in, so it can't be mistaken for the next tube's.
// Anything the person typed or corrected stays.
function forget() {
  const input = $("label");
  if (filled && input.value === filled) {
    input.value = "";
    input.dispatchEvent(new Event("input"));
  }
  filled = "";
}

async function open(file) {
  if (!file) return;
  const mine = ++current;
  forget();
  $("photo").hidden = false;
  say("Opening the photo…");
  try {
    const image = await createImageBitmap(file); // also turns it the way the phone was held
    if (mine !== current) return;
    const scale = Math.min(1, MAX_SIDE / Math.max(image.width, image.height));
    photo = newCanvas(Math.round(image.width * scale), Math.round(image.height * scale));
    photo.getContext("2d").drawImage(image, 0, 0, photo.width, photo.height);
    image.close();
    box = null;
    draw();
    readLabel();
  } catch {
    if (mine === current) { remove(); $("photo").hidden = false; say("Couldn't open that photo. Try a JPEG or PNG."); }
  }
}

function rotate() {
  if (!photo) return;
  const turned = newCanvas(photo.height, photo.width);
  const t = turned.getContext("2d");
  t.translate(turned.width, 0);
  t.rotate(Math.PI / 2);
  t.drawImage(photo, 0, 0);
  if (box) box = { x: photo.height - box.y - box.h, y: box.x, w: box.h, h: box.w };
  photo = turned;
  draw();
  readLabel();
}

function remove() {
  current++;
  forget();
  photo = box = null;
  canvas.width = canvas.height = 0;
  $("photo").hidden = true;
}

// Drag on the photo to choose which part to read. A tap goes back to the whole photo.
let from = null;
function point(e) {
  const r = canvas.getBoundingClientRect();
  const keep = (v, max) => Math.min(max, Math.max(0, v));
  return {
    x: keep(((e.clientX - r.left) / r.width) * canvas.width, canvas.width),
    y: keep(((e.clientY - r.top) / r.height) * canvas.height, canvas.height),
  };
}
canvas.addEventListener("pointerdown", (e) => {
  if (!photo || !e.isPrimary) return;
  from = point(e);
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener("pointermove", (e) => {
  if (!from || !e.isPrimary) return;
  const to = point(e);
  box = { x: Math.min(from.x, to.x), y: Math.min(from.y, to.y), w: Math.abs(to.x - from.x), h: Math.abs(to.y - from.y) };
  draw();
});
canvas.addEventListener("pointerup", (e) => {
  if (!from || !e.isPrimary) return;
  from = null;
  if (!box || box.w < 25 || box.h < 15) box = null;
  draw();
  readLabel();
});
canvas.addEventListener("pointercancel", () => { from = null; if (photo) draw(); });

for (const id of ["camera", "picture"]) {
  $(id).addEventListener("change", (e) => {
    open(e.target.files[0]);
    e.target.value = ""; // so taking the same photo again still counts as a change
  });
}
$("rotate").addEventListener("click", rotate);
$("removePhoto").addEventListener("click", remove);
