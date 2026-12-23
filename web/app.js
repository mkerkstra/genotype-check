// The page: collects a genome and a label, hands them to worker.js, shows the answer.
const $ = (id) => document.getElementById(id);
const MAX_MB = 60; // an E. coli assembly is about 5 MB; much bigger means raw reads
const EXAMPLE_LABEL = "fhuA2 Δ(argF-lacZ)U169 phoA glnV44 Φ80Δ(lacZ)M15 gyrA96 recA1 relA1 endA1 thi-1 hsdR17";

const WORDS = { // verdict from Python -> what we show, how it looks, and where it sorts
  "CLAIMED, NOT FOUND": ["Not in this genome", "bad", 0],
  "FOUND, NOT ON LABEL": ["Not on the label", "bad", 1],
  "EXPECTED CHANGE NOT SEEN": ["Expected change not seen", "unsure", 0],
  "FOUND, ON LABEL": ["Found", "yes", 2],
  "FOUND": ["Found", "yes", 2],
  "CAN'T TELL": ["Can't tell", "dunno", 3],
  "not present": ["Not present", "no", 4],
};
const KINDS = { // kind of change from Python -> its heading and its short tag, worst first
  lost: ["Missing", "Missing"],
  broken: ["Probably broken", "Probably broken"],
  unclear: ["Can't tell", "Can't tell"],
  altered: ["Altered protein, effect unknown", "Altered"],
  rna: ["Altered RNA, effect unknown", "Altered RNA"],
};
const LEVELS = ["Checked by a person", "Machine-checked", "From a source, not validated", "AI guess"]; // from Python, best first
const ISSUES = "https://github.com/mkerkstra/genotype-check/issues/new";
const FIRST = 20; // rows shown in a long group before "Show all"

let file = null, busy = false, engine = "loading", report = "";
let run = 0; // goes up with each check, so a slow old answer can't replace a new one
let survey = null;
export const worker = new Worker("worker.js", { type: "module" });

function fitLabel() {
  $("label").style.height = "auto";
  $("label").style.height = `${$("label").scrollHeight + 2}px`; // 2 for the underline
}
function say(text) { $("status").textContent = text; }
function complain(text) { $("error").textContent = text; }
function refresh() {
  $("go").disabled = busy || !file || engine === "broken";
  $("example").disabled = busy || engine === "broken";
}
// The file or label changed: drop any answer on screen or on its way, so it can't be
// mistaken for the new strain's.
function forget() {
  run++;
  busy = false;
  survey = null;
  $("result").hidden = true;
  fold(false);
  say("");
  complain("");
  refresh();
}
function pick(f) {
  if (!f) return;
  file = f;
  $("fileName").textContent = f.name;
  forget();
}
// After a check the form folds into one line. Change unfolds it again.
function fold(folded) {
  document.body.classList.toggle("folded", folded);
  $("form").hidden = folded;
  $("bar").hidden = !folded;
  if (!folded) fitLabel(); // a hidden box has no height to measure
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
  forget();
  const mine = run;
  busy = true;
  refresh();
  say(engine === "loading" ? "Loading the checker (first visit only)…" : "Checking the label…");
  try {
    const genome = await read(file);
    if (mine === run) worker.postMessage({ id: mine, genome, label: $("label").value.trim() }, [genome]);
  } catch (e) {
    if (mine === run) fail(e instanceof TypeError ? "Couldn't read that file. If it ends in .gz, it may be damaged." : e.message);
  }
}
function fail(message) { busy = false; say(""); complain(message); refresh(); }

// Build an element. Text always goes in as text, never as HTML.
function el(tag, props = {}, ...children) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...children);
  return e;
}
const count = (n, one, many = `${one}s`) => `${n.toLocaleString("en")} ${n === 1 ? one : many}`;
const list = (names) => new Intl.ListFormat("en").format(names);
const capital = (text) => text[0].toUpperCase() + text.slice(1);
const fact = (term, ...what) => el("div", {}, el("dt", { textContent: term }), el("dd", {}, ...what));

const nameOf = (a) => a.written || a.name; // the label's own spelling, if it's on the label

// The one-sentence answer.
function headline(r, labelled) {
  const named = (verdict) => r.alleles.filter((a) => a.verdict === verdict).map(nameOf);
  const missing = named("CLAIMED, NOT FOUND"), extra = named("FOUND, NOT ON LABEL"), unseen = named("EXPECTED CHANGE NOT SEEN");
  const be = (names) => `${list(names)} ${names.length === 1 ? "is" : "are"}`;
  if (!labelled) return r.found.length ? `This genome has ${list(r.found)}` : "None of the checked mutations found";
  if (missing.length && extra.length) return `${be(missing)} on the label, but not in this genome. ${be(extra)} in the genome, but not on the label.`;
  if (missing.length) return `${be(missing)} on the label, but not in this genome`;
  if (extra.length) return `${be(extra)} in this genome, but not on the label`;
  if (unseen.length) return `We didn't see the change we'd expect for ${list(unseen)}. The label may be wrong, or our definition may be.`;
  if (named("FOUND, ON LABEL").length) return "Every name we could check matches the label";
  return "We couldn't confirm any name on this label";
}

