"""#78 (user "추천대로 가봐"): an exception hint from the choice question is kept only when the strict yes/no confirms it."""
import offline_guard  # noqa: F401
import unittest

import store_pg as pg


def choice(top):
    keys = list(pg.SCOPE_CHOICES)
    probs = {k: (0.9 if k == top else round(0.1 / (len(keys) - 1), 4)) for k in keys}
    return {'type': 'choice', 'choice': top, 'probabilities': probs}


class ExceptionConfirm(unittest.TestCase):
    def run_scoped(self, confirm):
        def judge(state, texts, question, criteria=None):
            if question == pg.SCOPE3_Q:
                return [choice('exception') for _ in texts]
            if question == pg.EXC_CONFIRM_Q:
                return [{'type': 'noul', 'noul': confirm} for _ in texts]
            raise AssertionError('unexpected question')
        return pg._scoped(judge, 'own fact', [{'alias': 'x-1', 'text': 't', 'shown': 'other fact'}])

    def test_confirmed_exception_is_kept(self):
        contra, exc = self.run_scoped(0.9)
        self.assertEqual([o['alias'] for o in exc], ['x-1']); self.assertEqual(contra, [])

    def test_unconfirmed_exception_is_dropped(self):
        contra, exc = self.run_scoped(0.3)
        self.assertEqual(exc, [])

    def test_threshold_is_035(self):
        self.assertEqual(pg.POSSIBLE_DUP_MAX, 0.35)


if __name__ == '__main__':
    unittest.main()
