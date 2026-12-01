"""User 2026-11-14: an add the judge leans to call known (is_new < 0.5) is kept and flagged possible_duplicate."""
import offline_guard  # noqa: F401
import unittest

import store_pg


def answers(is_new):
    return {'is_new': {'type': 'noul', 'noul': is_new},
            'durability': {'type': 'choice', 'choice': 'durable_fact', 'probabilities': {'durable_fact': 0.99, 'explanation_only': 0, 'none_or_uncertain': 0, 'transient_progress': 0.01}},
            'impact': {'type': 'choice', 'choice': 'changes_decisions', 'probabilities': {'changes_decisions': 0.95, 'reference_only': 0.03, 'no_future_use': 0.01, 'none_or_uncertain': 0.01}}}


class LeansDuplicate(unittest.TestCase):
    def test_thresholds(self):
        packet = {'template_id': 'record-need'}
        self.assertTrue(store_pg._leans_duplicate(packet, answers(0.05)))   # certain duplicate (as before)
        self.assertTrue(store_pg._leans_duplicate(packet, answers(0.22)))   # leans duplicate (p2-ov-store-1 pairs)
        self.assertTrue(store_pg._leans_duplicate(packet, answers(0.34)))
        self.assertFalse(store_pg._leans_duplicate(packet, answers(0.35)))
        self.assertFalse(store_pg._leans_duplicate(packet, answers(0.86)))

    def test_missing_judgement_is_not_a_flag(self):
        self.assertFalse(store_pg._leans_duplicate(None, answers(0.1)))
        self.assertFalse(store_pg._leans_duplicate({'template_id': 'record-need'}, None))


if __name__ == '__main__':
    unittest.main()
