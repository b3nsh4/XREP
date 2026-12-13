// Live examples for docs.html. The data comes from static/docs/examples.js,
// which xrep-tools/docs/build_examples.py (outside this repo) makes from the
// real XREP engine and real GNU sed and grep. Each <div class="xw" data-example="ID"> becomes a widget:
// the text with the selection marked, an option switch, the result cards and
// what each command prints. A <p data-state="off|on"> inside the div is the
// caption for that state.
(function () {
    "use strict";
    const DATA = window.XREP_EXAMPLES;

    function el(tag, cls, text) {
        const e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text !== undefined) e.textContent = text;
        return e;
    }

    // Link that opens the example in XREP with the same text, selection and option.
    function try_link(ex, on, toggle_key, brd) {
        let start = 0;
        for (let i = 0; i < ex.line - 1; i++) start += ex.lines[i].length + 1;
        const p = new URLSearchParams();
        p.set("text", ex.lines.join("\n"));
        p.set("sel", (start + ex.sel[0]) + "-" + (start + ex.sel[1]));
        if (on && toggle_key) p.set("opt", toggle_key);
        if (on && brd) {
            const b = ex.lines[ex.line - 1].indexOf(brd);
            p.set("brd", (start + b) + "-" + (start + b + brd.length));
        }
        const python = ex.mode === "python" || (on && toggle_key === "python");
        return "index.html?" + p.toString() + (python ? "#python" : "");
    }

    function build(root) {
        const id = root.dataset.example;
        const ex = DATA.examples[id];
        if (!ex) {
            root.textContent = "Missing example: " + id;
            return;
        }
        const captions = Array.from(root.querySelectorAll("[data-state]"));
        captions.forEach((c) => c.remove());
        let on = false;
        let card = ex.feature;

        // option switch
        const head = el("div", "xw-head");
        let input = null;
        if (ex.toggle) {
            const label = el("label", "xw-switch");
            input = el("input");
            input.type = "checkbox";
            input.setAttribute("role", "switch");
            label.append(input, el("span", "xw-knob"), el("span", "xw-switch-text", ex.toggle));
            head.append(label);
        } else {
            head.append(el("span", "xw-mode", ex.mode === "python" ? "Python mode" : "POSIX mode, no options"));
        }
        const tryit = el("a", "xw-try", "Open in XREP");
        tryit.target = "_blank";
        tryit.rel = "noopener";
        head.append(tryit);

        // the text, with the selection marked
        const text = el("div", "xw-text");
        text.setAttribute("aria-label", "Example text");
        ex.lines.forEach((line, i) => {
            const row = el("div", "xw-line");
            row.append(el("span", "xw-ln", String(i + 1)));
            const body = el("span", "xw-body");
            if (i + 1 === ex.line) {
                body.append(document.createTextNode(line.slice(0, ex.sel[0])));
                body.append(el("mark", "xw-sel", line.slice(ex.sel[0], ex.sel[1])));
                body.append(document.createTextNode(line.slice(ex.sel[1])));
            } else {
                body.textContent = line;
            }
            row.append(body);
            text.append(row);
        });
        const textcap = el("div", "xw-label", "Your text. The marked part is the selection.");

        // card tabs, command and output
        const tabs = el("div", "xw-tabs");
        tabs.setAttribute("role", "tablist");
        const cmdbox = el("div", "xw-cmd");
        const cmd = el("code");
        const copy = el("button", "xw-copy", "Copy");
        copy.type = "button";
        cmdbox.append(cmd, copy);
        const out = el("div", "xw-out");
        const info = el("div", "xw-info");
        const caption = el("div", "xw-caption");

        function render(flash) {
            const st = ex.states[on ? "on" : "off"];
            tabs.replaceChildren();
            ex.cards.forEach((key) => {
                const c = st.cards[key];
                const b = el("button", "xw-tab" + (key === card ? " active" : ""), DATA.cards[key]);
                b.type = "button";
                b.setAttribute("role", "tab");
                b.setAttribute("aria-selected", key === card ? "true" : "false");
                if (c.kind === "none") b.classList.add("empty");
                b.addEventListener("click", () => { card = key; render(false); });
                tabs.append(b);
            });
            const c = st.cards[card];
            cmd.textContent = c.cmd || "(this card is empty with the current options)";
            out.replaceChildren();
            if (c.kind === "lines") {
                out.append(el("div", "xw-label", "What the command prints for each line"));
                c.out.forEach((value, i) => {
                    const row = el("div", "xw-res " + (value === null ? "miss" : "hit"));
                    row.append(el("span", "xw-ln", String(i + 1)));
                    row.append(el("span", "xw-mark", value === null ? "✗" : "✓"));
                    row.append(el("span", "xw-val", value === null ? "nothing" : value));
                    out.append(row);
                });
            } else if (c.kind === "python") {
                out.append(el("div", "xw-label", "Result in Python, with TXT set to the whole text"));
                const pre = el("pre", "xw-py");
                pre.textContent = ">>> " + c.cmd + "\n" + c.repr;
                out.append(pre);
            } else {
                out.append(el("div", "xw-label", "This card has no pattern with the current options."));
            }
            info.textContent = st.learn_info ? "XREP says: " + st.learn_info : "";
            info.hidden = !st.learn_info;
            const cap = captions.find((p) => p.dataset.state === (on ? "on" : "off"));
            caption.replaceChildren();
            if (cap) caption.append(...Array.from(cap.cloneNode(true).childNodes));
            tryit.href = try_link(ex, on, root.dataset.opt, root.dataset.brd);
            if (flash) {
                root.classList.remove("xw-flash");
                void root.offsetWidth; // restart the animation
                root.classList.add("xw-flash");
            }
        }

        if (input) {
            input.addEventListener("change", () => {
                on = input.checked;
                if (card === (on ? ex.feature : ex.feature_on)) card = on ? ex.feature_on : ex.feature;
                render(true);
            });
        }
        copy.addEventListener("click", () => {
            navigator.clipboard.writeText(cmd.textContent).then(() => {
                copy.textContent = "Copied";
                setTimeout(() => { copy.textContent = "Copy"; }, 1200);
            });
        });

        root.replaceChildren(head, text, textcap, tabs, cmdbox, out, info, caption);
        render(false);
        // on a narrow screen, scroll the text so that the selection shows
        requestAnimationFrame(() => {
            const mark = text.querySelector(".xw-sel");
            if (mark && mark.offsetLeft + mark.offsetWidth > text.clientWidth) {
                text.scrollLeft = mark.offsetLeft - 60;
            }
        });
    }

    document.querySelectorAll(".xw[data-example]").forEach(build);
})();
