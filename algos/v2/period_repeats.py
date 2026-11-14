"""Repeat detection by finding the period of a token sequence.

XREP turns a selection into a list of tokens, e.g. "10.0.0.5" becomes
    ['[0-9]+', '\\.', '[0-9]', '\\.', '[0-9]', '\\.', '[0-9]']
and then folds repeats into (unit){k}. The original fold paired neighbouring
tokens two at a time, so a repeat that started at an odd position was missed.

This version, for every start position i, runs the KMP prefix function over
tokens[i:]. For a prefix of length L the smallest period is p = L - pi[L-1], and
if L is a multiple of p the prefix is the unit tokens[i:i+p] repeated L/p times.
It takes the longest such repeat (biggest saving), emits (unit){k}, and moves on.

Two refinements make it useful for regex:
  * tokens are compared by class, ignoring the '+' quantifier, so '[0-9]' and
    '[0-9]+' count as the same unit; the emitted unit uses '+' wherever any copy
    had it. That is what lets 10.0.0.5 cover 192.168.1.1 too.
  * tokens right after a repeat that match the start of the unit are folded
    into the same generalised form (the trailing '5' in 10.0.0.5).

Self-contained: python3 period_repeats.py
"""


def base(tok):
    """Class of a token with its '+' quantifier stripped."""
    return tok[:-1] if tok.endswith("+") and not tok.endswith("\\+") else tok


def prefix_function(seq):
    """Standard KMP prefix function: pi[j] = length of the longest proper
    prefix of seq[:j+1] that is also a suffix of it."""
    pi = [0] * len(seq)
    for j in range(1, len(seq)):
        k = pi[j - 1]
        while k and seq[j] != seq[k]:
            k = pi[k - 1]
        if seq[j] == seq[k]:
            k += 1
        pi[j] = k
    return pi


def best_repeat_at(tokens, i):
    """Longest (period, count) repeat starting at i, or None.
    Units must be at least 2 tokens; single-token runs are already 'x+'."""
    rest = [base(t) for t in tokens[i:]]
    pi = prefix_function(rest)
    best = None
    for L in range(4, len(rest) + 1):
        p = L - pi[L - 1]
        if p >= 2 and L % p == 0 and L // p >= 2:
            saving = L - p
            if best is None or saving > best[2]:
                best = (p, L // p, saving)
    return best and best[:2]


def merge_unit(copies):
    """Combine the copies of a unit position by position: use 'x+' if any copy had it."""
    unit = []
    for column in zip(*copies):
        unit.append(next((t for t in column if t != base(t)), column[0]))
    return unit


def compress(tokens):
    """Returns (regex string, number of capture groups it contains)."""
    out, groups, i = [], 0, 0
    while i < len(tokens):
        rep = best_repeat_at(tokens, i)
        if not rep:
            out.append(tokens[i])
            i += 1
            continue
        p, k = rep
        copies = [tokens[i + c * p: i + (c + 1) * p] for c in range(k)]
        unit = merge_unit(copies)
        out.append("(" + "".join(unit) + "){" + str(k) + "}")
        groups += 1
        i += p * k
        # tail: tokens that match the start of the unit take its generalised form
        j = 0
        while j < p - 1 and i < len(tokens) and base(tokens[i]) == base(unit[j]):
            out.append(unit[j])
            i += 1
            j += 1
    return "".join(out), groups


def pairwise_compress(tokens):
    """The original 2021 approach, kept for comparison: pair tokens two at a
    time and group equal neighbouring pairs."""
    from itertools import groupby
    pairs = [tuple(tokens[n:n + 2]) for n in range(0, len(tokens), 2)]
    out = ""
    for pair, run in groupby(pairs):
        k = len(list(run))
        out += "(" + "".join(pair) + "){" + str(k) + "}" if k > 1 else "".join(pair)
    return out


if __name__ == "__main__":
    examples = {
        "10.0.0.5": ['[0-9]+', '\\.', '[0-9]', '\\.', '[0-9]', '\\.', '[0-9]'],
        "10:22:01": ['[0-9]+', ':', '[0-9]+', ':', '[0-9]+'],
        "x-ab-cd-ef": ['[a-z]', '\\-', '[a-z]+', '\\-', '[a-z]+', '\\-', '[a-z]+'],
        "a1b2c3": ['[a-z]', '[0-9]', '[a-z]', '[0-9]', '[a-z]', '[0-9]'],
    }
    for text, toks in examples.items():
        print(f"{text:12} pairwise: {pairwise_compress(toks):34} period: {compress(toks)[0]}")
