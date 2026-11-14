"""Learning a pattern from every line, not just the selected one.

The rest of XREP reads a selection as "this text, in this line". This module
reads it as "this field, on every line like this one", and uses the other lines
in the textarea as extra examples. It is the same idea Gordon Plotkin formalised
for logical terms in 1970 (least general generalization, also called
anti-unification): keep everything the examples share, and replace only what
differs with the narrowest thing that covers every example. Here a constant is
a literal and a variable is a character class.

Steps:
  1. Tokenize every line into runs (digits, lower, upper, whitespace, single
     punctuation). The selection boundaries are always token boundaries.
  2. Align each other line to the selected line with a weighted longest common
     subsequence, the alignment diff uses (equal tokens score high, tokens of
     the same class score a little, so 12 still lines up with 1). Lines that
     share too little, or lose the tokens right next to the target, sit out.
  3. A token of the selected line that lines up in every remaining line is a
     constant. The stretches between constants are variable gaps; for each line
     we know exactly what text sits in each gap, the target gap included.
  4. Generalize each gap from all its values (idea 1). For the target: one
     shared shape -> that shape, repeats folded; values enclosed by the same
     punctuation and disagreeing in shape -> everything up to the closing
     character, e.g. "([^"]*)" (idea 3); two short shapes -> alternation;
     otherwise climb a class ladder ([0-9] < [0-9a-f] < [a-z] < [A-Za-z] <
     [0-9A-Za-z] < [^ ] < .) only as far as the values force.
  5. Anchor on constants (idea 2): a word that is the same on every line, never
     a value that just happens to be unique in one line. Try the least context
     first and keep the first pattern that pulls the right value out of every
     participating line.
  6. If no pattern fits all lines at once, add lines one at a time, most
     similar first, and keep a line only if a pattern still fits. Lines of a
     different kind (a CRON entry among sshd entries) drop out this way.

Self-contained demo: python3 learn_lines.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from period_repeats import compress  # noqa: E402
from unique_anchor import render  # noqa: E402

TOKEN = re.compile(r"[0-9]+|[a-z]+|[A-Z]+|\s+|.")
MAX_LINES = 100        # lines considered, including the selected one
MIN_SIMILARITY = 0.3   # share of the selected line another line must repeat exactly


# ---------- 1. tokens ----------
# Every line gets an empty token at each end. It lines up with whitespace, so
# "status=ok" at the end of one line still matches "status=failed reason=..."
# in another.

def line_tokens(line, cuts=()):
    """[(start, end, text)] with sentinels; token boundaries forced at cuts."""
    toks, edges = [(0, 0, "")], [0, *cuts, len(line)]
    for lo, hi in zip(edges, edges[1:]):
        for m in TOKEN.finditer(line, lo, hi):
            toks.append((m.start(), m.end(), m.group()))
    return toks + [(len(line), len(line), "")]


def tokenize(line, start, end):
    """Returns (tokens, index of first target token, index after last)."""
    toks = line_tokens(line, (start, end))
    ts = next(i for i, t in enumerate(toks) if t[2] and t[0] >= start)
    te = next(i for i, t in enumerate(toks) if t[0] >= end and (t[2] or i == len(toks) - 1))
    return toks, ts, te


def key(text):
    return " " if not text.strip() else text  # whitespace and the line-end sentinel


def weight(text):
    return 1 if not text.strip() else 3


def klass(text):
    return "d" if text.isdigit() else "l" if text.islower() else "u" if text.isupper() else None


# ---------- 2. alignment ----------

def align(a, b, skip=range(0)):
    """Weighted LCS of tokens. Equal tokens score most, different tokens of
    the same class (12 and 1, root and admin) score just enough to break
    ties. Tokens of a in skip
    (the target, which varies by definition) never score. Returns
    {index in a: (index in b, exact)}. On ties it skips tokens of b first,
    which keeps a variable gap whole ('invalid user test') instead of
    splitting it at an arbitrary space."""
    ka, kb = [key(t[2]) for t in a], [key(t[2]) for t in b]
    ca, cb = [klass(t[2]) for t in a], [klass(t[2]) for t in b]

    def score(i, j):
        # integers so ties compare exactly; class matches only break ties
        if i in skip:
            return 0
        if ka[i] == kb[j]:
            if ka[i] != " ":
                return 30
            end_a, end_b = not a[i][2], not b[j][2]
            if end_a and end_b:
                return 7    # line end to line end
            if end_a:
                return 5    # our line end to a space in the middle of theirs
            return 10       # space to space, or our space to their line end
        return 1 if ca[i] and ca[i] == cb[j] else 0

    n, m = len(ka), len(kb)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        row, prev = dp[i], dp[i - 1]
        for j in range(1, m + 1):
            sc = score(i - 1, j - 1)
            row[j] = max(prev[j], row[j - 1], prev[j - 1] + sc if sc else 0)
    pairs, i, j = {}, n, m
    while i and j:
        sc = score(i - 1, j - 1)
        if sc and dp[i][j] == dp[i - 1][j - 1] + sc:
            pairs[i - 1] = (j - 1, ka[i - 1] == kb[j - 1])
            i, j = i - 1, j - 1
        elif dp[i][j - 1] >= dp[i - 1][j]:
            j -= 1
        else:
            i -= 1
    return pairs


# ---------- 4. generalization ----------

def shape_tokens(value):
    out = []
    for t in TOKEN.findall(value):
        if t.isdigit():
            out.append("[0-9]+")
        elif t.isspace():
            out.append("\\s+")
        elif t.islower():
            out.append("[a-z]+")
        elif t.isupper():
            out.append("[A-Z]+")
        else:
            out.append(render(t))
    return out


def ladder(values):
    """Narrowest class that covers every value."""
    q = "*" if "" in values else "+"
    chars = set("".join(values))
    digits, lower, upper = set("0123456789"), set("abcdefghijklmnopqrstuvwxyz"), set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    if chars <= digits:
        return "[0-9]" + q
    if chars <= digits | set("abcdef") and chars & digits and chars - digits:
        return "[0-9a-f]" + q
    if chars <= lower:
        return "[a-z]" + q
    if chars <= lower | upper:
        return "[A-Za-z]" + q
    if chars <= digits | lower | upper:
        return "[0-9A-Za-z]" + q
    if not any(c.isspace() for c in chars):
        return "[^ ]" + q
    return ".*" if q == "*" else ".+"


def stop_class(c):
    """[^c]* for a closing character c, written so both ERE and Python read it."""
    return "[^" + c + "]*" if c != "\\" else None


def generalize(values, target=False, before=None, after=None):
    """Least general pattern covering every value of one gap.
    Returns (regex, rule). Only the target may contain groups: a group before
    the target would shift sed's \\1."""
    if not target and len(set(values)) == 1:
        return render(values[0]), "constant"
    shapes = {tuple(shape_tokens(v)) for v in values}
    if len(shapes) == 1 and "" not in values:
        toks = list(next(iter(shapes)))
        if target:  # the user marked it as the value, so a shape even if it never changed
            return compress(toks)[0], "same shape"
        return "".join(toks), "same shape"
    if target:
        enclosed = before and after and not before.isalnum() and not after.isalnum() \
            and not after.isspace() and after not in values and stop_class(after)
        if enclosed and not any(after in v for v in values):
            return stop_class(after), "up to " + repr(after)
        if len(shapes) == 2 and "" not in values and all(len(s) <= 3 for s in shapes):
            return "(" + "|".join(sorted("".join(s) for s in shapes)) + ")", "either shape"
    return ladder(values), "class ladder"


