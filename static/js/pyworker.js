// Runs the XREP generator (xrep.py + algos/) in the browser with Pyodide.
// It is a module Web Worker (Pyodide 314 does not support classic workers),
// so the page does not freeze while Pyodide starts.
// Messages in:  {id, req}  (req = the dict that generator_fn.js builds)
// Messages out: {ready: true} once, then {id, ok, data | error} for each request.

import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";

// Every Python file that xrep.py imports, relative to the site root.
// If you add a module under algos/, add it here too.
const PY_FILES = [
    "xrep.py",
    "algos/escape_me.py",
    "algos/improved_len_decision.py",
    "algos/lookup.py",
    "algos/patt1_core.py",
    "algos/patt2_core.py",
    "algos/pattern_6_beta.py",
    "algos/simple_cooker.py",
    "algos/static_arrang.py",
    "algos/common_mods/lazy_match.py",
    "algos/common_mods/wrapper.py",
    "algos/special_patterns/patt1_static_brd.py",
    "algos/special_patterns/patt6_static_brd.py",
    "algos/v2/best_match.py",
    "algos/v2/learn_lines.py",
    "algos/v2/period_repeats.py",
    "algos/v2/unique_anchor.py",
];
const SITE_ROOT = new URL("../../", self.location.href); // this file is at static/js/

async function start() {
    const pyodide = await loadPyodide({ indexURL: PYODIDE_URL });
    const sources = await Promise.all(PY_FILES.map(async (path) => {
        const res = await fetch(new URL(path, SITE_ROOT), { cache: "no-cache" });
        if (!res.ok) throw new Error(`could not load ${path} (HTTP ${res.status})`);
        return [path, await res.text()];
    }));
    for (const [path, text] of sources) {
        const dir = path.split("/").slice(0, -1).join("/");
        if (dir) pyodide.FS.mkdirTree(dir);
        pyodide.FS.writeFile(path, text);
    }
    // cwd is /home/pyodide, where the files were written
    pyodide.runPython("import sys, os; sys.path.insert(0, os.getcwd()); import json, xrep");
    return pyodide;
}

const ready = start();
ready.then(() => postMessage({ ready: true }),
           (err) => postMessage({ ready: false, error: String(err) }));

self.onmessage = async (event) => {
    const { id, req } = event.data;
    try {
        const pyodide = await ready;
        pyodide.globals.set("req_json", JSON.stringify(req));
        const out = pyodide.runPython("json.dumps(xrep.generate(json.loads(req_json)))");
        postMessage({ id, ok: true, data: JSON.parse(out) });
    } catch (err) {
        postMessage({ id, ok: false, error: String(err) });
    }
};