function showLabel(r, skipped, labelled) {
  $("headline").textContent = headline(r, labelled);
  const claimed = r.alleles.filter((a) => a.claimed);
  const tally = (verdict, words) => [claimed.filter((a) => a.verdict === verdict).length, words];
  const parts = [tally("FOUND, ON LABEL", "found"), tally("CLAIMED, NOT FOUND", "not there"), tally("EXPECTED CHANGE NOT SEEN", "not seen"), tally("CAN'T TELL", "can't tell"), [skipped.length, "not checked"]];
  $("counts").textContent = labelled
    ? `Of ${count(claimed.length + skipped.length, "name")} on the label: ${parts.filter(([n]) => n).map(([n, words]) => `${n} ${words}`).join(", ")}.`
    : "No label given, so there was nothing to compare it with.";

  const alleles = r.alleles.toSorted((a, b) => WORDS[a.verdict][2] - WORDS[b.verdict][2]);
  $("alleles").replaceChildren(...alleles.map((a) => {
    const [words, usual] = WORDS[a.verdict];
    const look = usual === "bad" && !a.solid ? "unsure" : usual;
    const notes = r.changes[a.gene]; // big deletions have no single gene to list
    return el("details", { className: `row ${look}`, open: look === "bad" || look === "unsure" },
      el("summary", {}, el("b", { className: "gene", textContent: nameOf(a) }), el("span", { className: `verdict ${look}`, textContent: words }), el("span", { className: "sub level" }, el("span", { className: a.source ? "" : "guess", textContent: a.confidence }))),
      el("dl", { className: "body" },
        fact("What we saw", a.why),
        fact("What we think the name means", a.written && a.written !== a.name ? `${a.definition}. Our table calls it ${a.name}.` : `${a.definition}.`),
        fact("How sure we are of that", a.confidence, el("ul", { className: "checks" }, ...a.checks.map((c) => el("li", { textContent: `${c.done ? "Done" : "Not done"}: ${c.what}` })))),
        ...(notes ? [fact(`Protein changes in ${a.gene}`, notes.join("; ") || "None")] : []),
        fact("What the mutation does", a.effect),
        fact("Source", a.source ? el("a", { href: a.url, target: "_blank", rel: "noopener noreferrer", textContent: a.source }) : "None. An AI worked this out, and it may be wrong."),
        fact("Is this wrong?", correction(a))));
  }));
  $("skipped").hidden = !skipped.length;
  $("skipped").open = false;
  $("skipped").querySelector("h3").textContent = `${count(skipped.length, "name")} we can't check`;
  $("skipped").querySelector(".sub").textContent = skipped.join(", ");
  const levels = LEVELS.map((level) => [r.alleles.filter((a) => a.confidence === level).length, level]);
  $("review").textContent = `How sure we are of what these ${r.alleles.length} names mean: ${levels.map(([n, level]) => `${level}: ${n}`).join(". ")}.`;
}

// A link to a public form, filled in with our entry only. Nothing about the genome or label goes in.
function correction(a) {
  const body = [`**Name:** ${a.name}`, `**What the tool thinks it means:** ${a.definition}`, `**How sure it is:** ${a.confidence}`, `**Source:** ${a.source || "none"}`, "",
    "**What's wrong, and how do you know?** A paper or link helps most.", "", "", "This page is public, so please don't paste unpublished DNA."].join("\n");
  const href = `${ISSUES}?${new URLSearchParams({ title: `Wrong entry: ${a.name}`, body })}`;
  return el("span", {}, el("a", { href, target: "_blank", rel: "noopener noreferrer", textContent: "Tell us the right answer" }), " on GitHub. The form is public. It gets our entry, not your genome or label.");
}

// What we can say about label names outside our table. It gets better once every gene is compared.
function showSkipped(r, skipped, waiting) {
  $("skippedList").replaceChildren(...skipped.map((name) => {
    const seen = r.label_genes.filter((g) => g.name === name).map((g) => `We see a change in ${g.gene}: ${g.what}.`);
    const nothing = waiting ? "Still comparing genes…" : !r.survey || r.survey.problem ? "Not checked." : "Not checked. We have no changed gene to show for this name.";
    return fact(name, seen.join(" ") || nothing);
  }));
}

