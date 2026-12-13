<!--
Source of the XREP user guide. docs.html is generated from this file:
everything inside <main> comes from here. Do not edit <main> in docs.html.

Syntax: normal Markdown (tables, {#id} and {: .class} after a heading or
paragraph, "Term" + ": definition" lists), plus:

    [TOC]                   a contents list of all ## headings with an {#id}

    ::: example ID          a live example; ID is a key in static/docs/examples.js
    opt: lhs                the option that "Open in XREP" switches on (optional)
    brd: user=              the static boundary for opt: static (optional)
    off: caption when the switch is off (Markdown, one paragraph)
    on: caption when the switch is on
    :::

    ::: figure
    src: static/docs/img/name.png   (.webm or .mp4 gives a video)
    alt: text for screen readers
    poster: image shown before a video loads (optional)
    caption: Markdown, one paragraph
    :::

A line in a ::: block that does not start with a key continues the line above it.
-->

# XREP docs

Select the text you want. XREP generates the regex that pulls it out.
{: .lead}

XREP makes a regular expression from an example. Paste some text, for example a log or the output of a command. Select the part you want. XREP gives you a `sed`, `grep` or Python patterns that extracts that part, also from other lines like it.

::: figure
src: static/docs/img/demo.webm
poster: static/docs/img/step-results.png
caption: Paste, select, generate.
:::

Every example on this page is live. Switch the option on and off, click the result cards, and see what each command prints for each line. The outputs come from real GNU `sed` and `grep`, not from a guess. Click **Open in XREP** on an example to try it in the tool.

[TOC]

## Quick start {#quick-start}

1. Paste your text into the box.
2. Select the value you want with the mouse. XREP shows your selection under the box.
3. Click **Generate**.
4. Copy a result. Try the **Best match** card first.
5. Run the command on your text, for example `journalctl -u sshd | sed -E -n '...'`.

::: figure
src: static/docs/img/step-select.png
alt: XREP with a log line in the box and the IP address selected
caption: Select the value. Here it is the IP address `10.0.0.5`.
:::

::: figure
src: static/docs/img/step-results.png
alt: XREP result cards after Generate
caption: After Generate, each card has a command. Click **copy** next to a card.
:::

Here is the same example, live. The selection is on line 1, but the commands also work on line 2, where the IP address is longer.

::: example quickstart
off: Three cards, three ways to find the same value. All of them print the IP address from both lines. The next part explains how the cards are different.
:::

## Read the results {#results}

XREP gives you several patterns, from strict to loose, because one line cannot tell XREP what changes on the other lines. Start with **Best match**. If a card prints nothing on some of your lines, try a looser card or use an [option](#which-option).

Learned from all lines
: Shows only when [Learn from all lines](#learn) is on. The pattern fits every line of the same kind in the box.

Best match
: The pattern with the least context and the most general shape that still finds your selection. Try this card first.

Pattern 1
: Strict. It uses the words on both sides of the value, and also the first and last word of the line.

Pattern 2
: Finds the value by position: it skips a number of words from the start of the line. Good for column output, like `df` or `ls -l`.

Pattern 3
: Replaces the value with `XXX` and prints every line. Use it to see what a pattern hits, or to [hide values](#mask).

Pattern 4
: Uses the nearest word before the value, and the exact length of the value.

Pattern 5
: Skips a number of characters from the start of the line. Good for output with fixed-width columns.

Pattern 6
: Loose. It takes anything between the word before and the word after the value.

## Which option do I need? {#which-option}

The options tell XREP what can change on your other lines. Find your problem in the left column.

| What you see | Use |
|---|---|
| The word before the value is different on other lines. | [LHS vary](#lhs) |
| The word after the value is different on other lines. | [RHS vary](#rhs) |
| A word is always there, but it is not next to the value. | [Static boundaries](#static) |
| The value has a different form on other lines, for example `10.0.0.5` and `192.168.1.20`. | [Δ-Target](#delta) |
| The box has many lines of the same kind, and you want the value from all of them. | [Learn from all lines](#learn) |
| Many lines match, but you want the value from one line only. | [LineNumber](#line) |
| You want a `grep` command, not `sed`. | [GNU Grep](#grep) |
| You write Python. | [Python mode](#python) |
| In Python, a word appears two times and you get the wrong value. | [Non-greedy](#nongreedy) |

::: figure
src: static/docs/img/options.png
alt: The row of option checkboxes in XREP
caption: The options are under the Generate button. Change an option, then click Generate again.
:::

## LHS vary {#lhs}

LHS means left-hand side: all the text before your selection. Turn on **LHS vary** when the text before the value changes from line to line. XREP then does not build the pattern on the left side. It uses the right side.

::: figure
src: static/docs/img/lhs-vary.mp4
alt: XREP screencast: select root, click Generate, Best match uses for and fails on line 3; turn on LHS vary, click Generate again, Best match uses from
caption: Best match uses `for` and gives `invalid` on line 3. With **LHS vary** on, it uses `from` and gives the user name on every line.
:::

::: example lhs
opt: lhs
off: Line 3 says `for invalid user test`, so the word after `for` is not the user name. Best match uses `for` and prints `invalid` on line 3. That is the wrong value.
on: With LHS vary, XREP does not use `for`. It uses `from`, on the right side, and all three lines print the user name. Click the other cards: they also print `test` on line 3 now.
:::

## RHS vary {#rhs}

RHS means right-hand side: all the text after your selection. Turn on **RHS vary** when the text after the value changes from line to line. XREP then stops the value at the next space and does not need the words after it.

::: example rhs
opt: rhs
off: The word after the disk name changes: `is`, `now`, `at`. Pattern 6 needs `is` after the name, so lines 2 and 3 print nothing.
on: With RHS vary, Pattern 6 takes everything up to the next space. All three lines work, also `nvme0n1`, which has a different form. The other cards still copy the form of `sda1`, so they miss line 3. You can fix that with [Δ-Target](#delta).
:::

You can use LHS vary and RHS vary together.
{: .note}

## Static boundaries {#static}

A static boundary is a word that you choose as the anchor. Use it when you know a word that is always on your lines, but XREP picks a different word. You can add up to four.

1. Select the value first.
2. Turn on **StaticBrd**.
3. Select the word that is always there, and click **Add**. The word shows as a badge.
4. Click **Generate**.

::: figure
src: static/docs/img/static.png
alt: StaticBrd on, with user= added as a static boundary
caption: `user=` added as a static boundary. **Clear** removes all of them.
:::

::: example static
opt: static
brd: user=
off: Pattern 1 uses the words around the value: `user=` before it and `action=` after it, and also `ts=` and `status=`. Line 3 has no `action=`, so it prints nothing.
on: You told XREP that `user=` is always there. Pattern 1 now uses only that word, and all three lines work.
:::

The static boundary cannot include the value itself. When StaticBrd is on, LHS vary and RHS vary are off, because you chose the anchors yourself.
{: .note}

## Δ-Target {#delta}

Turn on **Δ-Target** (delta target) when the value itself can look different on other lines: more digits, a longer name, a different form. Some cards copy the exact form of your selection. With Δ-Target, they take anything up to the next space.

::: example delta
opt: delta
off: Pattern 4 copies the exact form of `10.0.0.5`: two digits, a dot, then one digit at a time. `192.168.1.20` has a different form, so line 2 prints nothing.
on: With Δ-Target, Pattern 4 takes anything after `from` up to the next space. Both lines work.
:::

## Learn from all lines {#learn}

Usually XREP looks only at the line that has your selection. Turn on **Learn from all lines** when the box has many lines of the same kind, like a log file, and you want the value from all of them. XREP then compares all the lines and adds the **Learned from all lines** card.

::: example learn
opt: learn
off: You want the response size: `5123`. Best match looks only at line 1, where the size is a number. On line 3 the size is `-`, so Best match takes the number before it: `304`, the status code. That is the wrong value.
on: With Learn from all lines, XREP sees that the size can be a number or `-`. The Learned card prints the right value on every line, also `-` on line 3.
:::

Lines of a different kind do not stop it. XREP skips them and tells you which lines it skipped.

::: example learnskip
opt: learn
off: Best match uses the word after `for`. That fails on line 2 (`invalid`) and on line 3, a CRON line (`user`).
on: The Learned card prints the full user on line 2, `invalid user test`, and skips line 3 because it is a different kind of line. XREP says which line it skipped.
:::

When Learn from all lines is on, LineNumber is off, because the two options do opposite things.
{: .note}

## LineNumber {#line}

Turn on **LineNumber** when many lines match, but you want the value from one line only. XREP adds the line number to the `sed` command, so `sed` uses only that line. This is good for command output that always has the same lines in the same order. LineNumber is in POSIX mode only.

::: example line
opt: line
off: This is the output of `amixer get Master`. Lines 6 and 7 have the same form, so the command prints `65%` two times.
on: With LineNumber, the command starts with `6s/`: it runs only on line 6 and prints the value one time. That is what you want in a status bar.
:::

## GNU Grep {#grep}

Turn on **GNU Grep** to get `grep -E -o` commands, not `sed`. `grep -o` prints only the part of the line that matches. It is in POSIX mode only.

::: example grep
opt: grep
off: The cards give `sed` commands.
on: The cards give `grep` commands. `grep` has no way to keep only a part of the match, so it prints everything that matches. A card that uses a word next to the value prints that word too: Pattern 4 prints `from 10.0.0.5`. For `grep`, use Best match or Pattern 1. Patterns 3 and 6 stay `sed` commands.
:::

## Python mode and Non-greedy {#python}

Click **PYTHON** at the top of XREP to get Python code. The commands use `re.findall` on `TXT`, the text you want to search. The options are the same, but LineNumber and GNU Grep are not there.

::: example python
opt: python
off: POSIX mode gives `sed` commands.
on: Python mode gives `re.findall` code. Set `TXT` to your text, for example `TXT = open("auth.log").read()`.
:::

Some cards have more than one group. Then `re.findall` gives a list of tuples, and the first item of each tuple is your value. Best match gives plain strings.

### Non-greedy {#nongreedy}

In a regex, `.*` takes as much text as it can. So if the word before your value appears two times in a line, `.*from` goes to the last `from`, and you get the wrong value. Turn on **Non-greedy** to make it stop at the first one. Non-greedy is in Python mode only, because `sed` and `grep` do not have it.

::: example nongreedy
opt: nongreedy
off: The line has `from` two times. Pattern 4 goes to the last `from` and gives `10.0.0.9`. You selected `10.0.0.5`.
on: With Non-greedy, `.*?` stops at the first `from`, and Pattern 4 gives `10.0.0.5`. The second item in the tuple is an inner group. Ignore it.
:::

## Hide values in a log {#mask}

Pattern 3 does not extract. It prints every line and replaces the value with `XXX` where the pattern matches. Use it for two things. First, to see which lines a pattern hits before you trust it. Second, to hide user names or addresses before you share a log.

::: example mask
off: Lines 1 and 3 have `XXX` in place of the user. Line 2 is a different kind of line, so it stays as it is. Pattern 3 also changes the spaces around the anchor words.
:::

## Limits and problems {#limits}

### The cards are empty or say non_useful_pattern

XREP does not generate a pattern for a selection longer than 50 characters. Select a shorter value. A card can also be empty when it does not fit the options, for example the Learned card when Learn from all lines is off.

### The command works on one line but not on the others

Your other lines are different from the line you selected. Look at the [options table](#which-option). If the box has many lines of the same kind, try [Learn from all lines](#learn).

### The command gives the wrong value

Run it with Pattern 3 to see what it hits. If an anchor word appears two times in the line, use [a static boundary](#static) that appears one time, or [Non-greedy](#nongreedy) in Python.

### A quote in my text breaks the command

The `sed` command is in single quotes. If your text has a single quote (`'`), the command breaks. XREP does not fix this yet. Select a value without a quote nearby, or change the quote by hand.

### "Starting the Python engine..." stays on the page

The first time you open XREP, your browser downloads the Python engine, a few megabytes. After that, the browser keeps it, and XREP starts quickly. If the message stays, check your connection and reload the page.

## How XREP works {#more}

<!-- Placeholder links: both posts are drafts. They work after the posts go live. -->

To know what happens inside XREP, read the two articles about it:

- [Build your own regex generator, part 1](https://b3nsh4.com/blog/2026/build-your-own-regex-generator/): regex syntax, capture groups and the target model.
- [Build your own regex generator, part 2](https://b3nsh4.com/blog/2026/build-your-own-regex-generator-part-2/): the algorithms behind each card.

The code is on [GitHub](https://github.com/b3nsh4/XREP).
