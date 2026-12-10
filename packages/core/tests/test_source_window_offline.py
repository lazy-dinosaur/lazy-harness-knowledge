"""#74 follow-up (user option A): a source over the writer budget is sent as an original-line section window."""
import offline_guard  # noqa: F401
import json, unittest

import source_window as sw
import writer_worker as ww


def doc():
    lines = ['# 문서 제목', '머리말 한 줄.']
    for k in range(1, 5):
        lines.append(f'## 섹션 {k}')
        lines.append(f'### 항목 {k}')
        lines += [f'섹션 {k}의 규칙 {j}: ' + '가' * 120 for j in range(40)]
    return '\n'.join(lines) + '\n'


def packet(source, line):
    return {'source': source, 'unit': {'content': source.splitlines()[line - 1], 'target_expression': '섹션', 'source_ranges': [[line, line]]},
            'chosen_domain': {'name': '도메인', 'description': '설명', 'aliases': []},
            'chosen_subject': {'name': '주어', 'description': '설명', 'aliases': []}}


class SourceWindow(unittest.TestCase):
    def test_candidates_keep_preamble_chain_and_unit(self):
        src = doc(); unit_line = 2 + 42 * 2 + 10  # inside section 3
        cands = sw.candidates(src, [[unit_line, unit_line]])
        self.assertGreaterEqual(len(cands), 2)
        widest, narrowest = cands[0], cands[-1]
        for c in (widest, narrowest):
            self.assertIn(1, c); self.assertIn(2, c); self.assertIn(unit_line, c)
        self.assertTrue(len(widest) > len(narrowest))
        lines = src.splitlines()
        self.assertTrue(all('섹션 1의' not in lines[n - 1] for n in widest))  # another section is not in the window

    def test_render_keeps_original_numbers_and_marks_gaps(self):
        numbered, raw, spans = sw.render('a\nb\nc\nd\ne\n', [1, 2, 4])
        self.assertEqual(numbered.splitlines(), ['1: a', '2: b', sw.GAP, '4: d', sw.GAP])
        self.assertEqual(spans, [[1, 2], [4, 4]])

    def test_small_source_is_unchanged(self):
        src = doc(); req = ww.build_request('write', packet(src, 50), 10 ** 7)
        data = json.loads(req['context']['messages'][0]['content'])['data']
        self.assertNotIn('source_window', data); self.assertEqual(data['source_raw'], src)

    def test_over_budget_source_is_sent_as_a_window(self):
        src = doc(); line = 2 + 42 * 2 + 10
        full = ww.build_request('write', packet(src, line), 10 ** 7)
        size = len((full['context']['systemPrompt'] + full['context']['messages'][0]['content']).encode())
        req = ww.build_request('write', packet(src, line), size - 5000)
        data = json.loads(req['context']['messages'][0]['content'])['data']
        self.assertEqual(data['source_window']['mode'], 'section')
        self.assertIn(f'{line}: ', data['source'])
        self.assertNotIn('섹션 1의 규칙', data['source'])
        self.assertEqual(req['sourceBinding'], full['sourceBinding'])  # still bound to the whole original source

    def test_still_too_big_is_bound(self):
        src = doc()
        with self.assertRaises(ww.WriterFailure) as err:
            ww.build_request('write', packet(src, 50), 2000)
        self.assertEqual(err.exception.code, 'E_WRITER_BOUND')


if __name__ == '__main__':
    unittest.main()
