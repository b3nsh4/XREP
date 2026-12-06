// Runs the generator in a Web Worker with Pyodide (static/js/pyworker.js).
// There is no server: the text in the textarea never leaves the browser.
const xrep_worker = new Worker("static/js/pyworker.js", { type: "module" });
const engine_status = document.getElementById("engine_status");
let next_request_id = 0;
let latest_request_id = -1;

xrep_worker.onmessage = (event) => {
    const msg = event.data;
    if ("ready" in msg) {
        engine_status.innerText = msg.ready ? "" : "Could not load the Python engine: " + msg.error;
        return;
    }
    if (msg.id !== latest_request_id) {
        return; // a newer request was sent after this one
    }
    if (!msg.ok) {
        engine_status.innerText = "Error: " + msg.error;
        return;
    }
    engine_status.innerText = "";
    show_result(msg.data);
};
xrep_worker.onerror = (event) => {
    engine_status.innerText = "Could not start the Python engine: " + event.message;
};

function show_result(data) {
    document.querySelector("#patt1").innerText = data.pattern_1_result;
    document.querySelector("#patt2").innerText = data.pattern_2_result;
    document.querySelector("#patt3").innerText = data.pattern_3_result;
    document.querySelector("#patt4").innerText = data.pattern_4_result;
    document.querySelector("#patt5").innerText = data.pattern_5_result;
    document.querySelector("#patt6").innerText = data.pattern_6_result;
    document.querySelector("#patt7").innerText = data.pattern_7_result;
    document.querySelector("#patt8").innerText = data.pattern_8_result || "";
    document.querySelector("#learn_info").innerText = data.learn_info || "";
}

function generator() {
    const delta_check = document.getElementById("deltacheck").checked;
    const entire_line = area.value.split("\n");
    const lineNo = textarea_data.value.substr(0, textarea_data.selectionStart).split("\n").length;
    const selText = target; // current target
    if (selText.length == 0) {
        return "";
    } // to avoid undefined when no selection and hit generate
    let pre_space="";
    let post_space="";
    // below cond if target-1 is " "
    if (entire_line[lineNo-1].charAt(start_target_at-1) === " ")
    {
        pre_space = true;
    }
    else {
        pre_space = false;
    }
    // below cond if target+1 is " "
    if (entire_line[lineNo-1].charAt(end_target_at+1) === " ")
    {
        post_space = true;
    }
    else {
        post_space = false;
    }
    var entry = {
        grep:wrapper,
        NonGreedy:isgreedychecked,
        URLpath: python_mode ? "/pythonre" : "/", // "/pythonre" gives Python output (see main.js)
        delta_check: delta_check,
        STATIC_STRINGS: sorted_custom_brd,
        pre_char_space: pre_space,
        post_char_space: post_space,
        LINENUMBER: lineNo,
        TEXTSELECTED: selText,
        start_index: start_target_at,
        end_index: end_target_at,
        TheLineNumStat: islinechecked,
        TheLHSNumStat: isLHSchecked,
        TheRHSNumStat: isRHSchecked,
        full_line: entire_line,
        learn_all: islearnchecked,
    }
    latest_request_id = next_request_id++;
    if (engine_status.innerText === "") {
        engine_status.innerText = "Generating...";
    }
    xrep_worker.postMessage({ id: latest_request_id, req: entry });
};
