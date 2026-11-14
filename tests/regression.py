"""Regression harness for XREP.

For each case: send the request the browser would send to /entry, then run every
generated pattern with real GNU sed (POSIX mode) and Python re (Python mode) and
check whether it pulls out the selected target.

usage: python3 tests/regression.py [OUT.json]
Prints a pass/fail grid; exits non-zero if any pattern fails, errors or crashes.
OUT.json (optional) gets every generated pattern and what it extracted, which is
handy for pulling examples into docs. Needs GNU sed on PATH.
"""
import sys, os, json, re, subprocess, warnings
warnings.filterwarnings("ignore")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
os.chdir(REPO); sys.path.insert(0, REPO)
import xrep

client = xrep.app.test_client()

PING = "2 packets transmitted, 1 received, 50% packet loss, time 1001ms"
LS = "-rw-r--r-- 1 ben users 4096 Nov 14 10:22 notes.txt"
SYSLOG = "Nov 14 10:22:01 myhost sshd[1234]: Failed password for root from 10.0.0.5 port 52144 ssh2"
NGINX = '127.0.0.1 - - [14/Nov/2026:10:22:01 +0000] "GET /index.html HTTP/1.1" 200 612'
DATE = "Sat Nov 14 10:22:01 IST 2026"
DF = "/dev/sda1        50G   21G   27G  44% /"
MULTI = ["Filesystem Size Used Avail Use% Mounted on",
         "/dev/sda1 50G 21G 27G 44% /",
         "tmpfs 7.8G 0 7.8G 0% /dev/shm"]

# (id, lines, line_no, target, occurrence, options, statics[(word, occurrence)])
CASES = [
    ("ping-loss", [PING], 1, "50%", 0, {}, []),
    ("ping-time", [PING], 1, "1001ms", 0, {}, []),
    ("ping-first", [PING], 1, "2", 0, {}, []),
    ("ping-loss-lhsvary", [PING], 1, "50%", 0, {"TheLHSNumStat": True}, []),
    ("ping-loss-rhsvary", [PING], 1, "50%", 0, {"TheRHSNumStat": True}, []),
    ("ping-loss-delta", [PING], 1, "50%", 0, {"delta_check": True}, []),
    ("ping-loss-nongreedy", [PING], 1, "50%", 0, {"NonGreedy": True}, []),
    ("ls-size", [LS], 1, "4096", 0, {}, []),
    ("ls-name", [LS], 1, "notes.txt", 0, {}, []),
    ("ls-time", [LS], 1, "10:22", 0, {}, []),
    ("syslog-ip", [SYSLOG], 1, "10.0.0.5", 0, {}, []),
    ("syslog-user", [SYSLOG], 1, "root", 0, {}, []),
    ("syslog-pid-static", [SYSLOG], 1, "1234", 0, {}, [("sshd[", 0), ("]:", 0)]),
    ("nginx-status", [NGINX], 1, "200", 0, {}, []),
    ("nginx-path", [NGINX], 1, "/index.html", 0, {}, []),
    ("date-time", [DATE], 1, "10:22:01", 0, {}, []),
    ("date-year", [DATE], 1, "2026", 0, {}, []),
    ("df-use", [DF], 1, "44%", 0, {}, []),
    ("multi-use-line2", MULTI, 2, "44%", 0, {"TheLineNumStat": True}, []),
    ("multi-use-line2-noline", MULTI, 2, "44%", 0, {}, []),
    ("date-month", [DATE], 1, "Nov", 0, {}, []),
    ("ping-time-static-lhs", [PING], 1, "1001ms", 0, {}, [("time", 0)]),
    ("syslog-pid-static-rhs", [SYSLOG], 1, "1234", 0, {}, [("]:", 0)]),
    ("syslog-user-static-lhs", [SYSLOG], 1, "root", 0, {}, [("for", 0)]),
    ("nginx-timestamp-long", [NGINX], 1, "14/Nov/2026:10:22:01 +0000", 0, {}, []),
    ("ls-name-lhsvary", [LS], 1, "notes.txt", 0, {"TheLHSNumStat": True}, []),
    ("kv-repeated-anchor", ["user=alice id=1 user=bob id=2"], 1, "1", 0, {}, []),
    ("ping-loss-delta-lhsvary", [PING], 1, "50%", 0, {"delta_check": True, "TheLHSNumStat": True}, []),
]

# Best match (pattern 7) should also work on other lines with the same structure.
# (case id, selected line, target, other lines, values expected from all lines)
GENERAL = [
    ("ping-loss", PING, "50%",
     ["3 packets transmitted, 3 received, 0% packet loss, time 2003ms"], ["50%", "0%"]),
    ("syslog-ip", SYSLOG, "10.0.0.5",
     ["Nov 14 10:23:09 myhost sshd[1301]: Failed password for admin from 192.168.1.20 port 40022 ssh2"],
     ["10.0.0.5", "192.168.1.20"]),
    ("syslog-user", SYSLOG, "root",
     ["Nov 14 10:23:09 myhost sshd[1301]: Failed password for admin from 192.168.1.20 port 40022 ssh2"],
     ["root", "admin"]),
]