# ---------- the whole thing ----------

def build(lines, used, toks, ts, te, maps, tok_cache):
    """Steps 3-5 for a fixed set of lines. Returns a result dict or None."""
    # 3. constants: equal in every used line (target tokens never count)
    const = [k for k in range(len(toks)) if not ts <= k < te
             and all(k in maps[i] and maps[i][k][1] for i in used)]

    def span_text(i, a, b):
        """Text of line i between constant a and constant b (None = line edge)."""
        ot, mp = tok_cache[i], maps[i]
        lo = ot[mp[a][0]][1] if a is not None else 0
        hi = ot[mp[b][0]][0] if b is not None else len(lines[i])
        return lines[i][lo:hi]

    # the selected line as a sequence: gap, constant, gap, constant, ..., gap.
    # The target's neighbours are equal in every used line, so they are
    # constants and the target is exactly one gap.
    L, R = ts - 1, te
    full = []
    for a, b in zip([None] + const, const + [None]):
        if (a, b) == (L, R):
            full.append(("t", a, b))
        elif any(span_text(i, a, b) for i in used):
            full.append(("g", a, b))
        if b is not None:
            full.append(("c", b))

    # 4. generalize the target from every line
    ti = next(n for n, e in enumerate(full) if e[0] == "t")
    values = {i: span_text(i, L, R) for i in used}
    before, after = toks[L][2][-1:] or None, toks[R][2][:1] or None
    target_re, rule = generalize(list(values.values()), True, before, after)

    def piece(e):
        if e[0] == "g":
            return generalize([span_text(i, e[1], e[2]) for i in used])[0]
        texts = {tok_cache[i][maps[i][e[1]][0]][2] for i in used}
        if all(not t.strip() for t in texts):  # whitespace and/or line end
            return "\\s+" if "" not in texts else "" if texts == {""} else "\\s*"
        return render(toks[e[1]][2])

    def is_anchor(e):
        return e[0] == "c" and toks[e[1]][2].strip()

    # 5. least context first; a left side starts on a constant word or the line start
    lefts = [n for n in range(ti - 1, -1, -1) if is_anchor(full[n])] + [0]
    rights = [ti + 1] + [n + 1 for n in range(ti + 1, len(full)) if is_anchor(full[n])] + [len(full)]
    cands = sorted({(ti - lo + hi - ti, lo, hi) for lo in lefts for hi in rights})
    for _, lo, hi in cands:
        left = ("^" if lo == 0 else "^.*") + "".join(piece(e) for e in full[lo:ti])
        right = "".join(piece(e) for e in full[ti + 1:hi]) + ("$" if hi == len(full) else ".*$")
        rx = re.compile(left + "(" + target_re + ")" + right)
        if all((m := rx.match(lines[i])) and m.group(1) == values[i] for i in used):
            return dict(left=left, target=target_re, right=right, rule=rule,
                        values=[values[i] for i in used])
    return None


