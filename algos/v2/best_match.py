"""Finding the right strictness by search.

XREP's original output is six fixed templates, from strict to loose, and the
user picks one. Those templates are really points on a grid of two choices:

  how general the target is   any word -> \\w shape -> exact classes -> literal
  how much context is used    none -> left anchor -> left and right anchors

The selection itself is ground truth: we know exactly which characters the user
highlighted. So instead of printing every point, walk the grid, run each candidate on the
line, and stop at the first one whose capture lands exactly on the selection.
Order: least context first (context words are what change between lines), and
within each context the most general target first. Literal is a last resort.

Result: the pattern with the least context and most general target that is
still correct for that line.

Anchors come from unique_anchor.py and target shapes use period_repeats.py.
Self-contained demo: python3 best_match.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from period_repeats import compress  # noqa: E402
from unique_anchor import left_anchor, right_anchor, render, occurrences  # noqa: E402

ALNUM = {"[a-z]", "[A-Z]", "[0-9]", "[a-z]+", "[A-Z]+", "[0-9]+", "\\w+"}


def tokenize(text):
    """Characters -> class tokens, runs collapsed (the first two XREP stages)."""
    toks = []
    for c in text:
        if c.islower() and c.isascii():
            t = "[a-z]"
        elif c.isupper() and c.isascii():
            t = "[A-Z]"
        elif c.isdigit() and c.isascii():
            t = "[0-9]"
        elif c.isspace():
            t = "\\s+"
        else:
            t = render(c)
        if toks and toks[-1] in (t, t + "+"):
            if not toks[-1].endswith("+"):
                toks[-1] = t + "+"
        else:
            toks.append(t)
    return toks


def merge_alnum_runs(toks):
    """Any run of 2+ alphanumeric class tokens becomes \\w+ (one pass, whole runs)."""
    out, run = [], []
    for t in toks + [None]:
        if t in ALNUM:
            run.append(t)
            continue
        out.extend(["\\w+"] if len(run) > 1 else run)
        run = []
        if t is not None:
            out.append(t)
    return out


def default_levels(target):
    """Target shapes from general to specific."""
    toks = tokenize(target)
    return [
        ("any", ".+" if re.search(r"\s", target) else "[^ ]+"),
        ("shape", compress(merge_alnum_runs(toks))[0]),
        ("classes", compress(toks)[0]),
        ("literal", render(target)),
    ]


def left_part(line, start, use_anchor):
    left = line[:start]
    if not left.strip():
        return "^\\s*", "start of line"
    if not use_anchor:
        if not left[-1].isspace():
            # target is glued to the text before it (id=1): with no anchor the
            # greedy .* could eat into the target, so this point is skipped
            return None, "none"
        return "^.*\\s+", "none"
    anchor, gap = left_anchor(line, start)
    lead = "^.*" if occurrences(line, anchor) == 1 else "^\\s*"
    return lead + render(anchor) + ("\\s+" if gap else ""), "anchor " + repr(anchor)


def right_part(line, end, use_anchor):
    right = line[end:]
    if not right.strip():
        return "\\s*$", "end of line"
    if not use_anchor:
        return ("\\s" if right[0].isspace() else "") + ".*$", "none"
    anchor, gap = right_anchor(line, end)
    return ("\\s+" if gap else "") + render(anchor) + ".*$", "anchor " + repr(anchor)


def search(line, start, end, levels=None, allow_left=True, allow_right=True):
    """start/end: selection span in line (end exclusive).
    Returns dict(left, target, right, level, context, trace)."""
    levels = levels or default_levels(line[start:end])
    contexts = [(False, False)]
    if allow_left:
        contexts.append((True, False))
    if allow_left and allow_right:
        contexts.append((True, True))
    elif allow_right:
        contexts.append((False, True))
    # Context words are what change from line to line, so try less context first.
    # Within a context, most general target first. A literal target would always
    # "extract" the same text, so it is only a last resort after every context.
    general, literal = (levels[:-1], levels[-1:]) if len(levels) > 1 else (levels, [])
    order = [(c, lv) for c in contexts for lv in general] + [(c, lv) for c in contexts for lv in literal]
    trace = []
    for (use_l, use_r), (level, target) in order:
        left, ldesc = left_part(line, start, use_l)
        right, rdesc = right_part(line, end, use_r)
        if left is None:
            continue
        body = left + "(" + target + ")" + right
        m = re.match(body, line)
        got = m.group(1) if m else None
        ok = bool(m) and m.span(1) == (start, end)
        trace.append((level, ldesc, rdesc, body, got, ok))
        if ok:
            return dict(left=left, target=target, right=right, level=level,
                        context=(ldesc, rdesc), trace=trace)
    return None


def python_group_free(target):
    """Inner groups -> non-capturing, so re.findall returns just the target."""
    return re.sub(r"(?<!\\)\((?!\?)", "(?:", target)


if __name__ == "__main__":
    cases = [
        ("2 packets transmitted, 1 received, 50% packet loss, time 1001ms", "50%"),
        ("2 packets transmitted, 1 received, 50% packet loss, time 1001ms", "1"),
        ("Nov 14 10:22:01 myhost sshd[1234]: Failed password for root from 10.0.0.5 port 52144 ssh2", "root"),
        ("Nov 14 10:22:01 myhost sshd[1234]: Failed password for root from 10.0.0.5 port 52144 ssh2", "10.0.0.5"),
        ("user=alice id=1 user=bob id=2", "1"),
    ]
    for line, target in cases:
        s = line.index(target) if target != "1" or "id=" in line else line.index(" 1 ") + 1
        r = search(line, s, s + len(target))
        print(line)
        print(f"  selected {target!r}")
        for level, ld, rd, body, got, ok in r["trace"]:
            print(f"    {'PASS' if ok else 'fail'}  {level:8} left={ld:22} right={rd:14} -> {got!r}")
        print(f"  best: sed -E -n 's/{r['left']}({r['target']}){r['right']}/\\1/p'\n")
