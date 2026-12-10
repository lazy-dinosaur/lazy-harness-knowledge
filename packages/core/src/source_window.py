"""Section window for documents whose whole source does not fit the writer input budget (#74 follow-up, user option A 2026-11-14).

The text is never rewritten or summarised: a window is a set of ORIGINAL lines (with their original line numbers), chosen at
heading boundaries. Candidates go from the widest section that contains the unit down to the narrowest; the caller takes
the first one that fits. Every window keeps the document preamble (lines before the first second-level heading), the
heading chain above the unit, and the unit's own lines, so the unit keeps the context it inherits.
"""
import re

HEADING = re.compile(r'^(#{1,6})\s')
GAP = '…'


def headings(lines):
    """[(line_no, level)] for markdown headings (1-based line numbers)."""
    return [(n, len(m.group(1))) for n, line in enumerate(lines, 1) if (m := HEADING.match(line))]


def _section_end(heads, start, level, total):
    for n, lv in heads:
        if n > start and lv <= level:
            return n - 1
    return total


def candidates(source, ranges):
    """Sorted line-number lists, widest first. Empty when the document has no usable heading structure."""
    lines = source.splitlines(); total = len(lines); heads = headings(lines)
    if not heads or not ranges:
        return []
    first, last = min(a for a, _ in ranges), max(z for _, z in ranges)
    unit = {n for a, z in ranges for n in range(a, z + 1)}
    second = next((n for n, lv in heads if lv >= 2), None)
    preamble = set(range(1, second)) if second else set()
    # heading chain: for each level, the nearest heading above the unit at that level (only shallower ones stay in the chain)
    chain, depth = [], 7
    for n, lv in reversed([h for h in heads if h[0] <= first]):
        if lv < depth:
            chain.append((n, lv)); depth = lv
    chain.reverse()  # outermost first
    out = []
    for n, lv in chain:
        if lv < 2:
            continue  # a level-1 section is the whole document
        end = _section_end(heads, n, lv, total)
        if end < last:
            continue  # the unit crosses this section's end: not a containing section
        keep = preamble | {h for h, _ in chain} | set(range(n, end + 1)) | unit
        out.append(sorted(keep))
    out.append(sorted(preamble | {h for h, _ in chain} | unit))  # narrowest: heading chain + the unit itself
    seen, uniq = set(), []
    for c in out:
        key = tuple(c)
        if key not in seen:
            seen.add(key); uniq.append(c)
    return uniq


def render(source, keep):
    """(numbered, raw, spans): only the kept original lines, original numbers, a GAP line where lines are omitted."""
    lines = source.splitlines(); numbered, raw, spans, prev = [], [], [], 0
    for n in keep:
        if n != prev + 1:
            numbered.append(GAP); raw.append(GAP)
            spans.append([n, n])
        elif spans:
            spans[-1][1] = n
        else:
            spans.append([n, n])
        numbered.append(f'{n}: {lines[n - 1]}'); raw.append(lines[n - 1]); prev = n
    if prev < len(lines):
        numbered.append(GAP); raw.append(GAP)
    return '\n'.join(numbered), '\n'.join(raw), spans
