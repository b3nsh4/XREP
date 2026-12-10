let wrapper=false;
let lrhs = "";
let custom_brd_list = []; // dict to store the index , selText
let target = ""; //current target
//below is index range of the target
let lineStart = 0;
let start_target_at = 0;
let end_target_at = 0;
let dynamic_static_id=100;
//above is index range of the target

const textarea_data = document.getElementById("area");

function handle_select() { // this fn is to display the current selected text onselect event 

    var CheckBox_StaticBrd = document.getElementById("brdcheck").checked;
    // displaying target
    lineStart = area.value.lastIndexOf("\n", area.selectionStart) + 1;

    if (CheckBox_StaticBrd == false) { //if static is not checked, it should be target. else its boundary

    target = textarea_data.value.substr(textarea_data.selectionStart, textarea_data.selectionEnd -textarea_data.selectionStart);
        start_target_at = area.selectionStart - lineStart; // t0
        end_target_at = area.selectionEnd - lineStart - 1; // t1
        // watch an eye on above -1 from end_target_at

    } // if cond ends
    else if (CheckBox_StaticBrd == true) {
        let start_bndry_at = area.selectionStart - lineStart; // b0
        let end_bndry_at = area.selectionEnd - lineStart; // b1

    }

    if (target.length > 50) { // this is the limit of 50 chars, backend behaves the same.
        document.getElementById("target_text").innerText = "_𝘯𝘰𝘯-𝘶𝘴𝘦𝘧𝘶𝘭 𝘱𝘢𝘵𝘵𝘦𝘳𝘯_";
    } else {
        document.getElementById("target_text").innerText = target;
    }
}

let islinechecked = false;
let isRHSchecked = false;
let isLHSchecked = false;
let isgreedychecked = false;
// add more vars if needed to above

function SorG() {
    wrapper = document.getElementById("grep").checked;
}

function LineChkFn() {
    islinechecked = document.getElementById("LineChecker").checked;

}

function RHSChkFn() {
    isRHSchecked = document.getElementById("RHSChecker").checked;

}

function LHSChkFn() {
    isLHSchecked = document.getElementById("LHSChecker").checked;

}

let islearnchecked = false;

// "Learn from all lines": the selection means "this field on every line like
// this one", so the line-number option (one line only) does not apply.
function LearnChkFn() {
    islearnchecked = document.getElementById("learncheck").checked;
    const line_box = document.getElementById("LineChecker"); // only on the POSIX page
    if (islearnchecked) {
        islinechecked = false;
        if (line_box) line_box.checked = false;
    }
    if (line_box) line_box.disabled = islearnchecked;
    document.getElementById("learn_card").style.display = islearnchecked ? "block" : "none";
}

function nongreedy() {
    isgreedychecked = document.getElementById("greedyChecker").checked;

}

// when hit "add" selText will be displayed whereever mentioned

function add_custombrd() {

    if (target == "") {
        return alert("_add 'target' first_"); // if user is choosing boundary before target
    }
    // sorting the custom_brd_list below

    const brd_lineStart = area.value.lastIndexOf("\n", area.selectionStart) + 1;
    // start_bndry_at -> start of CUSTOM static boundary string
    // end_bndry_at -> where CUSTOM static string ends
    const start_bndry_at = area.selectionStart - brd_lineStart ; // b0
    const end_bndry_at = area.selectionEnd - brd_lineStart -1; // b1
    const selText = textarea_data.value.substr(textarea_data.selectionStart, textarea_data.selectionEnd - textarea_data.selectionStart);
    
    // below check if static string ENDS before target, if yes LHS
    
    if (start_target_at > end_bndry_at) {
        lrhs = 'lhs';
        // console.log(start_bndry_at,end_bndry_at);
        // below check if static string STARTS after target, if yes RHS
    
    } else if (start_bndry_at > end_target_at) {
        lrhs = 'rhs';
        // console.log(start_bndry_at,end_bndry_at);

    } else {
        // console.log(start_bndry_at,end_bndry_at);
        alert("Static strings cannot include target itself!");
        return; // if boundary include target itself, yell!!
    }
    

    //making sure to restrict 4 strings
    if (custom_brd_list.length > 3)
    {
        return alert("not more than 4 static strings");
    }
    else{

        push_statics = ({
            index: [start_bndry_at, end_bndry_at],
            word: selText,
            lrhs: lrhs
        });
        custom_brd_list.push(push_statics);
        document.getElementById(dynamic_static_id).innerText = selText;
        dynamic_static_id=dynamic_static_id+1;
        //  check duplicate static strings
        sorted_custom_brd = custom_brd_list.sort((a, b) => {
        if (a.index[0] === b.index[0])
        {   
            clear_static_brd()
            return alert("duplicate static string found! already added!");
        }
        else if (a.index[0] < b.index[0])
        {
        return;
        }
            }); 
        // end check


    }

    // add text to 100 101 102 id
}