const title = (c) => c.genes.length === 1 ? c.genes[0] : `${c.genes[0]} to ${c.genes.at(-1)}`;

// One change. A lost stretch opens to list its genes; one gene has nothing more to open.
function changeRow(c, tag, open = false) {
  const name = el("b", { className: "gene", textContent: title(c) });
  const right = tag ? [el("span", { className: "verdict", textContent: tag })] : [];
  const what = el("span", { className: "sub strong", textContent: capital(c.what) });
  if (c.genes.length === 1) return el("div", { className: "row flat" }, name, ...right, what, el("span", { className: "sub", textContent: c.product }));
  return el("details", { className: "row", open },
    el("summary", {}, name, ...right, what, el("span", { className: "sub", textContent: count(c.genes.length, "gene") })),
    el("p", { className: "body genes", textContent: c.genes.join(", ") }));
}

function group(kind) {
  const changes = survey.changes.filter((c) => c.kind === kind);
  const [heading] = KINDS[kind];
  if (!changes.length) return kind === "unclear" ? "" : el("p", { className: "row none" }, el("strong", { textContent: `${heading}: ` }), "none");
  const genes = changes.reduce((n, c) => n + c.genes.length, 0);
  const size = kind === "lost" ? `${count(changes.length, "stretch", "stretches")}, ${count(genes, "gene")}` : count(genes, "gene");
  const names = changes.slice(0, 5).map(title).join(", ");
  const more = changes.length > 5 ? ` and ${changes.length - 5} more` : "";
  const body = el("div", { className: "body" }, ...changes.slice(0, FIRST).map((c) => changeRow(c)));
  if (changes.length > FIRST) {
    const button = el("button", { type: "button", className: "plain", textContent: `Show all ${changes.length}` });
    button.addEventListener("click", () => {
      const rest = changes.slice(FIRST).map((c) => changeRow(c));
      button.replaceWith(...rest);
      rest[0].tabIndex = -1; // keep a keyboard user's place
      rest[0].focus({ preventScroll: true });
    });
    body.append(button);
  }
  return el("details", { className: "row group", open: kind === "lost" },
    el("summary", {}, el("h3", { textContent: `${heading}: ${size}` }), el("span", { className: "sub preview", textContent: names + more })),
    body);
}

function showGenes() {
  const s = survey;
  $("genesCount").textContent = s.problem ? "(not checked)" : `(${s.changes.length.toLocaleString("en")})`;
  $("genesFound").hidden = Boolean(s.problem);
  $("genesMessage").replaceChildren();
  if (s.problem) {
    genesMessage(s.problem, "The answer above still stands. To see every gene, choose a whole genome.", "Choose another genome", unfold);
    return;
  }
  $("warning").textContent = s.warning;
  $("find").value = "";
  find();
  $("groups").replaceChildren(...(s.changes.length ? Object.keys(KINDS).map(group) : [el("p", { textContent: "No protein or RNA changes in any gene we can compare." })]));
  $("totals").textContent = `${s.surveyed.toLocaleString("en")} genes compared with MG1655: ${s.identical.toLocaleString("en")} are identical, and ${s.silent.toLocaleString("en")} differ in DNA but make the same protein. ${s.skipped} repeated genes can't be told apart, so they weren't compared. Of ${s.rna_surveyed} RNA genes, ${s.rna_identical} are identical and ${s.rna_unplaced} couldn't be placed.`;
}
function genesMessage(main, more, button, action) {
  const b = el("button", { type: "button", className: "plain", textContent: button });
  b.addEventListener("click", action);
  $("genesMessage").replaceChildren(el("p", {}, el("strong", { textContent: main })), el("p", { textContent: more }), b);
}

// Search every gene, including those inside a lost stretch and those with no change.
function find() {
  const q = $("find").value.trim().toLowerCase();
  $("matches").hidden = !q;
  $("groups").hidden = Boolean(q);
  if (!q) return;
  const hits = survey.changes.filter((c) => c.genes.some((g) => g.toLowerCase().startsWith(q)));
  const same = Object.keys(survey.unchanged).filter((g) => g.toLowerCase().startsWith(q)).sort();
  const exact = same.find((g) => g.toLowerCase() === q);
  const notes = [];
  if (exact) {
    notes.push({
      identical: `${exact} is identical to MG1655.`,
      silent: `${exact} differs in DNA, but makes the same protein as in MG1655.`,
      unplaced: `${exact} is an RNA gene, and we couldn't find the DNA on both sides of it. It may be deleted, or the assembly may break there.`,
      skipped: `${exact} is a repeated gene whose copies can't be told apart, so it wasn't compared.`,
    }[survey.unchanged[exact]]);
  } else if (same.length) {
    const compared = same.filter((g) => !["skipped", "unplaced"].includes(survey.unchanged[g]));
    if (compared.length) notes.push(`No protein or RNA change in ${compared.length > 8 ? `${compared.slice(0, 8).join(", ")} and ${compared.length - 8} more` : list(compared)}.`);
    if (compared.length < same.length) notes.push(`Not compared: ${count(same.length - compared.length, "gene")} we can't tell apart or place.`);
  }
  if (hits.length) notes.unshift(`${count(hits.length, "change")} found.`);
  $("matchNote").textContent = notes.join(" ") || "No gene by that name in our list. It leaves out pseudogenes, and uses MG1655's current names.";
  $("matchList").replaceChildren(...hits.map((c) => changeRow(c, KINDS[c.kind][1], true)));
}

