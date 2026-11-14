"""Choosing a boundary (anchor) by uniqueness.

To pull a target out of a line, the pattern needs something next to the target
that it can lock onto. XREP's original rule took the nearest word and shortened
it to its first 3 characters plus a length (received, -> rec.{6}). That is a
fixed guess. What an anchor really needs is to be unique in the line: if it
occurs once, a greedy .* in front of it can only land in one place.

So: start with the nearest unit of context and keep adding whole words, nearest
first, until the anchor text occurs exactly once in the line.

A "unit" is a run of non-space characters. If the target is glued to the text
before it (sshd[1234), the glued part "sshd[" is the first unit.

Self-contained: python3 unique_anchor.py
"""
import re

META = set('.[]{}()\\*+?|^$/"')


def occurrences(line, text):
    """Overlapping count of text in line."""
    n, i = 0, line.find(text)
    while i != -1:
        n += 1
        i = line.find(text, i + 1)
    return n


def render(text):
    """Literal text -> regex: escape metacharacters, any whitespace run -> \\s+."""
    out = []
    for chunk in re.split(r"(\s+)", text):
        if chunk.isspace():
            out.append("\\s+")
        else:
            out.append("".join("\\" + c if c in META else c for c in chunk))
    return "".join(out)


def left_anchor(line, start):
    """Smallest run of whole units ending just before the target (ignoring the
    whitespace right next to it) that is unique in the line.
    Returns (anchor_text, gap) where gap is the whitespace between anchor and
    target; anchor_text is '' when there is nothing on the left."""
    left = line[:start]
    body = left.rstrip()
    gap = left[len(body):]
    if not body:
        return "", gap
    starts = [m.start() for m in re.finditer(r"\S+", body)][::-1]  # nearest unit first
    for s in starts:
        anchor = body[s:]
        if occurrences(line, anchor) == 1:
            return anchor, gap
    return body, gap  # nothing unique: use everything to the left


def right_anchor(line, end):
    """Mirror image of left_anchor; end is one past the last target character."""
    right = line[end:]
    body = right.lstrip()
    gap = right[:len(right) - len(body)]
    if not body:
        return "", gap
    ends = [m.end() for m in re.finditer(r"\S+", body)]
    for e in ends:
        anchor = body[:e]
        if occurrences(line, anchor) == 1:
            return anchor, gap
    return body, gap


def three_char_rule(word):
    """XREP's original anchor rule, for comparison."""
    if len(word) > 4:
        return render(word[:3]) + ".{" + str(len(word) - 3) + "}"
    return render(word)


if __name__ == "__main__":
    cases = [
        ("2 packets transmitted, 1 received, 50% packet loss, time 1001ms", "50%"),
        ("Nov 14 10:22:01 myhost sshd[1234]: Failed password for root", "1234"),
        ("user=alice id=1 user=bob id=2", "1"),
    ]
    for line, target in cases:
        s = line.index(target)
        anchor, gap = left_anchor(line, s)
        old = three_char_rule(line[:s].split()[-1])
        sp = "\\s+" if gap else ""
        grab = "([^\\s\\]]+)"  # same capture for both, so only the anchor differs
        old_got = re.match(".*" + old + sp + grab, line).group(1)
        new_got = re.match(".*" + render(anchor) + sp + grab, line).group(1)
        print(line)
        print(f"   target {target!r}")
        print(f"   3-char rule  .*{old + sp + grab:30} -> {old_got!r}")
        print(f"   unique       .*{render(anchor) + sp + grab:30} -> {new_got!r}")
