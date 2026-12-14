"""#69 fragment duplicate cleanup — candidate pairs and code gates (user option A, 2026-12-10). No model call here.

Digestion keeps a near-duplicate add and flags it `possible_duplicate` (contra06). This module pairs each flagged fragment
with its nearest fragment under the same domain and subject, then drops pairs that cannot be the same claim:
  - code gate: both sentences carry code-like tokens (`code`, ALLCAPS types, numbers) and neither set contains the other
    (e.g. GLOBAL vs NOTICE: similar wording, different facts);
  - a shared source line is recorded on the pair (same_line) but is not a reason to drop it: one line can be split into
    separate claims, but two units extracted from one line can also be the same claim.
The remaining pairs go to a strict same / contains / different judgement (later step, user-labelled first).
"""
import math, re

BACKTICK = re.compile(r'`([^`]+)`')
ALLCAPS = re.compile(r'(?<![A-Za-z0-9_])([A-Z][A-Z0-9_]{1,})(?![A-Za-z0-9_])')
NUMBER = re.compile(r'(?<![A-Za-z0-9_.])(\d+(?:\.\d+)?)(?![A-Za-z0-9_])')
OPERATORS = {'IF', 'THEN', 'AND', 'OR', 'EVEN', 'EXCEPT', 'WHEN', 'BEFORE', 'AFTER', 'BECAUSE', 'NOT'}


def code_tokens(text):
    tokens = set(BACKTICK.findall(text))
    plain = BACKTICK.sub(' ', text)
    tokens |= {t for t in ALLCAPS.findall(plain) if t not in OPERATORS}
    tokens |= set(NUMBER.findall(plain))
    return tokens


def code_gate(a, b):
    """True when the pair may still be the same claim; False when their code-like tokens contradict."""
    ta, tb = code_tokens(a), code_tokens(b)
    return not (ta and tb and not (ta <= tb or tb <= ta))


def same_line_split(refs_a, refs_b):
    la, lb = sorted(refs_a or []), sorted(refs_b or [])
    return bool(la) and la == lb


def cosine(u, v):
    if not u or not v or len(u) != len(v):
        return None
    nu = math.sqrt(sum(x * x for x in u)); nv = math.sqrt(sum(x * x for x in v))
    return sum(x * y for x, y in zip(u, v)) / (nu * nv) if nu and nv else None


def candidates(fragments):
    """fragments: [{id, domain, subject, text, flagged, refs, vector}] -> (pairs, excluded).

    pairs: [{a, b, similarity}] one per flagged fragment (nearest same-domain same-subject fragment), deduplicated.
    excluded: [{a, b, similarity, same_line, reason}] where reason is 'code'.
    """
    groups = {}
    for f in fragments:
        groups.setdefault((f['domain'], f['subject']), []).append(f)
    pairs, excluded, seen = [], [], set()
    for f in fragments:
        if not f.get('flagged'):
            continue
        others = [o for o in groups[(f['domain'], f['subject'])] if o['id'] != f['id']]
        scored = [(cosine(f.get('vector'), o.get('vector')), o) for o in others]
        scored = [(s, o) for s, o in scored if s is not None]
        if not scored:
            continue
        sim, other = max(scored, key=lambda x: x[0])
        key = tuple(sorted((f['id'], other['id'])))
        if key in seen:
            continue
        seen.add(key)
        row = {'a': f['id'], 'b': other['id'], 'similarity': round(sim, 4)}
        # first replay on p2-s7-3: same-line pairs held near-identical sentences too (two units extracted from one line),
        # so a shared source line is only recorded on the pair, never a reason to drop it.
        row['same_line'] = same_line_split(f.get('refs'), other.get('refs'))
        if not code_gate(f['text'], other['text']):
            excluded.append({**row, 'reason': 'code'})
        else:
            pairs.append(row)
    return pairs, excluded