def nth_index(s, sub, n):
    i = -1
    for _ in range(n + 1):
        i = s.index(sub, i + 1)
    return i


def build(lines, line_no, target, occ, opts, statics, mode):
    line = lines[line_no - 1]
    s = nth_index(line, target, occ)
    e = s + len(target) - 1  # inclusive, like main.js end_target_at
    static_list = []
    for word, wocc in statics:
        bs = nth_index(line, word, wocc)
        be = bs + len(word) - 1
        static_list.append({"index": [bs, be], "word": word,
                            "lrhs": "lhs" if s > be else "rhs"})
    static_list.sort(key=lambda d: d["index"][0])
    body = dict(
        grep=False, NonGreedy=False, URLpath="/pythonre" if mode == "py" else "/",
        delta_check=False, STATIC_STRINGS=static_list,
        pre_char_space=line[s - 1:s] == " ", post_char_space=line[e + 1:e + 2] == " ",
        LINENUMBER=line_no, TEXTSELECTED=target, start_index=s, end_index=e,
        TheLineNumStat=False, TheLHSNumStat=False, TheRHSNumStat=False,
        full_line=lines,
    )
    body.update(opts)
    return body, line


def run_sed(cmd, text):
    if not cmd.startswith("sed "):
        return None, cmd
    p = subprocess.run(cmd, shell=True, input=text + "\n", capture_output=True, text=True, timeout=5)
    if p.returncode != 0:
        return None, "ERR: " + p.stderr.strip()
    return p.stdout.rstrip("\n").split("\n") if p.stdout else [], None


def run_py(expr, text):
    if not expr.startswith("re."):
        return None, expr
    try:
        return eval(expr, {"re": re, "TXT": text}), None
    except Exception as ex:
        return None, f"ERR: {type(ex).__name__}: {ex}"


def flatten(res):
    out = []
    for r in res:
        out.extend(r if isinstance(r, tuple) else [r])
    return out


def judge(n, mode, res, err, target, line):
    if res is None:
        return "SKIP" if err and not err.startswith("ERR") else "ERROR", err
    if n == 3:  # substitution pattern: target should be replaced by XXX
        txt = res if isinstance(res, str) else "\n".join(res)
        return ("OK" if "XXX" in txt else "FAIL"), txt
    if mode == "sed":
        if res == [target]:
            return "OK", res
        if target in res:
            return "OK+EXTRA", res
        return "FAIL", res
    vals = flatten(res)
    if vals and vals[0] == target:
        return "OK", res
    if target in vals:
        return "OK+EXTRA", res
    return "FAIL", res


results = []
for cid, lines, ln, target, occ, opts, statics in CASES:
    for mode in ("sed", "py"):
        body, line = build(lines, ln, target, occ, opts, statics, mode)
        try:
            r = client.post("/entry", json=body)
            pats = r.get_json()
        except Exception as ex:
            pats = None
            crash = f"{type(ex).__name__}: {ex}"
        if not isinstance(pats, dict):
            for n in range(1, 8):
                results.append(dict(case=cid, mode=mode, n=n, pattern=None,
                                    verdict="CRASH", got=crash if pats is None else pats))
            continue
        for n in range(1, 8):
            pat = pats.get(f"pattern_{n}_result")
            pat = pat if isinstance(pat, str) else str(pat)
            if mode == "sed":
                res, err = run_sed(pat, "\n".join(lines))
            else:
                res, err = run_py(pat, line)
            verdict, got = judge(n, mode, res, err, target, line)
            results.append(dict(case=cid, mode=mode, n=n, pattern=pat, verdict=verdict, got=repr(got)))

if OUT:
    json.dump(results, open(OUT, "w"), indent=1)

# summary grid
from collections import Counter
print(f"{'case':26} mode  p1        p2        p3        p4        p5        p6        p7(best)")
for cid, *_ in CASES:
    for mode in ("sed", "py"):
        row = [r["verdict"] for r in results if r["case"] == cid and r["mode"] == mode]
        print(f"{cid:26} {mode:5} " + " ".join(f"{v:9}" for v in row))
print(Counter(r["verdict"] for r in results))

print("\nbest match on other lines (sed):")
general_ok = True
for cid, line, target, others, expected in GENERAL:
    body, _ = build([line], 1, target, 0, {}, [], "sed")
    pat = client.post("/entry", json=body).get_json()["pattern_7_result"]
    got, err = run_sed(pat, "\n".join([line] + others))
    ok = got == expected
    general_ok &= ok
    print(f"  {'OK  ' if ok else 'FAIL'} {cid:14} {pat}\n       -> {got}")
    results.append(dict(case=cid + "-general", mode="sed", n=7, pattern=pat,
                        verdict="OK" if ok else "FAIL", got=repr(got)))
sys.exit(1 if any(r["verdict"] in ("FAIL", "ERROR", "CRASH") for r in results) else 0)