function clear_static_brd() {
    document.getElementById("100").innerText="";
    document.getElementById("101").innerText="";
    document.getElementById("102").innerText="";
    document.getElementById("103").innerText="";
    custom_brd_list = []; //clear elements
    sorted_custom_brd=[];
    dynamic_static_id=100;
       
}

// if staticbrd is checked, show options, else show nothing
function show_brd_options() {
    var CheckBox_StaticBrd = document.getElementById("brdcheck").checked;
    if (CheckBox_StaticBrd == true) {
        document.getElementById('makeclear').style.display = "inline";
        document.getElementById('add_static').style.display = "inline";
		document.getElementById('display_static_brd').style.display = "inline";
            // unchecking before 
        document.getElementById("LHSChecker").checked = false;
        document.getElementById("RHSChecker").checked = false;
            // disabling checkbox on static brd
        document.getElementById("LHSChecker").disabled = true;
        document.getElementById("RHSChecker").disabled = true;

    } else {
        clear_static_brd();
        document.getElementById('makeclear').style.display = "none";
        document.getElementById('add_static').style.display = "none";
        document.getElementById('display_static_brd').style.display = "none"; 
        document.getElementById('LHSChecker').disabled = false;
        document.getElementById('RHSChecker').disabled = false;


    }
}


function copyElementText(id) {
    var text = document.getElementById(id).innerText;
    var elem = document.createElement("textarea");
    document.body.appendChild(elem);
    elem.value = text;
    elem.select();
    document.execCommand("copy");
    document.body.removeChild(elem);

}
let sorted_custom_brd=[];

// POSIX and Python modes share one page (index.html), so a mode switch does not
// reload the page and the Python engine in the Web Worker stays alive.
// The mode is in the URL hash: "#python" or empty / "#posix".
let python_mode = false;

function set_mode() {
    const want_python = location.hash === "#python";
    document.documentElement.classList.toggle("mode-python", want_python);
    if (want_python === python_mode) {
        return;
    }
    python_mode = want_python;
    // Each mode has options that the other mode does not show. Reset them,
    // as a page load did when the modes were two pages.
    for (const id of ["grep", "LineChecker", "greedyChecker"]) {
        document.getElementById(id).checked = false;
    }
    wrapper = false;
    islinechecked = false;
    isgreedychecked = false;
    LearnChkFn(); // enables LineChecker again if "Learn from all lines" is on
    // The results on the page are for the other mode.
    for (const id of ["patt1", "patt2", "patt3", "patt4", "patt5", "patt6", "patt7", "patt8", "learn_info"]) {
        document.getElementById(id).innerText = "";
    }
}

window.addEventListener("hashchange", set_mode);
python_mode = location.hash === "#python";

// "Open in XREP" links from docs.html: index.html?text=...&sel=START-END
// [&opt=lhs|rhs|delta|learn|line|grep|nongreedy|static&brd=START-END]
// fill the box, select the target, set the option and generate.
function open_from_link() {
    const p = new URLSearchParams(location.search);
    if (!p.has("text")) {
        return;
    }
    const range = (s) => (s || "").split("-").map(Number);
    const [s0, s1] = range(p.get("sel"));
    area.value = p.get("text");
    area.focus();
    area.setSelectionRange(s0, s1);
    handle_select();
    const boxes = { // option: [checkbox id, its handler]
        lhs: ["LHSChecker", LHSChkFn], rhs: ["RHSChecker", RHSChkFn],
        delta: ["deltacheck", null], learn: ["learncheck", LearnChkFn],
        line: ["LineChecker", LineChkFn], grep: ["grep", SorG],
        nongreedy: ["greedyChecker", nongreedy],
    };
    const opt = p.get("opt");
    if (opt in boxes) {
        const [id, handler] = boxes[opt];
        document.getElementById(id).checked = true;
        if (handler) handler();
    } else if (opt === "static" && p.has("brd")) {
        const box = document.getElementById("brdcheck");
        box.checked = true;
        show_brd_options();
        const [b0, b1] = range(p.get("brd"));
        area.setSelectionRange(b0, b1);
        add_custombrd();
        area.setSelectionRange(s0, s1); // show the target selected again
    }
    generator();
}
// generator() is in generator_fn.js, which loads after this file
window.addEventListener("DOMContentLoaded", open_from_link);
