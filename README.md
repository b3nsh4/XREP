## XREP - A simple, stupid regex generator

### Demo (Early release)
https://youtu.be/3o9VmPP9N7o

### How it runs
XREP is a static site. The generator (`xrep.py` and `algos/`) runs in your browser with
[Pyodide](https://pyodide.org), in a Web Worker (`static/js/pyworker.js`). There is no
server, so the text you paste stays on your computer. The first visit downloads about 6 MB,
and the browser caches it. POSIX and Python modes are one page (`index.html`, and
`index.html#python`), so a mode switch does not start the Python engine again.

Run it locally (it needs HTTP, not `file://`):

    python3 -m http.server 8000
    # then open http://localhost:8000

Tests (needs GNU sed):

    python3 tests/regression.py

If you add a Python module under `algos/`, add its path to `PY_FILES` in `static/js/pyworker.js`.
