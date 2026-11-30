"""#78 (user "a로 가자"): per-case rules listed on one line are split at extraction; a sub-line unit keeps its lead-in."""
import offline_guard  # noqa: F401
import unittest

import place_write as w

LINE = '  - derive visibility from room type: `A`/`B` wide minus exclusions; base `C` by owner only; custom `C` by people; `D`/`E` by participants'
TEXT = '# Doc\n- Must:\n' + LINE + '\n'


class Fake:
    def __init__(self, answer): self.answer = answer; self.calls = []
    def worker(self, role, packet):
        self.calls.append((role, packet)); return self.answer


def unit(content, n=3):
    return {'content': content, 'source_ranges': [[n, n]], 'target_expression': 'room'}


class Enumeration(unittest.TestCase):
    def test_flag_counts_top_level_segments_only(self):
        self.assertTrue(w.enumeration_unsplit(unit(LINE.strip())))
        self.assertFalse(w.enumeration_unsplit(unit('a; b')))
        self.assertEqual(len(w.enumeration_segments('x `a;b;c` y; z')), 2)

    def test_judge_items_marks_the_flag(self):
        items = w.judge_items({'items': [{'content': LINE.strip(), 'source_ranges': [[3, 3]], 'target_expression': 'room'}]}, TEXT)
        self.assertTrue(items[0].get('enumeration_unsplit'))

    def test_resplit_replaces_with_clean_units(self):
        parts = ['`A`/`B` wide minus exclusions', 'base `C` by owner only', 'custom `C` by people', '`D`/`E` by participants']
        fake = Fake({'items': [{'content': p, 'source_ranges': [[3, 3]], 'target_expression': 'room'} for p in parts]})
        flagged = dict(unit(LINE.strip()), enumeration_unsplit=True)
        out = w.resplit_enumerations(fake, 'k', TEXT, [flagged], origin='v1-document', migration=True)
        self.assertEqual([x['content'] for x in out], parts)
        self.assertIn('feedback', fake.calls[0][1]['context'])
        led = w.inherit_inline_lead(out[1], TEXT)
        self.assertIn({'line': 3, 'quote': '- derive visibility from room type:'}, led['inherited_context'])

    def test_resplit_keeps_original_when_answer_is_not_clean(self):
        fake = Fake({'items': [{'content': LINE.strip(), 'source_ranges': [[3, 3]], 'target_expression': 'room'}]})
        flagged = dict(unit(LINE.strip()), enumeration_unsplit=True)
        out = w.resplit_enumerations(fake, 'k', TEXT, [flagged], origin='v1-document', migration=True)
        self.assertEqual(len(out), 1); self.assertTrue(out[0]['enumeration_unsplit']); self.assertFalse(out[0]['resplit_attempt']['accepted'])

    def test_inline_lead_only_for_sub_line_units(self):
        whole = unit(LINE.strip())
        self.assertNotIn('inherited_context', w.inherit_inline_lead(whole, TEXT))


if __name__ == '__main__':
    unittest.main()
