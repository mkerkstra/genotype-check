// Runs the same Python as the command line, inside the browser (via Pyodide).
// It lives in a worker so the page stays responsive while it scans the genome.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";

const PYTHON = `
import json, sys
from pathlib import Path
sys.path.insert(0, "/app")
from genotype_check.__main__ import analyse
from genotype_check.alleles import load_alleles
from genotype_check.label_photo import tidy_label
from genotype_check.report import write_report

def check(label):
    """Analyse the uploaded genome; return JSON with a result or a plain-English error."""
    try:
        r = analyse(Path("/genome"), Path("/app/reference.gb"), Path("/app/alleles.csv"), label or None)
        return json.dumps({"result": r, "text": write_report(r)})
    except (ValueError, OSError) as problem:
        return json.dumps({"error": str(problem).replace("/genome", "This file")})

def tidy(text):
    """Clean up text read from a label photo; return JSON with the label and what was fixed."""
    label, fixes = tidy_label(text, [a.name for a in load_alleles(Path("/app/alleles.csv"))])
    return json.dumps({"label": label, "fixes": fixes})
{"check": check, "tidy": tidy}
`;

// Fetch one of our own files and copy it into Python's file system.
async function copyIn(py, from, to) {
  const reply = await fetch(from);
  if (!reply.ok) throw new Error(`Couldn't load ${from}`);
  py.FS.writeFile(to, new Uint8Array(await reply.arrayBuffer()));
}

async function start() {
  const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
  const py = await loadPyodide({ indexURL: PYODIDE });
  py.FS.mkdirTree("/app/genotype_check");
  const modules = await (await fetch("modules.json")).json();
  await Promise.all([
    ...modules.map((m) => copyIn(py, `genotype_check/${m}`, `/app/genotype_check/${m}`)),
    copyIn(py, "reference.gb", "/app/reference.gb"),
    copyIn(py, "alleles.csv", "/app/alleles.csv"),
  ]);
  const jobs = py.runPython(PYTHON);
  return { py, check: jobs.get("check"), tidy: jobs.get("tidy") };
}

const ready = start();
ready.then(() => postMessage({ ready: true }), (e) => postMessage({ broken: String(e.message || e) }));

onmessage = async ({ data }) => {
  try {
    const { py, check, tidy } = await ready;
    if (data.photoText !== undefined) {
      postMessage({ photo: data.photo, ...JSON.parse(tidy(data.photoText)) });
      return;
    }
    py.FS.writeFile("/genome", new Uint8Array(data.genome));
    postMessage(JSON.parse(check(data.label)));
    py.FS.unlink("/genome");
  } catch (e) {
    postMessage({ error: `The check crashed: ${String(e.message || e).trim().split("\n").pop()}` });
  }
};
