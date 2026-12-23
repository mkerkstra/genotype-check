// Runs the same Python as the command line, inside the browser (via Pyodide).
// It lives in a worker so the page stays responsive while it scans the genome.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";

const PYTHON = `
import json, sys
from pathlib import Path
sys.path.insert(0, "/app")
from genotype_check.__main__ import analyse, survey_genome
from genotype_check.alleles import load_alleles
from genotype_check.label_photo import tidy_label
from genotype_check.report import write_report

RNA = Path("/app/MG1655_rna_genes.tsv.gz")
last = None  # the newest label answer, for compare() to add to

def check(label):
    """Check the label against the uploaded genome; return JSON with a result or a plain-English error."""
    global last
    try:
        last = analyse(Path("/genome"), Path("/app/reference.gb"), Path("/app/alleles.csv"), label or None, rna_file=RNA)
        return json.dumps({"result": last, "text": write_report(last)})
    except (ValueError, OSError) as problem:
        return json.dumps({"error": str(problem).replace("/genome", "This file")})

def compare():
    """Compare every gene in the same genome with MG1655; return JSON with the fuller result."""
    r = survey_genome(last, Path("/genome"), Path("/app/all_genes.tsv.gz"), RNA)
    return json.dumps({"result": r, "text": write_report(r)})

def tidy(text):
    """Clean up text read from a label photo; return JSON with the label and what was fixed."""
    label, fixes = tidy_label(text, [a.name for a in load_alleles(Path("/app/alleles.csv"))])
    return json.dumps({"label": label, "fixes": fixes})
{"check": check, "compare": compare, "tidy": tidy}
`;

// Download one of our own files.
async function download(name) {
  const reply = await fetch(name);
  if (!reply.ok) throw new Error(`Couldn't load ${name}`);
  return new Uint8Array(await reply.arrayBuffer());
}

async function loadPython() {
  const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
  return loadPyodide({ indexURL: PYODIDE });
}

// Our Python and its small tables: [[name, contents], ...]
async function loadOurFiles() {
  const modules = JSON.parse(new TextDecoder().decode(await download("modules.json")));
  const names = [...modules.map((m) => `genotype_check/${m}`), "reference.gb", "alleles.csv", "MG1655_rna_genes.tsv.gz"];
  return Promise.all(names.map(async (name) => [name, await download(name)]));
}

async function start() {
  const [py, files] = await Promise.all([loadPython(), loadOurFiles()]); // both at once
  py.FS.mkdirTree("/app/genotype_check");
  for (const [name, contents] of files) py.FS.writeFile(`/app/${name}`, contents);
  const jobs = py.runPython(PYTHON);
  return { py, check: jobs.get("check"), compare: jobs.get("compare"), tidy: jobs.get("tidy") };
}

const ready = start();
ready.then(() => postMessage({ ready: true }), (e) => postMessage({ broken: String(e.message || e) }));

// The list of every gene is big, so it loads in the background. If that fails, the next check retries.
let allGenes = null;
function getAllGenes(py) {
  allGenes ??= download("MG1655_all_genes.tsv.gz").then((f) => py.FS.writeFile("/app/all_genes.tsv.gz", f));
  allGenes.catch(() => { allGenes = null; });
  return allGenes;
}
ready.then(({ py }) => getAllGenes(py)).catch(() => {});

const lastLine = (e) => String(e.message || e).trim().split("\n").pop();

// Two answers per genome: the label first, because it's quick, then every gene.
// Each carries the id of its check, so the page can ignore answers it no longer wants.
async function checkGenome({ id, genome, label }) {
  const { py, check, compare } = await ready;
  py.FS.writeFile("/genome", new Uint8Array(genome));
  try {
    const answer = JSON.parse(check(label));
    postMessage({ id, stage: "label", ...answer });
    if (answer.error) return;
  } catch (e) {
    postMessage({ id, stage: "label", error: `The check crashed: ${lastLine(e)}` });
    return;
  }
  await new Promise((go) => setTimeout(go)); // let a newer check arrive, if there is one
  if (id !== newest) return;
  try {
    await getAllGenes(py);
    postMessage({ id, stage: "genes", ...JSON.parse(compare()) });
  } catch (e) {
    postMessage({ id, stage: "genes", error: lastLine(e) });
  }
}

async function tidyPhoto({ photo, photoText }) {
  const { tidy } = await ready;
  postMessage({ photo, ...JSON.parse(tidy(photoText)) });
}

// One job at a time, in order, so two genomes never mix.
let newest = 0, queue = Promise.resolve();
onmessage = ({ data }) => {
  if (data.id) newest = data.id;
  const job = data.photoText === undefined ? checkGenome : tidyPhoto;
  queue = queue.then(() => job(data)).catch(() => {}); // if Python never loaded, "broken" says so
};