const tabs = [$("labelTab"), $("genesTab")];
function openTab(tab) {
  for (const t of tabs) {
    const on = t === tab;
    t.setAttribute("aria-selected", on);
    t.tabIndex = on ? 0 : -1;
    $(t.getAttribute("aria-controls")).hidden = !on;
  }
}
function unfold() { fold(false); scrollTo(0, 0); $("file").focus({ preventScroll: true }); }

worker.onmessage = ({ data }) => {
  if (data.photo !== undefined) return; // an answer for photo.js, not us
  if (data.ready) { engine = "ready"; if (busy) say("Checking the label…"); return; }
  if (data.broken) { broken("The checker couldn't load. Check your connection and reload the page."); return; }
  if (data.id !== run) return; // the file or label has changed since
  if (data.stage === "label") data.error ? fail(data.error) : labelReady(data);
  else genesReady(data);
};
worker.onerror = () => broken("The checker couldn't load. Try reloading, or a newer browser.");
function broken(message) { engine = "broken"; fail(message); }

function labelReady({ result, text }) {
  const skipped = [...new Set(result.not_checked)];
  const labelled = skipped.length > 0 || result.alleles.some((a) => a.claimed);
  busy = false;
  report = text;
  say("");
  refresh();
  $("barFile").textContent = file.name;
  $("barLabel").textContent = labelled ? $("label").value.trim() : "No label given";
  showLabel(result, skipped, labelled);
  showSkipped(result, skipped, true);
  $("labelTab").textContent = labelled ? "Your label" : "Named mutations";
  $("genesCount").textContent = "(comparing…)";
  $("genesFound").hidden = true;
  $("genesMessage").replaceChildren(el("ol", { className: "steps" },
    el("li", { textContent: "Done: read the genome" }),
    el("li", { textContent: "Done: checked the named mutations" }),
    el("li", { className: "now", textContent: "Now: comparing every gene with MG1655…" })));
  openTab($("labelTab"));
  fold(true);
  $("result").hidden = false;
  scrollTo(0, 0);
  $("headline").focus({ preventScroll: true });
}
// The label answer stays put, whatever happens here.
function genesReady({ result, text, error }) {
  if (error) {
    $("genesCount").textContent = "(didn't finish)";
    genesMessage("Comparing every gene didn't finish.", `The answer above still stands. The problem was: ${error}`, "Try again", check);
    showSkipped({ label_genes: [], survey: null }, [...$("skippedList").querySelectorAll("dt")].map((d) => d.textContent), false);
    return;
  }
  report = text;
  survey = result.survey;
  showSkipped(result, [...new Set(result.not_checked)], false);
  showGenes();
}

$("form").addEventListener("submit", (e) => { e.preventDefault(); check(); });
$("file").addEventListener("change", (e) => pick(e.target.files[0]));
// Grow the label box so all of it can be read, and hide any result it no longer matches.
$("label").addEventListener("input", () => { forget(); fitLabel(); });
// Enter checks the strain, as in a one-line box.
$("label").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); check(); }
});
addEventListener("resize", fitLabel);
$("example").addEventListener("click", async () => {
  forget();
  const mine = run;
  busy = true;
  refresh();
  say("Downloading the example genome…");
  try {
    const reply = await fetch("NEB5alpha.fasta.gz");
    if (!reply.ok) throw new Error();
    const genome = await reply.blob();
    if (mine !== run) return; // they picked something else meanwhile
    pick(new File([genome], "NEB5alpha.fasta.gz"));
    $("label").value = EXAMPLE_LABEL;
    fitLabel();
    check();
  } catch { if (mine === run) fail("Couldn't load the example. Check your connection."); }
});
$("change").addEventListener("click", unfold);
$("find").addEventListener("input", find);
for (const tab of tabs) {
  tab.addEventListener("click", () => openTab(tab));
  tab.addEventListener("keydown", (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    const other = tabs.find((t) => t !== tab);
    openTab(other);
    other.focus();
  });
}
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
