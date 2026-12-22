// The page: collects a genome and a label, hands them to worker.js, shows the answer.
const $ = (id) => document.getElementById(id);
const MAX_MB = 60; // an E. coli assembly is about 5 MB; much bigger means raw reads
const EXAMPLE_LABEL = "fhuA2 Δ(argF-lacZ)U169 phoA glnV44 Φ80Δ(lacZ)M15 gyrA96 recA1 relA1 endA1 thi-1 hsdR17";

const WORDS = { // verdict from Python -> what we show, and how it looks
  "CONFIRMED": ["Confirmed", "yes"],
  "FOUND": ["Found", "yes"],
  "not present": ["Not present", "no"],
  "CLAIMED, NOT FOUND": ["On label, not in genome", "bad"],
  "FOUND, NOT ON LABEL": ["In genome, not on label", "bad"],
  "CAN'T TELL": ["Can't tell", "dunno"],
};

let file = null, busy = false, engine = "loading", report = "";
export const worker = new Worker("worker.js", { type: "module" });

function fitLabel() {
  $("label").style.height = "auto";
  $("label").style.height = `${$("label").scrollHeight + 2}px`; // 2 for the underline
}
function say(text) { $("status").textContent = text; }
function refresh() {
  $("go").disabled = busy || !file || engine === "broken";
  $("example").disabled = busy || engine === "broken";
}
function pick(f) {
  if (!f || busy) return;
  file = f;
  $("fileName").textContent = f.name;
  $("result").hidden = true; // never leave another strain's answer on screen
  say("");
  refresh();
}

// Read a file, unzipping it if needed. The size limit applies after unzipping too.
async function read(f) {
  const zipped = f.name.toLowerCase().endsWith(".gz");
  const stream = zipped ? f.stream().pipeThrough(new DecompressionStream("gzip")) : f.stream();
  const parts = [];
  let size = 0;
  for (const reader = stream.getReader(); ;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > MAX_MB * 1e6) {
      await reader.cancel();
      throw new Error(`That's over ${MAX_MB} MB, too big for one E. coli genome. Is it raw reads?`);
    }
    parts.push(value);
  }
  return new Blob(parts).arrayBuffer();
}

async function check() {
  if (!file || busy) return;
  busy = true;
  $("result").hidden = true;
  refresh();
  say(engine === "loading" ? "Loading the checker (first visit only)…" : "Checking…");
  try {
    const genome = await read(file);
    worker.postMessage({ genome, label: $("label").value.trim() }, [genome]);
  } catch (e) {
    finish(e instanceof TypeError ? "Couldn't read that file. If it ends in .gz, it may be damaged." : e.message);
  }
}
function finish(message) { busy = false; say(message); refresh(); }

// Build an element. Text always goes in as text, never as HTML.
function el(tag, props = {}, ...children) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...children);
  return e;
}

function show(r) {
  $("genotype").textContent = r.found.join(" ") || "None of the checked alleles found";
  const clash = r.alleles.filter((a) => WORDS[a.verdict][1] === "bad").length;
  const unsure = r.alleles.filter((a) => a.verdict === "CAN'T TELL").length;
  const labelled = r.alleles.some((a) => a.claimed) || r.not_checked.length > 0;
  $("summary").textContent = [
    labelled ? (clash ? `${clash} ${clash === 1 ? "allele doesn't" : "alleles don't"} match the label.` : "No mismatches among the alleles it could check.") : "No label given, so this only shows what's in the genome.",
    unsure ? `Can't tell for ${unsure}.` : "",
  ].join(" ");
  $("alleles").replaceChildren(...r.alleles.map((a) => {
    const [words, look] = WORDS[a.verdict];
    const link = el("a", { href: a.url, target: "_blank", rel: "noopener noreferrer", textContent: a.source });
    return el("li", { className: look },
      el("b", { textContent: a.name }),
      el("div", {}, el("p", { textContent: a.why }), el("small", {}, `${a.effect}. `, link)),
      el("span", { className: `verdict ${look}`, textContent: words }));
  }));
  $("skipped").hidden = !r.not_checked.length;
  $("skipped").querySelector("p").textContent = r.not_checked.join(", ");
  $("changes").replaceChildren(...Object.entries(r.changes).map(([gene, notes]) =>
    el("div", {}, el("dt", { textContent: gene }), el("dd", { textContent: notes.join("; ") || "None" }))));
  const pending = r.alleles.filter((a) => !a.checked_by).map((a) => a.name);
  $("review").textContent = pending.length ? `Early version: no one has checked these table entries against the original papers yet: ${pending.join(", ")}.` : "";
  $("result").hidden = false;
  $("result").focus({ preventScroll: true });
  $("result").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}

worker.onmessage = ({ data }) => {
  if (data.photo !== undefined) return; // an answer for photo.js, not us
  if (data.ready) { engine = "ready"; if (busy) say("Checking…"); return; }
  if (data.broken) { engine = "broken"; finish("The checker couldn't load. Check your connection and reload the page."); return; }
  if (data.error) { finish(data.error); return; }
  report = data.text;
  finish("Done");
  show(data.result);
};
worker.onerror = () => { engine = "broken"; finish("The checker couldn't load. Try reloading, or a newer browser."); };

$("form").addEventListener("submit", (e) => { e.preventDefault(); check(); });
$("file").addEventListener("change", (e) => pick(e.target.files[0]));
// Grow the label box so all of it can be read, and hide any result it no longer matches.
$("label").addEventListener("input", () => {
  $("result").hidden = true;
  fitLabel();
});
// Enter checks the strain, as in a one-line box.
$("label").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); check(); }
});
addEventListener("resize", fitLabel);
$("example").addEventListener("click", async () => {
  try {
    const reply = await fetch("example.fasta");
    if (!reply.ok) throw new Error();
    pick(new File([await reply.blob()], "NEB 5-alpha (just the checked genes)"));
    $("label").value = EXAMPLE_LABEL;
    fitLabel();
    check();
  } catch { say("Couldn't load the example. Check your connection."); }
});
for (const type of ["dragenter", "dragover", "dragleave", "drop"]) {
  $("drop").addEventListener(type, (e) => {
    e.preventDefault();
    $("drop").classList.toggle("over", type === "dragenter" || type === "dragover");
    if (type === "drop") pick(e.dataTransfer.files[0]);
  });
}
$("copy").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(report); $("copy").textContent = "Copied"; }
  catch { $("copy").textContent = "Couldn't copy"; }
  setTimeout(() => { $("copy").textContent = "Copy text report"; }, 1800);
});
