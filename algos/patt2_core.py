# pattern-2: positional. Skip N whole words from the start of the line, then any
# characters of a partly-skipped word, then capture the target.
#   ^\s*([^ ]+\s+){N}.{K}(target)
# N counts words, not space characters, so runs of spaces (df, ls -l) don't
# throw the count off.

import re


def pat_2_ready(pre_boundary, pyre):
	"""Returns (lead, group_number_of_target)."""
	words_before = len(re.findall(r"\S+\s+", pre_boundary))  # whole words + their spaces
	partial = len(re.search(r"\S*$", pre_boundary).group())  # chars of the word the target starts inside
	lead = "^\\s*"
	grp = "1"
	if words_before:
		# Python can use a non-capturing group so findall returns just the target
		lead += ("(?:[^ ]+\\s+)" if pyre else "([^ ]+\\s+)") + "{" + str(words_before) + "}"
		if not pyre:
			grp = "2"
	if partial:
		lead += ".{" + str(partial) + "}"
	return lead, grp