def learn(lines, sel, start, end):
    """lines: all lines; sel: index of the selected line; start/end: selection
    span in that line (end exclusive). Returns a dict or None:
      left, target, right   regex pieces; the target is group 1
      used, considered      how many lines it learned from / looked at
      skipped               indexes of lines left out
      values                the value it expects from each used line
      rule                  how the target was generalized
    """
    line = lines[sel]
    if not line[start:end].strip():
        return None
    toks, ts, te = tokenize(line, start, end)
    others = [i for i, l in enumerate(lines) if i != sel and l.strip()][:MAX_LINES - 1]
    total = sum(weight(t[2]) for t in toks)

    # 2. align every other line; keep the ones that share enough and keep the
    # target's neighbours, most similar first
    maps, tok_cache = {sel: {k: (k, True) for k in range(len(toks))}}, {sel: toks}
    ranked = []
    for i in others:
        ot = line_tokens(lines[i])
        pairs = align(toks, ot, range(ts, te))
        same = sum(weight(toks[a][2]) for a, (_, exact) in pairs.items() if exact) / total
        neighbours = all(k in pairs and pairs[k][1] for k in (ts - 1, te))
        if same >= MIN_SIMILARITY and neighbours:
            maps[i], tok_cache[i] = pairs, ot
            ranked.append((-same, i))
    candidates = [i for _, i in sorted(ranked)]

    # 3-5 on all candidates at once; 6. otherwise grow the set one line at a time
    used = [sel] + candidates
    res = build(lines, used, toks, ts, te, maps, tok_cache) if candidates else None
    if res is None:
        used, res = [sel], None
        for i in candidates:
            trial = build(lines, used + [i], toks, ts, te, maps, tok_cache)
            if trial:
                used, res = used + [i], trial
    if res is None:
        return None
    res.update(used=len(used), considered=1 + len(others),
               skipped=sorted(i for i in others if i not in used))
    return res


if __name__ == "__main__":
    nginx = [
        '10.0.0.5 - - [14/Nov/2026:10:22:01 +0000] "GET /index.html HTTP/1.1" 200 5123 "-" "curl/8.4.0"',
        '192.168.1.20 - - [14/Nov/2026:10:22:07 +0000] "GET /favicon.ico HTTP/1.1" 304 - "-" "Mozilla/5.0"',
        '10.0.0.9 - - [14/Nov/2026:10:23:15 +0000] "POST /api/v1/login HTTP/1.1" 401 87 "https://example.com/" "Wget/1.21 (linux-gnu)"',
    ]
    syslog = [
        "Nov 14 10:22:01 myhost sshd[1234]: Failed password for root from 10.0.0.5 port 52144 ssh2",
        "Nov 14 10:22:07 myhost sshd[987]: Failed password for admin from 192.168.1.20 port 40022 ssh2",
        "Nov 14 10:22:09 myhost CRON[4410]: pam_unix(cron:session): session opened for user root",
        "Nov 14 10:23:15 myhost sshd[45012]: Failed password for invalid user test from 10.0.0.9 port 4022 ssh2",
    ]
    for lines, target in [(nginx, "5123"), (nginx, "curl/8.4.0"), (nginx, "10.0.0.5"),
                          (syslog, "root"), (syslog, "1234")]:
        s = lines[0].index(target)
        r = learn(lines, 0, s, s + len(target))
        print(f"selected {target!r} on line 1")
        print(f"  learned from {r['used']} of {r['considered']} lines, skipped {[i + 1 for i in r['skipped']]}")
        print(f"  values {r['values']}   target rule: {r['rule']}")
        print(f"  sed -E -n 's/{r['left']}({r['target']}){r['right']}/\\1/p'\n")
