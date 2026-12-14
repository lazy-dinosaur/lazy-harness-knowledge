"""#69 (user option A): candidate pairs and code gates for fragment duplicate cleanup."""
import offline_guard  # noqa: F401
import unittest

import fragment_dedup as fd


def frag(i, text, vec, flagged=False, refs=None, subject='채팅방'):
    return {'id': i, 'domain': '채팅', 'subject': subject, 'text': text, 'flagged': flagged, 'refs': refs or [f'doc#L{i}'], 'vector': vec}


class Dedup(unittest.TestCase):
    def test_code_gate(self):
        self.assertFalse(fd.code_gate('GLOBAL 유형의 채팅방은 필터링된다.', 'NOTICE 유형의 채팅방은 필터링된다.'))
        self.assertTrue(fd.code_gate('MEDIVANCE 방은 제외된다.', 'MEDIVANCE internal 방은 제외되어야 한다.'))
        self.assertTrue(fd.code_gate('identity는 병원 id다.', 'identity는 병원 id이며 `gateway`가 소유한다.'))  # one side has no code token
        self.assertFalse(fd.code_gate('대기는 300ms다. 300', '대기는 500ms다. 500'))
        self.assertTrue(fd.code_gate('IF A THEN B', 'IF A THEN B AND C'))  # operators are not code tokens

    def test_pairs_nearest_same_subject_and_exclusions(self):
        fs = [frag(1, 'MEDIVANCE 방은 제외된다.', [1, 0], flagged=True), frag(2, 'MEDIVANCE internal 방은 제외되어야 한다.', [0.9, 0.1]),
              frag(3, 'GLOBAL 방은 필터링된다.', [0, 1], flagged=True), frag(4, 'NOTICE 방은 필터링된다.', [0.1, 0.9]),
              frag(5, '한 줄 첫 사실', [1, 1], flagged=True, refs=['doc#L9']), frag(6, '한 줄 둘째 사실', [1, 0.95], refs=['doc#L9']),
              frag(7, '다른 주어', [1, 0], flagged=True, subject='다른')]
        pairs, excluded = fd.candidates(fs)
        self.assertEqual([(p['a'], p['b'], p['same_line']) for p in pairs], [(1, 2, False), (5, 6, True)])
        self.assertEqual([(e['a'], e['reason']) for e in excluded], [(3, 'code')])

    def test_pairs_are_deduplicated(self):
        fs = [frag(1, 'a 사실', [1, 0], flagged=True), frag(2, 'a 사실이다', [1, 0.01], flagged=True)]
        pairs, _ = fd.candidates(fs)
        self.assertEqual(len(pairs), 1)


    def test_judge_pair_labels(self):
        def ask(scores):
            return lambda state, texts, q: (self.assertEqual(texts, state['pair']), scores)[1]
        self.assertEqual(fd.judge_pair(ask([0.9, 0.85]), 'a', 'b')[0], 'same')
        self.assertEqual(fd.judge_pair(ask([0.9, 0.2]), 'a', 'b')[0], 'a_in_b')
        self.assertEqual(fd.judge_pair(ask([0.1, 0.95]), 'a', 'b')[0], 'b_in_a')
        self.assertEqual(fd.judge_pair(ask([0.7, 0.79]), 'a', 'b')[0], 'different')


if __name__ == '__main__':
    unittest.main()
